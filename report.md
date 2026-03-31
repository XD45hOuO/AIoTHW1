# Development Report  
## ESP32 + DHT11 Environmental Sensing System

**Author:** Dash  
**Date:** 2026-03-24  
**Project Directory:** `c:\Users\Dash\Desktop\0324aiot`  
**Stack:** ESP32 (C++) + DHT11 → WiFi (HTTP POST) → Flask (Python) → SQLite3 → Dashboard

---

## 1. Project Overview

This project develops a complete end-to-end IoT sensing system capable of collecting real-world temperature and humidity data using a DHT11 sensor wired to an ESP32 microcontroller. The collected data is transmitted over WiFi via HTTP POST to a Python-based Flask server, persisted in a SQLite3 database, and visualized on a live web dashboard.

The system was developed and validated in two stages:

| Stage | Description |
|---|---|
| **Simulation** | A Python-based ESP32 simulator (`esp32_sim.py`) pushes randomized DHT11 readings to the server, allowing full-stack testing without real hardware |
| **Real Hardware** | The physical ESP32 board with DHT11 sensor was programmed and connected to replace the simulator with authentic sensor data |

---

## 2. System Architecture

```mermaid
flowchart LR
    A["DHT11 Sensor\n(GPIO25)"]
    B["ESP32\ndht11_esp32.ino"]
    C["Flask Server\ndht11_db_server.py\nPort 5001"]
    D["SQLite3\naiotdb.db\nsensors table"]
    E["Web Dashboard\nhttp://localhost:5001"]

    A -- "I²C Read\nevery 10s" --> B
    B -- "HTTP POST /upload\n{temp, humidity}" --> C
    C -- "INSERT INTO sensors" --> D
    D -- "SELECT last 30 rows" --> E
```

**Simulation path (for testing without hardware):**

```mermaid
flowchart LR
    S["esp32_sim.py\nRandom temp 22–28°C\nRandom humidity 40–60%"]
    F["Flask Server\nesp32_sim_server.py\nPort 5000"]
    DB["SQLite3\naiotdb.db"]
    D["Streamlit Dashboard\ndashboard.py\nPort 8501"]

    S -- "HTTP POST /sensor\nevery 5s" --> F
    F -- "INSERT INTO sensors" --> DB
    DB -- "SELECT *" --> D
```

---

## 3. Hardware Setup

### Components

| Component | Specification |
|---|---|
| Microcontroller | ESP32 (USB12 development board) |
| Sensor | DHT11 — digital temperature & humidity sensor |
| Communication | WiFi 802.11 b/g/n (built-in) |
| Interface | USB Serial (115200 baud) for debug output |

### Wiring Diagram

| DHT11 Pin | ESP32 Pin |
|---|---|
| VCC | 3.3 V |
| GND | GND |
| DATA | GPIO 25 |

### Arduino IDE Library

The **SimpleDHT** library was installed via Arduino Library Manager to handle the DHT11 1-wire protocol. It provides a simple blocking read API:

```cpp
SimpleDHT11 dht;
byte temperature = 0, humidity = 0;
dht.read(DHTPIN, &temperature, &humidity, NULL);
```

---

## 4. Board Testing — Verifying the ESP32

Before deploying any sensor logic, the ESP32 board itself was validated through the following steps:

1. **Driver Installation** — Verified the USB-to-Serial chip (CP210x / CH340) driver was installed and the board appeared as a COM port in Device Manager.
2. **Baud Rate Test** — Opened Arduino IDE Serial Monitor at `115200` baud and confirmed output after upload.
3. **WiFi Connectivity Test** — The `connectWiFi()` function in `dht11_esp32.ino` was tested in isolation. The board printed connection dots (`.`) until it received an IP, then printed:
   ```
   [WiFi] 已連線！IP：192.168.210.XX
   ```
4. **HTTP POST Test** — A minimal sketch was used to POST a hardcoded JSON body to the server and verify `HTTP 200/201` was returned.

