/*
  ESP32 + DHT11 溫濕度感測器 ─ WiFi 上傳至資料庫版
  ====================================================
  功能：
    1. 每 10 秒讀取一次 DHT11 的溫度與濕度
    2. 透過 WiFi 以 HTTP POST 方式將資料傳送至 Python 伺服器 (/upload)
    3. 同時透過 USB Serial 輸出資料（方便除錯與 Serial Bridge）
    4. Python 伺服器收到後寫入 SQLite 資料庫

  接線方式（USB12連快板）：
    DHT11 VCC  -> ESP32 3.3V
    DHT11 GND  -> ESP32 GND
    DHT11 DATA -> ESP32 GPIO25

  使用程式庫（請在 Arduino Library Manager 安裝）：
    - DHT sensor library (by Adafruit)
    - Adafruit Unified Sensor

  WiFi 設定：
    修改下方 WIFI_SSID 與 WIFI_PASSWORD 為你的 WiFi 名稱與密碼

  伺服器設定：
    修改下方 SERVER_HOST 為你的電腦 IP 位址
    SERVER_PORT 預設 5001，需與 dht11_db_server.py 一致

  Serial Baud Rate：115200
*/

#include <WiFi.h>
#include <HTTPClient.h>
#include <DHT.h>

// ============================================================
// 設定區塊（依需求修改）
// ============================================================
const char* WIFI_SSID     = "xd45houo";       // 你的 WiFi 名稱
const char* WIFI_PASSWORD = "Q2kV1tA375";   // 你的 WiFi 密碼

const char* SERVER_HOST = "192.168.48.47";   // 電腦目前的 IP 位址
const int   SERVER_PORT = 5000;            // flask_server.py 的 Port (Real DB)

#define DHTPIN 32                         // DHT11 資料線接在 GPIO32
#define DHTTYPE DHT11                     // 設定感測器型號
const int READ_INTERVAL_S = 10;            // 每幾秒讀取並上傳一次
// ============================================================

DHT dht(DHTPIN, DHTTYPE);

// ─── WiFi 連線 ────────────────────────────────────────────
void connectWiFi() {
  Serial.printf("[WiFi] 連線中 SSID: %s ...\n", WIFI_SSID);
  WiFi.mode(WIFI_STA);
  WiFi.begin(WIFI_SSID, WIFI_PASSWORD);

  int retry = 0;
  while (WiFi.status() != WL_CONNECTED) {
    delay(500);
    Serial.print(".");
    if (++retry > 30) {
      Serial.println("\n[WiFi] 連線逾時，重新嘗試...");
      WiFi.reconnect();
      retry = 0;
    }
  }
  Serial.printf("\n[WiFi] 已連線！IP：%s\n", WiFi.localIP().toString().c_str());
}

// ─── 透過 WiFi 上傳至 Python 伺服器 ──────────────────────
bool sendViaWiFi(float t, float h) {
  if (WiFi.status() != WL_CONNECTED) {
    Serial.println("[Upload] WiFi 未連線，跳過上傳");
    return false;
  }

  HTTPClient http;
  String url = String("http://") + SERVER_HOST + ":" + SERVER_PORT + "/sensor";
  http.begin(url);
  http.addHeader("Content-Type", "application/json");

  String body = String("{\"temp\":") + t + ",\"humidity\":" + h + "}";
  Serial.printf("[Upload] POST %s  body=%s\n", url.c_str(), body.c_str());

  int statusCode = http.POST(body);

  if (statusCode > 0) {
    String response = http.getString();
    Serial.printf("[Upload] HTTP %d  回應：%s\n", statusCode, response.c_str());
    http.end();
    return (statusCode == 200 || statusCode == 201);
  } else {
    Serial.printf("[Upload] 請求失敗，錯誤碼：%d\n", statusCode);
    http.end();
    return false;
  }
}

// ─── 透過 USB Serial 輸出（Serial Bridge 相容格式）────────
void sendViaUSB(float t, float h) {
  // 標準格式（與 serial_bridge.py 相容）
  Serial.print("DATA_START|T:");
  Serial.print(t);
  Serial.print("|H:");
  Serial.print(h);
  Serial.println("|DATA_END");

  // 同時輸出易讀格式
  Serial.printf("TEMP:%d,HUM:%d\n", (int)t, (int)h);
}

// ─── Setup ────────────────────────────────────────────────
void setup() {
  Serial.begin(115200);
  delay(500);
  Serial.println("==============================");
  Serial.println("  ESP32 DHT11 WiFi DB 版");
  Serial.println("  (USB12連快板)");
  Serial.println("==============================");
  connectWiFi();
  dht.begin();
  Serial.println("[DHT11] 感測器初始化完成，開始讀取...");
}

// ─── Loop ─────────────────────────────────────────────────
void loop() {
  Serial.println("---------------------------------");

  // 讀取 DHT11
  float h = dht.readHumidity();
  float t = dht.readTemperature();

  // 確認是否有讀取失敗
  if (isnan(h) || isnan(t)) {
    Serial.println("[DHT11] 讀取失敗！請檢查接線或是感測器是否損壞");
    delay(3000);
    return;
  }

  Serial.printf("[DHT11] 溫度=%.1f°C  濕度=%.1f%%\n", t, h);

  // 若 WiFi 斷線則重新連線
  if (WiFi.status() != WL_CONNECTED) {
    Serial.println("[WiFi] 連線中斷，重新連線...");
    connectWiFi();
  }

  // 上傳至 Server（WiFi）
  bool ok = sendViaWiFi(t, h);
  Serial.printf("[Status] WiFi 上傳%s\n", ok ? "成功 ✓" : "失敗 ✗");

  // 同時輸出至 USB Serial（方便除錯或 Serial Bridge）
  sendViaUSB(t, h);

  // 等待下次讀取
  delay(READ_INTERVAL_S * 1000);
}
