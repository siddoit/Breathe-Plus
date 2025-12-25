import streamlit as st
import pandas as pd
import time
import os
import json
import paho.mqtt.client as mqtt 
from datetime import datetime

# --- CONFIG ---
st.set_page_config(page_title="Breath+", page_icon="🫁", layout="wide")
DATA_FILE = "dose_data.csv"
SETTINGS_FILE = "settings.json"
LIVE_STATUS_FILE = "live_status.json" # NEW source for real-time AQI
ADMIN_USER = "admin"
ADMIN_PASS = "1234"
MQTT_BROKER = "localhost" 
MQTT_TOPIC_DISPLAY = "breath/display"
MQTT_CMD_TOPIC = "breath/commands"

# --- UTILITIES ---
def get_total_usage_count():
    if os.path.exists(DATA_FILE):
        try:
            df = pd.read_csv(DATA_FILE)
            df["Dose_Count"] = pd.to_numeric(df["Dose_Count"], errors='coerce').fillna(0)
            return int(df["Dose_Count"].sum())
        except: pass
    return 0

def get_remaining_capacity(max_puffs, offset):
    total_used = get_total_usage_count()
    current_cartridge_usage = max(0, total_used - offset)
    return max(0, max_puffs - current_cartridge_usage)

# NEW: Reads the lightweight JSON file for instant updates
def get_live_aqi():
    if os.path.exists(LIVE_STATUS_FILE):
        try:
            with open(LIVE_STATUS_FILE, "r") as f:
                data = json.load(f)
                return data.get("aqi", 0)
        except: pass
    return 0

def send_mqtt_message(topic, payload):
    try:
        client = mqtt.Client(mqtt.CallbackAPIVersion.VERSION2)
        client.connect(MQTT_BROKER, 1883, 60)
        client.publish(topic, payload)
        client.disconnect()
        return True
    except Exception as e:
        print(e)
        return False

def load_data():
    if not os.path.exists(DATA_FILE): return pd.DataFrame()
    try:
        df = pd.read_csv(DATA_FILE)
        return df
    except: return pd.DataFrame()

def load_settings():
    default_settings = {
        "max_puffs": 200, 
        "daily_limit": 2, 
        "day_id": 1, 
        "chat_id": "7360616670",
        "cartridge_offset": 0 
    }
    if not os.path.exists(SETTINGS_FILE): return default_settings
    try:
        with open(SETTINGS_FILE, "r") as f: 
            settings = json.load(f)
            if "day_id" not in settings: settings["day_id"] = 1
            if "chat_id" not in settings: settings["chat_id"] = ""
            if "cartridge_offset" not in settings: settings["cartridge_offset"] = 0
            return settings
    except:
        time.sleep(0.1)
        return default_settings

def save_settings(settings):
    with open(SETTINGS_FILE, "w") as f: json.dump(settings, f)

# --- LOGIN ---
if "logged_in" not in st.session_state: st.session_state["logged_in"] = False

if not st.session_state["logged_in"]:
    st.markdown("<br><br>", unsafe_allow_html=True)
    c1, c2, c3 = st.columns([1, 1, 1])
    with c2:
        st.title("🔐 Breath+")
        with st.form("login"):
            u = st.text_input("User", key="login_user")
            p = st.text_input("Pass", type="password", key="login_pass")
            if st.form_submit_button("Enter System"):
                if u == ADMIN_USER and p == ADMIN_PASS:
                    st.session_state["logged_in"] = True
                    st.rerun()
                else: st.error("Access Denied")
    st.stop() 

# --- DASHBOARD LOGIC ---

settings = load_settings()
current_session_day = settings["day_id"]

# Sidebar
with st.sidebar:
    st.header("Admin Panel")
    if st.button("🔴 Logout"): st.session_state["logged_in"] = False; st.rerun()
    st.divider()
    
    if st.button("🗓️ Start New Demo Day"):
        settings["day_id"] += 1
        save_settings(settings)
        rem = get_remaining_capacity(settings["max_puffs"], settings["cartridge_offset"])
        send_mqtt_message(MQTT_TOPIC_DISPLAY, f"{settings['daily_limit']},{rem}")
        st.success(f"Day Incremented to {settings['day_id']}"); time.sleep(1); st.rerun()
    
    if st.button("⚠️ Clear History"):
        if os.path.exists(DATA_FILE): os.remove(DATA_FILE)
        settings["day_id"] = 1
        settings["cartridge_offset"] = 0 
        save_settings(settings)
        send_mqtt_message(MQTT_TOPIC_DISPLAY, f"{settings['daily_limit']},{settings['max_puffs']}")
        send_mqtt_message(MQTT_CMD_TOPIC, "RESET")
        st.success("History Wiped & Reset Sent"); 
        time.sleep(2); st.rerun()

