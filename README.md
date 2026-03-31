# AIoT Hybrid Sensing Platform

**Date:** 2026-03-24  
**Stack:** ESP32 (C++) DHT11 → Flask (Port 5000/5001) → SQLite3 → Streamlit (Port 8501)

---

## Architecture Overview

This project has evolved into a hybrid AIoT platform capable of simultaneously absorbing **Real Physical Data** alongside **Computer-Simulated Data**, visualizing both streams independently on a dual-tab Streamlit interface.

```mermaid
flowchart LR
    subgraph "Real Hardware Pipeline"
        A["DHT11 Sensor\n(GPIO32)"] --> B["ESP32\ndht11_esp32.ino"]
        B -- "HTTP POST\nPort 5000" --> C["esp32_sim_server.py"]
        C -- "INSERT" --> DB2[("aiotdb.db (Real)")]
    end
    
    subgraph "Virtual Simulation Pipeline"
        S["esp32_sim.py"] -- "HTTP POST\nPort 5001" --> F["dht11_db_server.py"]
        F -- "INSERT" --> DB1[("aiot.db (Virtual)")]
    end

    DB1 --> UI("Streamlit UI\nPort 8501")
    DB2 --> UI
```

---

## Project Files

| File | Role | Target Port |
|---|---|---|
| `esp32_sim_server.py` | Flask API receiving **Real ESP32** traffic | 5000 |
| `dht11_db_server.py` | Flask API receiving **Virtual Simulator** traffic | 5001 |
| `esp32_sim.py` | Python simulator producing fake DHT11 readings | 5001 |
| `streamlit_app.py` | Dashboard UI containing the `st.tabs` Real/Virtual views | 8501 |
| `dht11_esp32.ino` | Firmware bridging the physical DHT11 module over WiFi to the Flask Server | — |

---

## Streamlit Dashboard Features

The web view located at `http://localhost:8501` auto-refreshes every 2 seconds asynchronously and contains:
- **Dual Tabs**: Instantly switch between the live ESP32 and the randomized Python simulator datasets.
- **Dynamic KPI Metrics**: 3 distinct cards summarizing Row Count, Average Temp, and Average Humidity.
- **Interactive Charting**: Plotly-rendered continuous line charts with color-coded boundaries (Red Temperature, Teal Humidity).
- **Control Panel**: A sidebar interface holding dedicated "Clear Database" reset buttons.

---

## Running the Platform

1. **Activate your Virtual Environment** first (`venv\Scripts\activate`).
2. Run all four services simultaneously in separate windows:
```powershell
# 1. Start the Real Data Sink (Listens to ESP32)
python esp32_sim_server.py 

# 2. Start the Virtual Data Sink
python dht11_db_server.py

# 3. Start the UI Dashboard
streamlit run streamlit_app.py

# 4. Start the Virtual Data Generator (Optional)
python esp32_sim.py
```
3. Boot the physical ESP32 containing the flashed `dht11_esp32.ino`. Ensure Windows Firewall inbound rules on Port 5000 are open.

---

## Troubleshooting Guide

- **ESP32 prints `[Status] WiFi 上傳失敗 ✗`**: Check if your host IP address (`SERVER_HOST`) has changed in the `.ino` firmware. Secondarily, launch an administrative PowerShell window and insert `New-NetFirewallRule -DisplayName "Flask AIoT" -Direction Inbound -LocalPort 5000 -Protocol TCP -Action Allow`.
- **Streamlit charts vanish but numbers update**: Check the browser console. This is often isolated to a data clearing sequence when zero rows remain.
- **DHT11 says `讀取失敗`**: Verify the signal line is correctly pinned to GPIO32 and 3.3V is securely seated.