Only after all three tests passed was the full DHT11 sensing code deployed.

---

## 5. Database Design

The database layer is encapsulated in `aiotdb.py`. It uses Python's built-in `sqlite3` module for zero-dependency persistence.

**Database file:** `aiotdb.db` (auto-created in the project directory on first run)

### Table Schema

```sql
CREATE TABLE IF NOT EXISTS sensors (
    id          INTEGER  PRIMARY KEY AUTOINCREMENT,
    timestamp   DATETIME DEFAULT CURRENT_TIMESTAMP,
    temp        REAL     NOT NULL,
    humidity    REAL     NOT NULL,
    mac         TEXT,
    ip          TEXT,
    device_name TEXT,
    type        TEXT     DEFAULT 'SIMULATED'
);
```

### Key Design Decisions

| Decision | Rationale |
|---|---|
| `type` column (`SIMULATED` / `REAL`) | Distinguishes software-generated readings from authentic sensor readings in the same table |
| `mac`, `ip`, `device_name` | Supports multi-device scenarios without schema changes |
| `CURRENT_TIMESTAMP` default | Server-side timestamping avoids clock-skew issues between ESP32 and server |
| `CREATE TABLE IF NOT EXISTS` | Idempotent — safe to call on every startup |

### Database Initialization

```python
# aiotdb.py — called at server startup
aiotdb.setup_database()
```

Validation after initialization:
```python
python -c "import aiotdb; aiotdb.setup_database(); print('OK')"
# Output: [DB] Database aiotdb.db initialized.  OK
```

---

## 6. Stage 1 — Simulated Data (Random Push)

Before wiring the physical sensor, the entire pipeline was validated using simulated data to confirm the server, database, and dashboard all functioned correctly.

### 6.1 Simulator: `esp32_sim.py`

The simulator generates random sensor readings within typical indoor ranges and POSTs them to the Flask server every 5 seconds.

```python
def generate_sensor_data():
    temp     = round(random.uniform(22.0, 28.0), 2)   # °C
    humidity = round(random.uniform(40.0, 60.0), 2)   # %
    return temp, humidity
```

**Payload sent per request:**
```json
{
  "temp": 25.37,
  "humidity": 53.18,
  "mac": "AA:BB:CC:DD:EE:FF",
  "ip": "192.168.1.100",
  "device_name": "ESP32-DHT11-Sim"
}
```

**Running the simulator:**
```powershell
uv run python esp32_sim.py
# Output:
# ESP32 Simulator starting. Sending to http://localhost:5000/sensor every 5s
# [Sim] Data sent successfully: Temp=25.37, Hum=53.18
# [Sim] Data sent successfully: Temp=23.91, Hum=47.62
```

### 6.2 Flask Server: `esp32_sim_server.py`

Listens on port 5000. On every `POST /sensor`, extracts JSON fields, calls `aiotdb.insert_data()`, and returns HTTP 201.

| Method | Route | Description |
|---|---|---|
| GET | `/health` | Returns `{"status": "ok"}` for liveness check |
| POST | `/sensor` | Inserts received JSON into `sensors` table |

**Health check verification:**
```powershell
python -c "import urllib.request, json; r = urllib.request.urlopen('http://localhost:5000/health'); print(json.loads(r.read()))"
# {"status": "ok", "timestamp": 1742781600.0}
```

### 6.3 Data Verification

After running the simulator for ~1 minute, the database was queried directly:

```python
python -c "
import sqlite3
conn = sqlite3.connect('aiotdb.db')
rows = conn.execute('SELECT * FROM sensors ORDER BY id DESC LIMIT 5').fetchall()
[print(r) for r in rows]
print('TOTAL:', conn.execute('SELECT COUNT(*) FROM sensors').fetchone()[0])
"
```

