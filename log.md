# AIoT Demo Development - Chat History Export

## User Request
- Create a local Python AIoT demo: `esp32_sim.py` sends fake DHT11 data + metadata every 5s via HTTP POST to Flask `/sensor`.
- Flask stores into SQLite (`aiotdb.db`), `sensors` table.
- Streamlit reads SQLite and shows KPI, table, and charts.
- Automated setup: `venv`, dependencies, verification, and reporting.

## Implementation Details

### 1. Database Layer (`aiotdb.py`)
- Schema: `id`, `timestamp`, `temp`, `humidity`, `mac`, `ip`, `device_name`.
- SQL: `CREATE TABLE IF NOT EXISTS sensors ...`

### 2. Flask Backend (`esp32_sim_server.py`)
- Ports: 5000.
- Endpoints:
  - `POST /sensor`: Parses JSON and inserts into DB.
  - `GET /health`: Simple health check.

### 3. ESP32 Simulator (`esp32_sim.py`)
- Simulates hardware metadata and DHT11 readings.
- Loop: `while True: send_data(); time.sleep(5)`.

### 4. Streamlit Dashboard (`dashboard.py`)
- **Initial Version**: Separate charts for Temp/Hum.
- **Improved Version**: 
  - High-contrast KPI cards (Gradients + White text).
  - Combined Temperature & Humidity chart using Plotly.
  - Unified legend and interactive hover.
  - Auto-refresh every 5 seconds.

## User Feedback & Iterations
- Requirement: Use `uv run` for execution.
- Requirement: Use `plotly` for visualization.
- Design Feedback: KPI blocks were too dark/gray; combined charts requested. -> **Resolved** with CSS and Plotly updates.

## Executed Commands
- `uv add flask streamlit pandas requests plotly streamlit-autorefresh`
- `uv run python aiotdb.py`
- `uv run python esp32_sim_server.py`
- `uv run python esp32_sim.py`
- `uv run streamlit run dashboard.py`
- Combined into `run_demo.bat` for one-click startup.

## Verification
- Health check passed: [http://localhost:5000/health](http://localhost:5000/health)
- Data ingestion verified: DB count rising with every check.
- UI verified: Live at [http://localhost:8501](http://localhost:8501)
