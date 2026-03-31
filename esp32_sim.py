"""
esp32_sim.py  –  Fake ESP32 + DHT11 sensor simulator
=====================================================
Sends a JSON POST to Flask /sensor every 5 seconds with:
  - temp        : simulated DHT11 temperature (°C)
  - humidity    : simulated DHT11 humidity (%)
  - device_id   : fake ESP32 chip-ID string
  - wifi_ssid   : simulated WiFi SSID
  - wifi_rssi   : simulated WiFi RSSI (dBm)
  - ip_address  : simulated STA IP assigned by AP
  - uptime_s    : seconds since sim started

No WiFi delay, packet-loss, or network simulation.
"""

import time
import random
import requests

# ── Config ─────────────────────────────────────────────────────
SERVER_URL_FLASK = "http://127.0.0.1:5000/sensor"
SERVER_URL_HTML  = "http://127.0.0.1:5001/upload"
INTERVAL_S   = 2          # POST every 2 seconds
DEVICE_ID    = "ESP32-SIM-AABBCCDD"
WIFI_SSID    = "HomeAP_2.4G"
STA_IP       = "192.168.1.109"

# DHT11 realistic ranges
TEMP_MIN, TEMP_MAX     = 18.0, 36.0
HUM_MIN,  HUM_MAX      = 40.0, 90.0
# ───────────────────────────────────────────────────────────────

def generate_reading(t0: float) -> dict:
    """Return a fake sensor payload mimicking an ESP32 JSON packet."""
    temp     = round(random.uniform(TEMP_MIN, TEMP_MAX), 1)
    humidity = round(random.uniform(HUM_MIN,  HUM_MAX),  1)
    rssi     = random.randint(-80, -40)
    uptime   = int(time.time() - t0)

    return {
        "device_id":  DEVICE_ID,
        "wifi_ssid":  WIFI_SSID,
        "wifi_rssi":  rssi,
        "ip_address": STA_IP,
        "uptime_s":   uptime,
        "temp":       temp,
        "humidity":   humidity,
    }


def main():
    t0 = time.time()
    print(f"[SIM] ESP32 simulator started")
    print(f"[SIM]   → Flask API : {SERVER_URL_FLASK}")
    print(f"[SIM]   → HTML DB   : {SERVER_URL_HTML}")
    print(f"[SIM] Device  : {DEVICE_ID}  |  SSID: {WIFI_SSID}  |  IP: {STA_IP}")
    print(f"[SIM] Interval: {INTERVAL_S}s   (Ctrl-C to stop)\n")

    seq = 0
    while True:
        seq += 1
        payload = generate_reading(t0)
        ts      = time.strftime("%H:%M:%S")

        # 1) Send to Flask Server (Port 5000) - Real Data endpoint (Disabled for simulator)
        # try:
        #     resp_flask = requests.post(SERVER_URL_FLASK, json=payload, timeout=4)
        #     print(f"[{ts}] #{seq:04d} -> Flask(5000) : HTTP {resp_flask.status_code}")
        # except Exception as exc:
        #     pass
            
        # 2) Send to HTML Dashboard Server (Port 5001)
        try:
            resp_html = requests.post(SERVER_URL_HTML, json=payload, timeout=4)
            print(f"[{ts}] #{seq:04d} -> HTML (5001) : HTTP {resp_html.status_code}")
        except Exception as exc:
            pass

        print(f"      temp={payload['temp']}°C  hum={payload['humidity']}%")

        time.sleep(INTERVAL_S)


if __name__ == "__main__":
    main()
