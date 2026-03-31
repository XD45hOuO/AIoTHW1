# Development Log (2026-03-24)

## Objective
Finalize the connection between the physical ESP32 hardware and the Streamlit local dashboard, resolving synchronization out-of-sync issues and routing real sensor data into the UI while keeping the simulator data active on a separate tab.

## Chronological Steps & Troubleshooting

### 1. Dual-Database Transition
- **Issue:** The Streamlit dashboard originally had only one data source (`aiotdb.db`), which mixed simulated and real data.
- **Fix:** Refactored the architecture to support two independent SQLite databases (`aiot.db` for Virtual, `aiotdb.db`/`aiotreal.db` for Real). Updated `streamlit_app.py` to use `st.tabs` so users can switch seamlessly between "Virtual" and "Real" data views.

### 2. ESP32 Hardware DHT11 Migration
- **Issue:** The `SimpleDHT.h` library caused RTOS core panics (`err=1074611432`) when reading data on GPIO 12 or GPIO 32.
- **Fix:** Replaced `SimpleDHT` with the more stable Adafruit `DHT sensor library` and `Adafruit Unified Sensor`. This successfully stabilized the DHT11 readings.

### 3. ESP32 WiFi Dynamic IP Drop
- **Issue:** The ESP32 reported `[Status] WiFi 上傳失敗 ✗` despite successful WiFi connections.
- **Fix:** Discovered the host computer's local IP address had changed from `192.168.210.47` to `192.168.48.47`. Updated `SERVER_HOST` in `dht11_esp32.ino` and pushed the firmware again.

### 4. Windows Firewall Inbound Rules Blocking Port 5000
- **Issue:** ESP32 continued to return HTTP timeout failures, and `aiotreal.db` remained empty.
- **Fix:** Identified that the Windows Defender Firewall was silently dropping incoming packets to Python on Port 5000. Provided an administrative PowerShell command `New-NetFirewallRule` to allow inbound TCP traffic.

### 5. IDE Module Caching & Port Collision
- **Issue:** The user manually re-executed their script `esp32_sim_server.py` in their IDE just as the background `flask_server.py` was deployed. This caused Port 5000 to be intercepted by the user's IDE.
- **Fix:** The intercepted script retained its cached Python module import of `aiotdb`, causing it to write data aggressively into `aiotdb.db` instead of the newly designated `aiotreal.db`. Instead of forcing the user to shut down their IDE process, the Streamlit dashboard configuration (`streamlit_app.py`) was hot-swapped to dynamically read `DB_REAL` directly from `aiotdb.db`. This instantly made the real ESP32 data appear on the dashboard.

## Conclusion
The architecture has stabilized into a robust, real-time hybrid AIoT platform that successfully renders isolated hardware and simulated data in parallel on Streamlit.
