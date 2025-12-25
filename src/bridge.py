import paho.mqtt.client as mqtt
import pandas as pd
import json
import os
import requests
import time
from datetime import datetime

# --- CONFIGURATION ---
MQTT_BROKER = "localhost"
MQTT_TOPIC = "breath/data"      
MQTT_SEND_TOPIC = "breath/display"
MQTT_CMD_TOPIC = "breath/commands"
DATA_FILE = "dose_data.csv"
SETTINGS_FILE = "settings.json"
LIVE_STATUS_FILE = "live_status.json" # NEW: For real-time updates
TELEGRAM_TOKEN = "7838926907:AAH8adtN1CjTa1ol30fLzd1m2kZ-9LQ5JC8" 

# --- STATE MANAGEMENT (CACHE) ---
state_cache = {
    "initialized": False,
    "total_used": 0,
    "todays_doses": 0,
    "last_esp_count": -1
}

# --- UTILITIES ---
def load_settings():
    if os.path.exists(SETTINGS_FILE):
        try:
            with open(SETTINGS_FILE, "r") as f: 
                settings = json.load(f)
            if "day_id" not in settings: settings["day_id"] = 1
            if "chat_id" not in settings: settings["chat_id"] = ""
            if "cartridge_offset" not in settings: settings["cartridge_offset"] = 0
            return settings
        except: pass
    return {"max_puffs": 200, "daily_limit": 2, "day_id": 1, "chat_id": "", "cartridge_offset": 0}

def save_settings(settings):
    try:
        with open(SETTINGS_FILE, "w") as f: json.dump(settings, f)
    except Exception as e: print(f"❌ Error Saving Settings: {e}")

# NEW: Updates the Live Status file instantly (Separate from History)
def update_live_status(aqi):
    try:
        status = {"aqi": aqi, "last_update": time.time()}
        with open(LIVE_STATUS_FILE, "w") as f:
            json.dump(status, f)
    except: pass

def send_telegram(message):
    try:
        settings = load_settings()
        customer_chat_id = settings.get("chat_id", "")
        if customer_chat_id and customer_chat_id != "000000000":
            url = f"https://api.telegram.org/bot{TELEGRAM_TOKEN}/sendMessage"
            payload = {"chat_id": customer_chat_id, "text": f"🫁 Breath+: {message}"}
            requests.post(url, json=payload, timeout=1)
    except: pass

def initialize_cache():
    print("⚙️ Initializing Data Cache...")
    settings = load_settings()
    state_cache["total_used"] = 0
    state_cache["todays_doses"] = 0
    
    if os.path.exists(DATA_FILE):
        try:
            df = pd.read_csv(DATA_FILE)
            df["Dose_Count"] = pd.to_numeric(df["Dose_Count"], errors='coerce').fillna(0)
            state_cache["total_used"] = int(df["Dose_Count"].sum())
            state_cache["todays_doses"] = int(df[df["Day_ID"] == settings["day_id"]]["Dose_Count"].sum())
        except Exception as e:
            print(f"⚠️ Cache Init Error: {e}")
    
    state_cache["initialized"] = True
    print(f"✅ Cache Ready: Total={state_cache['total_used']}, Today={state_cache['todays_doses']}")

def save_data(dose, aqi, day_id):
    timestamp = datetime.now().strftime("%H:%M:%S")
    header = not os.path.exists(DATA_FILE)
    new_data = {"Time": timestamp, "Day_ID": day_id, "Dose_Count": dose, "Air_Quality": aqi}
    df = pd.DataFrame([new_data])
    df.to_csv(DATA_FILE, mode='a', header=header, index=False)

# --- MQTT LISTENERS ---

def on_connect(client, userdata, flags, rc, properties=None):
    if rc == 0:
        print("✅ Bridge Connected! Waiting for ESP32 data...")
        client.subscribe(MQTT_TOPIC)
        initialize_cache() 
    else:
        print(f"❌ Connection Failed with code {rc}")

