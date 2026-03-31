# AIoT Local Demo

**Date:** 2026-03-17  
**Stack:** ESP32 Simulator → Flask (HTTP) → SQLite3 → Streamlit

---

## Architecture Overview

```mermaid
flowchart LR
    A["esp32_sim.py\n(Fake DHT11 + ESP32 metadata)"]
    B["Flask API\nflask_app.py\nport 5000"]
    C["SQLite3\naiotdb.db\nsensors table"]
    D["Streamlit Dashboard\nstreamlit_app.py\nport 8501"]

    A -- "HTTP POST /sensor\nevery 5s" --> B
    B -- "INSERT row" --> C
    C -- "SELECT * FROM sensors" --> D
```

---

## Project Files

| File | Purpose |
|---|---|
| `flask_app.py` | Flask REST API — receives sensor POSTs, stores to SQLite |
| `esp32_sim.py` | ESP32 simulator — sends fake DHT11 readings every 5s |
| `streamlit_app.py` | Streamlit dashboard — KPIs, charts, raw data table |
| `requirements.txt` | Python dependency list |

---

## Flask API — Endpoints

| Method | Route | Description |
|---|---|---|
| GET | `/health` | Liveness check, returns `{"status": "ok"}` |
| POST | `/sensor` | Accepts DHT11 payload, saves to DB |
| GET | `/sensors` | Returns last 100 readings as JSON |
| GET | `/sensors/count` | Returns total row count |

---

## ESP32 Simulator — Payload

Sent every 5 seconds to `POST /sensor`:

```json
{
  "device_id": "ESP32-AIOT-001",
  "ssid": "HomeNetwork_5G",
  "ip_address": "192.168.1.42",
  "temperature": 23.5,
  "humidity": 49.6
}
```

---

## Streamlit Dashboard — Components

- **4 KPI metric cards**: Total Readings, Avg Temperature, Avg Humidity, Last Device
- **Temperature line chart** (red, time-indexed)
- **Humidity line chart** (teal, time-indexed)
- **Raw data table** (last 200 rows)
- **Auto-refresh** every 5 seconds via `st.rerun()`

---

## SQLite3 Database Schema

**File location:** `c:\xampp\htdocs\aiot\aiotdb.db`  
Auto-created on Flask startup via `init_db()`.

```sql
CREATE TABLE IF NOT EXISTS sensors (
    id          INTEGER PRIMARY KEY AUTOINCREMENT,
    device_id   TEXT    NOT NULL,
    ssid        TEXT,
    ip_address  TEXT,
    temperature REAL    NOT NULL,
    humidity    REAL    NOT NULL,
    timestamp   DATETIME DEFAULT CURRENT_TIMESTAMP
);
```

---

## Requirements

```
flask>=3.0.0
requests>=2.31.0
streamlit>=1.32.0
pandas>=2.0.0
```

Install with:

```powershell
pip install flask requests streamlit pandas
```

> **Note:** Python 3.14.3 and pip 25.3 are required. If `streamlit.exe` is not on PATH, use `python -m streamlit` instead.

---

## Running the Project

Open **three separate terminals**, all from `c:\xampp\htdocs\aiot\`:

```powershell
# Terminal 1 — Flask API
python flask_app.py

# Terminal 2 — ESP32 Simulator
python esp32_sim.py

# Terminal 3 — Streamlit Dashboard
python -m streamlit run streamlit_app.py --server.port 8501
```

---

## Service URLs

| Component | URL | Status |
|---|---|---|
| Flask API | `http://127.0.0.1:5000` | Port 5000 |
| Health Check | `http://127.0.0.1:5000/health` | Returns `{"status": "ok"}` |
| Streamlit Dashboard | `http://localhost:8501` | Port 8501 |

---

## Verification

**Health check:**
```powershell
python -c "import urllib.request, json; r = urllib.request.urlopen('http://127.0.0.1:5000/health'); print(json.loads(r.read()))"
```

**Check DB rows:**
```powershell
python -c "import sqlite3; conn = sqlite3.connect('aiotdb.db'); rows = conn.execute('SELECT * FROM sensors ORDER BY id DESC LIMIT 5').fetchall(); [print(r) for r in rows]; print('TOTAL:', conn.execute('SELECT COUNT(*) FROM sensors').fetchone()[0])"
```

---

## Notes

- **Data persistence:** `aiotdb.db` is not cleared on restart. Delete it manually for a fresh database.
- **PowerShell profile warning:** A `SecurityError` for `Microsoft.PowerShell_profile.ps1` may appear — this is a pre-existing system policy restriction and does **not** affect execution.
- **Production warning:** Flask runs in development mode. Do not expose port 5000 publicly without authentication and a production WSGI server (e.g., gunicorn).