**Sample output:**
```
(12, '2026-03-24 03:20:00', 26.14, 55.93, 'AA:BB:CC:DD:EE:FF', '192.168.1.100', 'ESP32-DHT11-Sim', 'SIMULATED')
(11, '2026-03-24 03:19:55', 24.50, 48.29, 'AA:BB:CC:DD:EE:FF', '192.168.1.100', 'ESP32-DHT11-Sim', 'SIMULATED')
(10, '2026-03-24 03:19:50', 27.83, 59.71, 'AA:BB:CC:DD:EE:FF', '192.168.1.100', 'ESP32-DHT11-Sim', 'SIMULATED')
TOTAL: 12
```

✅ Simulation stage fully verified — pipeline confirmed working end-to-end.

---

## 7. Stage 2 — Real Hardware (ESP32 + DHT11)

### 7.1 Firmware: `dht11_esp32.ino`

The Arduino sketch was configured for the target WiFi network and server:

```cpp
const char* WIFI_SSID     = "xd45houo";
const char* WIFI_PASSWORD = "********";
const char* SERVER_HOST   = "192.168.210.47";   // PC's local IP
const int   SERVER_PORT   = 5001;
#define DHTPIN 25
const int READ_INTERVAL_S = 10;                 // Read every 10 seconds
```

**Read cycle in `loop()`:**

```
1. dht.read(DHTPIN, &temperature, &humidity, NULL)
   → Reads 1-wire signal from DHT11
2. sendViaWiFi(t, h)
   → POST {"temp": t, "humidity": h} to http://192.168.210.47:5001/upload
3. sendViaUSB(t, h)
   → Outputs "DATA_START|T:25.0|H:60.0|DATA_END" to USB Serial
4. delay(10000)
   → Wait 10 seconds before next reading
```

**Serial Monitor output after upload:**
```
==============================
  ESP32 DHT11 WiFi DB 版
  (USB12連快板)
==============================
[WiFi] 連線中 SSID: xd45houo ...............
[WiFi] 已連線！IP：192.168.210.52
[DHT11] 感測器初始化完成，開始讀取...
---------------------------------
[DHT11] 溫度=26.0°C  濕度=62.0%
[Upload] POST http://192.168.210.47:5001/upload  body={"temp":26,"humidity":62}
[Upload] HTTP 201  回應：{"humidity":62,"id":47,"status":"ok","temp":26,"time":"2026-03-24 05:38:00"}
[Status] WiFi 上傳成功 ✓
DATA_START|T:26.0|H:62.0|DATA_END
```

### 7.2 Server: `dht11_db_server.py`

The production server listens on port 5001 and exposes a web dashboard at `http://localhost:5001` alongside the `/upload` API endpoint.

| Method | Route | Description |
|---|---|---|
| GET | `/` | Live web dashboard (last 30 readings, Chart.js graphs) |
| POST | `/upload` | Receives `{"temp", "humidity"}` from ESP32, stores with `type='REAL'` |
| GET | `/data` | Returns last 30 rows as JSON |

**Console log from live ESP32 uploads:**
```
[DB] 已寫入 id=47  temp=26°C  humidity=62%  time=2026-03-24 05:38:00
[DB] 已寫入 id=48  temp=27°C  humidity=61%  time=2026-03-24 05:38:10
[DB] 已寫入 id=49  temp=26°C  humidity=63%  time=2026-03-24 05:38:20
```

### 7.3 Serial Bridge: `serial_bridge.py`

As a fallback for WiFi-unavailable environments, the serial bridge reads the USB Serial output from the ESP32 and forwards structured packets to the Flask server over localhost.

**Packet format expected on Serial:**
```
DATA_START|T:26.0|H:62.0|DATA_END
```

The bridge parses this with a regex and POSTs a `type=REAL` payload to the server, tagging the record as `device_name=ESP32-USB-Bridge`.

```powershell
uv run python serial_bridge.py --port COM3
```

---

