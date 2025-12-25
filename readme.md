
#  Breath+ | Smart IoT Inhaler Monitor

**Breath+** is a real-time IoT system designed to track inhaler usage, monitor air quality, and prevent overdose. It bridges a physical ESP32 inhaler device with a sleek desktop dashboard using MQTT technology.

##  Features

*   **Real-Time Tracking:** Instantly records doses taken and updates the remaining cartridge capacity.
*   **Safety Alerts:** Sends **Telegram Notifications** for:
    *   Daily limit reached.
    *   Overdose warnings (if limit is exceeded).
    *   Low cartridge capacity (50% and 25% remaining).
*   **Air Quality Monitoring:** Logs the AQI (Air Quality Index) for every dose and in real-time.
*   **Cartridge Management:** Smart refill logic allows you to reset capacity when a new cartridge is inserted without losing history.
*   **Robust Data Handling:** Features smart caching (doesn't lag with large files) and auto-reconnecting protocols.
*   **Offline First:** Works via Local Network (Hotspot/Wi-Fi) using MQTT.

---

## 📂 Project Structure

```text
Breath_Monitor/
│
├── README.md               <-- You are here
├── install_first.bat       <-- One-time setup script
├── START_APP.bat           <-- Daily launcher (Double click to run)
│
└── src/                    <-- Core System Code
    ├── app.py              <-- Dashboard UI (Streamlit)
    ├── bridge.py           <-- Backend Logic & MQTT Bridge
    ├── settings.json       <-- User configuration
    └── dose_data.csv       <-- History of all doses

```

🛠️ Prerequisites
-----------------

Before running the system, ensure you have:

-   **Mosquitto MQTT Broker**: Installed and running on your laptop. [Download Here](https://www.google.com/url?sa=E&q=https%3A%2F%2Fmosquitto.org%2Fdownload%2F).

    -   **Python 3.x**: Installed and added to system PATH.

    -   **Telegram Account**: To receive safety alerts.

* * * * *

🚀 Installation & Setup
-----------------------

### 1\. Initial Setup (Do this once)

-   Navigate to the Breath_Monitor folder.

    -   Double-click **install_first.bat**.

    -   Wait for the script to confirm that all requirements (Pandas, Streamlit, Paho-MQTT) are installed.

### 2\. Device Setup (Hardware)

-   Connect your laptop to a **Mobile Hotspot** (Recommended for stability).

    -   Update your ESP32 Code with your Laptop's **IP Address**.

    -   Upload the code to the ESP32.

* * * * *

🖥️ How to Run
--------------

-   Double-click **START_APP.bat**.

    -   Wait for two windows to open:

    -   A **Dashboard** window (in your browser).

        -   A minimized **Bridge** window (running in the background).

    -   **Log in** to the dashboard:

    -   **User:** admin

        -   **Pass:** 1234

> **Note:** Do not close the black background window, or the data sync will stop.

* * * * *

🔔 Setting Up Telegram Alerts
-----------------------------

To let the user receive warnings on their phone:

-   Open **Telegram** and search for your bot.

    -   Click **Start** (This unblocks the bot).

    -   Search for **@userinfobot** on Telegram and click Start.

    -   Copy the **ID number** it sends back.

    -   Go to the **Breath+ Dashboard** -> **Configuration**.

    -   Paste the number into the **"Customer Telegram ID"** field and click **Save**.

* * * * *

⚙️ Usage Guide
--------------

-   **New Day:** If you want to force a new day manually, click **"Start New Demo Day"** in the sidebar. The system also auto-increments days if the device resets its counter to 0.

    -   **Refill Cartridge:** Go to **Configuration**, enter the new capacity (e.g., 200), and click **"Save & Refill Cartridge"**. This resets the visual gauge to 100%.

    -   **Clear History:** Used for demos. It wipes all CSV data and attempts to reset the ESP32 counter via MQTT.

    -   Note: If the device screen doesn't reset, press the physical Reset button on the ESP32.

* * * * *

⚠️ Troubleshooting
------------------

**The Bridge window opens and closes immediately.**

-   Right-click START_APP.bat and run as Administrator.

    -   Check if you moved the src folder. It must be in the same folder as the .bat file.

**"Sync Failed" or No Data on Dashboard.**

-   Is **Mosquitto** running? (Check Task Manager).

    -   Is your **Firewall** blocking Python? (Allow python.exe through Windows Firewall).

    -   Is the ESP32 connected to the **same Wi-Fi/Hotspot** as the laptop?

* * * * *

**Built with:** Streamlit, Python, MQTT, & ESP32.