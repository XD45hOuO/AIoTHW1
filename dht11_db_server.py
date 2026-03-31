"""
DHT11 資料庫上傳伺服器
======================
接收 ESP32 透過 WiFi 傳送的 DHT11 溫濕度資料，並寫入 SQLite 資料庫。

使用方式：
  python dht11_db_server.py
  ESP32 的 SERVER_HOST 需設定為此電腦的 IP 位址

設定：
  PORT 預設 5001（與 dht11_wifi_db.ino 中的 SERVER_PORT 一致）

API：
  GET  /         -> 顯示最新 30 筆資料（網頁格式）
  POST /upload   -> 接收 ESP32 JSON 資料並存入資料庫
                    body: {"temp": 25, "humidity": 60}
  GET  /data     -> 回傳最新 30 筆資料（JSON 格式）
"""

import time
from flask import Flask, request, jsonify, render_template_string
import aiotdb   # 引用現有的資料庫模組

# ============================================================
# 設定區塊
# ============================================================
PORT = 5001
# ============================================================

app = Flask(__name__)

# 啟動時確保資料庫與表格已建立
aiotdb.setup_database()


# ─── HTML 模板 ────────────────────────────────────────────
HTML_TEMPLATE = """
<!DOCTYPE html>
<html lang="zh-TW">
<head>
  <meta charset="UTF-8">
  <meta name="viewport" content="width=device-width, initial-scale=1.0">
  <meta http-equiv="refresh" content="30">
  <title>AIoT 溫濕度監控中心</title>
  <script src="https://cdn.jsdelivr.net/npm/chart.js"></script>
  <style>
    :root {
      --bg: #0f172a;
      --card-bg: #1e293b;
      --primary: #38bdf8;
      --secondary: #fb7185;
      --text: #f8fafc;
      --text-dim: #94a3b8;
    }
    body { 
      font-family: 'Inter', system-ui, -apple-system, sans-serif; 
      background: var(--bg); 
      color: var(--text); 
      margin: 0; 
      padding: 0;
      display: flex;
      flex-direction: column;
      align-items: center;
      min-height: 100vh;
    }
    header {
      width: 100%;
      padding: 2rem 0;
      background: linear-gradient(to bottom, #1e293b, transparent);
      text-align: center;
      margin-bottom: 2rem;
    }
    h1 { margin: 0; font-weight: 800; letter-spacing: -0.025em; font-size: 2.5rem; color: var(--primary); }
    .status { font-size: 0.875rem; color: var(--text-dim); margin-top: 0.5rem; }
    
    .container { width: 90%; max-width: 1000px; }

    .cards { 
      display: grid; 
      grid-template-columns: repeat(auto-fit, minmax(280px, 1fr)); 
      gap: 1.5rem; 
      margin-bottom: 2rem; 
    }
    .card { 
      background: var(--card-bg); 
      border-radius: 1rem; 
      padding: 2rem; 
      box-shadow: 0 4px 6px -1px rgb(0 0 0 / 0.1);
      border: 1px solid rgba(255, 255, 255, 0.05);
      transition: transform 0.2s;
    }
    .card:hover { transform: translateY(-4px); }
    .card .lbl { font-size: 0.875rem; font-weight: 600; color: var(--text-dim); text-transform: uppercase; letter-spacing: 0.05em; }
    .card .val { font-size: 3.5rem; font-weight: 800; margin: 0.5rem 0; }
    .card.temp .val { color: var(--secondary); }
    .card.hum .val { color: var(--primary); }
    .card .time { font-size: 0.75rem; color: var(--text-dim); }

    .chart-container {
      background: var(--card-bg);
      border-radius: 1rem;
      padding: 1.5rem;
      margin-bottom: 2rem;
      border: 1px solid rgba(255, 255, 255, 0.05);
    }

    table { width: 100%; border-collapse: collapse; background: var(--card-bg); border-radius: 1rem; overflow: hidden; margin-bottom: 3rem; }
    th, td { padding: 1rem 1.5rem; text-align: left; border-bottom: 1px solid rgba(255, 255, 255, 0.05); }
    th { background: rgba(255, 255, 255, 0.02); color: var(--primary); font-weight: 600; font-size: 0.875rem; }
    tr:last-child td { border-bottom: none; }
    tr:hover td { background: rgba(255, 255, 255, 0.02); }
  </style>
</head>
<body>
  <header>
    <h1>🚀 AIoT Dashboard</h1>
    <div class="status">Real-time Environmental Monitoring</div>
    <button onclick="clearData()" style="margin-top: 1rem; padding: 0.5rem 1rem; background: var(--secondary); color: white; border: none; border-radius: 0.5rem; cursor: pointer; font-weight: 600;">🗑️ 刪除所有數據 (Reset ID)</button>
  </header>

  <div class="container">
    {% if latest %}
    <div class="cards">
      <div class="card temp">
        <div class="lbl">Temperature</div>
        <div class="val">{{ latest.temp }}°C</div>
        <div class="time">Last Update: {{ latest.time }} UTC</div>
      </div>
      <div class="card hum">
        <div class="lbl">Humidity</div>
        <div class="val">{{ latest.humidity }}%</div>
        <div class="time">Last Update: {{ latest.time }} UTC</div>
      </div>
    </div>
    {% endif %}

    <div class="chart-container">
      <canvas id="historyChart"></canvas>
    </div>

    <table>
      <thead>
        <tr><th>ID</th><th>Timestamp (UTC)</th><th>Temp (°C)</th><th>Humidity (%)</th></tr>
      </thead>
      <tbody>
        {% for row in rows %}
        <tr>
          <td>{{ row[0] }}</td>
          <td>{{ row[1] }}</td>
          <td>{{ row[2] }}</td>
          <td>{{ row[3] }}</td>
        </tr>
        {% endfor %}
      </tbody>
    </table>
  </div>

  <script>
    const ctx = document.getElementById('historyChart').getContext('2d');
    const labels = [{% for row in rows|reverse %}"{{ row[1].split(' ')[1] }}",{% endfor %}];
    const tempData = [{% for row in rows|reverse %}{{ row[2] }},{% endfor %}];
    const humData = [{% for row in rows|reverse %}{{ row[3] }},{% endfor %}];

    new Chart(ctx, {
      type: 'line',
      data: {
        labels: labels,
        datasets: [{
          label: 'Temperature (°C)',
          data: tempData,
          borderColor: '#fb7185',
          backgroundColor: 'rgba(251, 113, 133, 0.1)',
          fill: true,
          tension: 0.4
        }, {
          label: 'Humidity (%)',
          data: humData,
          borderColor: '#38bdf8',
          backgroundColor: 'rgba(56, 189, 248, 0.1)',
          fill: true,
          tension: 0.4
        }]
      },
      options: {
        responsive: true,
        plugins: {
          legend: { labels: { color: '#94a3b8' } }
        },
        scales: {
          x: { grid: { color: 'rgba(255,255,255,0.05)' }, ticks: { color: '#94a3b8' } },
          y: { grid: { color: 'rgba(255,255,255,0.05)' }, ticks: { color: '#94a3b8' } }
        }
      }
    });

    function clearData() {
      if(confirm('確定要刪除所有測試數據嗎？此操作無法還原。')) {
        fetch('/clear', {method: 'POST'})
          .then(res => res.json())
          .then(data => {
            if(data.status === 'ok') {
              alert('資料已清空！');
              location.reload();
            } else {
              alert('清空失敗：' + data.message);
            }
          })
          .catch(err => alert('請求失敗：' + err));
      }
    }
  </script>
</body>
</html>
"""