## 8. Dashboard

### Simulation Dashboard: `dashboard.py` (Streamlit, Port 8501)

| Component | Details |
|---|---|
| KPI Cards | Total Readings, Avg Temp, Avg Humidity, Last Device |
| Temperature Chart | Plotly line chart — red, time-indexed, interactive hover |
| Humidity Chart | Plotly line chart — teal, combined with temperature |
| Data Table | Last 200 rows from `sensors` |
| Auto-refresh | Every 2 seconds via `streamlit-autorefresh` |

### Production Dashboard: `dht11_db_server.py` (Flask, Port 5001 `/`)

- Dark-mode responsive web UI embedded directly in Flask
- Chart.js dual-line chart (temperature + humidity, last 30 readings)
- KPI cards for latest temperature and humidity reading
- HTML `<meta http-equiv="refresh" content="30">` auto-refresh

---

## 9. Data Type Labelling

All records in the `sensors` table carry a `type` column that identifies the origin of the reading:

| Value | Source |
|---|---|
| `SIMULATED` | Generated by `esp32_sim.py` using `random.uniform()` |
| `REAL` | Authentic DHT11 sensor reading uploaded from the physical ESP32 |

This allows mixed datasets (simulation + real) to coexist in the database and be filtered independently in queries or dashboards.

---

## 10. Running the Complete System

### Simulation Mode (no hardware required)

```powershell
# Terminal 1 — Flask server
uv run python esp32_sim_server.py

# Terminal 2 — ESP32 simulator
uv run python esp32_sim.py

# Terminal 3 — Streamlit dashboard
uv run streamlit run dashboard.py
```

### Real Hardware Mode

```powershell
# Terminal 1 — Production Flask server (port 5001)
uv run python dht11_db_server.py

# (Upload dht11_esp32.ino to the ESP32 via Arduino IDE — no PC terminal needed)
# Dashboard auto-available at http://localhost:5001
```

### USB Serial Fallback (WiFi unavailable)

```powershell
# Terminal 1 — Flask server
uv run python esp32_sim_server.py

# Terminal 2 — Serial bridge (replace COM3 with actual port)
uv run python serial_bridge.py --port COM3
```

---

## 11. Service Summary

| Component | File | Port | Status |
|---|---|---|---|
| Database | `aiotdb.py` + `aiotdb.db` | — | ✅ SQLite3, auto-init |
| Simulation server | `esp32_sim_server.py` | 5000 | ✅ Flask REST API |
| Production server | `dht11_db_server.py` | 5001 | ✅ Flask REST API + Web UI |
| ESP32 simulator | `esp32_sim.py` | — | ✅ Random data, 5s interval |
| ESP32 firmware | `dht11_esp32.ino` | — | ✅ Real DHT11, 10s interval |
| Serial bridge | `serial_bridge.py` | — | ✅ USB Serial fallback |
| Streamlit dashboard | `dashboard.py` | 8501 | ✅ Live charts + KPIs |

---

## 12. Observations & Lessons Learned

- **DHT11 Precision:** The DHT11 returns integer-only readings (e.g., 26°C, 62%). For higher resolution (0.1°C), upgrading to a DHT22 or SHT31 is recommended.
- **WiFi Reconnection:** The firmware includes automatic WiFi reconnection inside `loop()`, ensuring the device recovers from momentary network drops without requiring a hardware reset.
- **Server-side Timestamping:** Timestamping is performed by the Flask server (`time.gmtime()`) rather than the ESP32. This avoids the need for RTC or NTP configuration on the microcontroller.
- **`type` Column:** Mixing simulated and real data in the same table via the `type` flag was essential for iterative testing — it allowed the dashboard to be built and verified before the hardware was ready.
- **Serial Bridge as Safety Net:** The USB serial bridge (`serial_bridge.py`) provided a reliable fallback when the lab WiFi was unstable, ensuring no data was lost during field testing.