def on_message(client, userdata, msg):
    payload = ""
    try:
        # 0. CACHE SYNC CHECK
        if state_cache["initialized"] and not os.path.exists(DATA_FILE) and state_cache["total_used"] > 0:
            print("🧹 External History Wipe Detected! Resetting RAM Cache.")
            state_cache["total_used"] = 0
            state_cache["todays_doses"] = 0

        # 1. PARSE
        payload = msg.payload.decode()
        # Comment out print to reduce spam if sending fast updates
        # print(f"\n📥 [RECV] {payload}")
        
        settings = load_settings()
        parts = payload.split(",")
        
        if len(parts) >= 1:
            current_count = int(parts[0]) 
            aqi_val = int(float(parts[-1])) if len(parts) > 1 else 0
        else:
            return

        # --- KEY FIX: ALWAYS UPDATE LIVE AQI ---
        # We do this before checking for puffs. 
        # This ensures the dashboard updates even if the user does nothing.
        update_live_status(aqi_val)
        # ---------------------------------------

        # 2. EDGE DETECTION
        final_dose = 0
        
        if state_cache["last_esp_count"] == -1:
            state_cache["last_esp_count"] = current_count
            print(f"   🔄 Sync: Counter at {current_count}")
            
        elif current_count > state_cache["last_esp_count"]:
            diff = current_count - state_cache["last_esp_count"]
            final_dose = diff
            state_cache["last_esp_count"] = current_count
            state_cache["total_used"] += diff
            state_cache["todays_doses"] += diff
            print(f"   ✅ PUFF! AQI: {aqi_val}")
            
        elif current_count < state_cache["last_esp_count"]:
            print(f"   🔄 Reset Detected")
            if current_count == 0:
                settings["day_id"] += 1
                save_settings(settings)
                state_cache["todays_doses"] = 0 
                print(f"   🗓️ New Day: {settings['day_id']}")
            state_cache["last_esp_count"] = current_count
        
        # 3. SAVE TO HISTORY (Only if Puff)
        if final_dose > 0:
            save_data(final_dose, aqi_val, settings["day_id"])
            # Only log to console if something interesting happens
            print(f"   💾 Saved to History. Total: {state_cache['total_used']}")
        
        # 4. SEND RESPONSE
        used_on_cartridge = max(0, state_cache["total_used"] - settings.get("cartridge_offset", 0))
        remaining = max(0, settings["max_puffs"] - used_on_cartridge)
        daily_limit = settings['daily_limit']

        sync_payload = f"{daily_limit},{remaining}"
        client.publish(MQTT_SEND_TOPIC, sync_payload)
        
        # 5. ALERTS
        if final_dose > 0:
            max_p = settings["max_puffs"]
            if remaining == int(max_p * 0.5): send_telegram(f"📉 Cartridge Status: 50% Remaining ({remaining}/{max_p})")
            elif remaining == int(max_p * 0.25): send_telegram(f"⚠️ Low Cartridge Warning: 25% Remaining ({remaining}/{max_p})")

            if state_cache["todays_doses"] == daily_limit:
                 print("   ⚠️ Daily Limit Reached")
                 send_telegram(f"✅ Daily limit reached ({daily_limit} doses).")
            elif state_cache["todays_doses"] > daily_limit:
                 diff = state_cache["todays_doses"] - daily_limit
                 if diff == 1: send_telegram(f"🚨 OVERDOSE WARNING!")

    except Exception as e:
        print(f"❌ Error: {e}")
        initialize_cache()

# MAIN LOOP
client = mqtt.Client(mqtt.CallbackAPIVersion.VERSION2)
client.on_connect = on_connect
client.on_message = on_message
client.connect(MQTT_BROKER, 1883, 60)

print("Starting Breath+ Bridge (Real-Time AQI)...")
try:
    client.loop_forever()
except KeyboardInterrupt:
    print("\nBridge Stopped")