# ─── 工具函式 ─────────────────────────────────────────────
def get_latest_rows(n: int = 30):
    """從資料庫取得最新 n 筆資料"""
    import sqlite3
    conn = sqlite3.connect(aiotdb.DB_NAME)
    cursor = conn.cursor()
    cursor.execute("SELECT id, time, temp, humidity FROM sensor ORDER BY id DESC LIMIT ?", (n,))
    rows = cursor.fetchall()
    conn.close()
    return rows


# ─── 路由 ─────────────────────────────────────────────────
@app.route("/")
def index():
    rows = get_latest_rows(30)
    latest = None
    if rows:
        r = rows[0]
        latest = {"time": r[1], "temp": r[2], "humidity": r[3]}
    return render_template_string(HTML_TEMPLATE, rows=rows, latest=latest)


@app.route("/upload", methods=["POST"])
def upload():
    """接收 ESP32 傳來的 JSON 資料並存入資料庫"""
    try:
        payload = request.get_json(force=True)
        if payload is None:
            return jsonify({"status": "error", "message": "invalid JSON"}), 400

        temp     = payload.get("temp")
        humidity = payload.get("humidity")

        if temp is None or humidity is None:
            return jsonify({"status": "error", "message": "missing temp or humidity"}), 400

        record_id = aiotdb.insert_data(temp=float(temp), humidity=float(humidity))

        ts = time.strftime("%Y-%m-%d %H:%M:%S", time.gmtime())
        print(f"[DB] 已寫入 id={record_id}  temp={temp}°C  humidity={humidity}%  time={ts}")

        return jsonify({
            "status": "ok",
            "id": record_id,
            "temp": temp,
            "humidity": humidity,
            "time": ts
        }), 201

    except Exception as e:
        print(f"[Error] /upload 發生例外：{e}")
        return jsonify({"status": "error", "message": str(e)}), 500


@app.route("/data")
def get_data():
    """回傳最新 30 筆感測資料（JSON 格式）"""
    rows = get_latest_rows(30)
    result = [
        {"id": r[0], "time": r[1], "temp": r[2], "humidity": r[3]}
        for r in rows
    ]
    return jsonify(result)


@app.route("/clear", methods=["POST"])
def clear_db():
    """清除資料庫中所有 sensor 資料並重置 ID"""
    try:
        aiotdb.clear_data()
        print("[DB] 已接收清除指令，資料庫已清空並重置 ID")
        return jsonify({"status": "ok", "message": "Database cleared"}), 200
    except Exception as e:
        print(f"[Error] /clear 發生例外：{e}")
        return jsonify({"status": "error", "message": str(e)}), 500


# ─── Main ─────────────────────────────────────────────────
if __name__ == "__main__":
    print("=" * 52)
    print("  DHT11 資料庫上傳伺服器已啟動")
    print(f"  資料庫：{aiotdb.DB_NAME}")
    print(f"  Port   ：{PORT}")
    print("  請確認 ESP32 的 SERVER_HOST 已設定為本機 IP")
    print("  網頁監測：http://localhost:{PORT}".format(PORT=PORT))
    print("  API     ：POST http://<your-ip>:{PORT}/upload".format(PORT=PORT))
    print("=" * 52)

    app.run(host="0.0.0.0", port=PORT, debug=False)