st.title("🫁 Breath+ Monitor")

# Configuration
with st.expander("⚙️ Configuration"):
    st.subheader("Prescription & Alerts")
    with st.form("settings_form"):
        new_max = st.number_input("Total Capacity (Cartridge Refill)", value=settings["max_puffs"]) 
        new_limit = st.number_input("Daily Dosage Limit", value=settings["daily_limit"])
        new_chat_id = st.text_input("Customer Telegram ID", value=settings.get("chat_id", ""))
        st.caption("Ask customer to message @userinfobot to get their ID.")
        
        c_save, c_sync = st.columns(2)
        save_btn = c_save.form_submit_button("Save & Refill Cartridge")
        
    if save_btn:
        settings["max_puffs"] = new_max
        settings["daily_limit"] = new_limit
        settings["chat_id"] = new_chat_id 
        current_total = get_total_usage_count()
        settings["cartridge_offset"] = current_total
        save_settings(settings)
        rem = get_remaining_capacity(new_max, current_total)
        send_mqtt_message(MQTT_TOPIC_DISPLAY, f"{new_limit},{rem}")
        st.success("Settings Saved & Cartridge Refilled!"); time.sleep(1); st.rerun()

    if st.button("🔄 Force Sync Device Status"):
        rem = get_remaining_capacity(settings["max_puffs"], settings["cartridge_offset"])
        send_mqtt_message(MQTT_TOPIC_DISPLAY, f"{settings['daily_limit']},{rem}")

# Live Loop
metrics_container = st.empty()

while True:
    settings = load_settings()
    if settings["day_id"] != current_session_day: st.rerun()

    df = load_data()
    current_day = settings["day_id"]
    todays_doses, total_used = 0, 0
    # AQI default
    aqi = 0 
    
    # 1. Get Historical Stats
    if not df.empty:
        df["Dose_Count"] = pd.to_numeric(df["Dose_Count"], errors='coerce').fillna(0)
        total_used = int(df["Dose_Count"].sum())
        todays_doses = int(df[df["Day_ID"] == current_day]["Dose_Count"].sum())
        # Fallback AQI from history
        if "Air_Quality" in df.columns and len(df) > 0:
            aqi = df.iloc[-1]["Air_Quality"]
    
    # 2. Get LIVE AQI (Overrides history if available)
    live_aqi = get_live_aqi()
    if live_aqi > 0:
        aqi = live_aqi

    used_on_cartridge = max(0, total_used - settings.get("cartridge_offset", 0))
    remaining = max(0, settings["max_puffs"] - used_on_cartridge)
    last_update_time = datetime.now().strftime("%I:%M:%S %p")
    
    progress_val = max(0.0, min(1.0, remaining / settings["max_puffs"])) if settings["max_puffs"] > 0 else 0

    with metrics_container.container():
        c1, c2, c3 = st.columns(3)
        c1.metric("Demo Day", f"Day {current_day}")
        c2.metric("Today's Doses", f"{todays_doses} / {settings['daily_limit']}")
        c3.metric("Air Quality", f"{aqi} PPM", delta_color="inverse")
        
        st.write("")
        st.progress(progress_val)
        
        c_stat, c_time = st.columns([3, 1])
        c_stat.caption(f"**Cartridge Status:** {remaining} / {settings['max_puffs']} Doses Remaining")
        c_time.caption(f"Last Sync: {last_update_time}")

        st.divider()

        st.subheader("📋 Recent Activity")
        if not df.empty:
            today_df = df[df["Day_ID"] == current_day].copy()
            if not today_df.empty:
                st.dataframe(today_df[["Time", "Dose_Count", "Air_Quality"]].tail(5), use_container_width=True, hide_index=True)
            else:
                st.info("No doses recorded today.")
        else:
            st.info("Waiting for data...")

    time.sleep(1)