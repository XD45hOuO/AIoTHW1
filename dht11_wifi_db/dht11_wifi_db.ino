/*
  ESP32 + DHT11 溫濕度感測器 ─ WiFi 上傳至資料庫版
  ====================================================
  功能：
    1. 每 10 秒讀取一次 DHT11 的溫度與濕度
    2. 透過 WiFi 以 HTTP POST 方式將資料傳送至 Python 伺服器
    3. Python 伺服器收到後寫入 SQLite 資料庫

  接線方式：
    DHT11 VCC  -> ESP32 3.3V (或 5V)
    DHT11 GND  -> ESP32 GND
    DHT11 DATA -> ESP32 GPIO15

  使用程式庫（請在 Arduino Library Manager 安裝）：
    - SimpleDHT

  WiFi 設定：
    修改下方 WIFI_SSID 與 WIFI_PASSWORD 為你的 WiFi 名稱與密碼

  伺服器設定：
    修改下方 SERVER_HOST 為你的電腦 IP 位址
    （例如：192.168.1.100）
    SERVER_PORT 預設 5001，需與 dht11_db_server.py 一致

  Serial Baud Rate：115200
*/

#include <WiFi.h>
#include <HTTPClient.h> 
#include <SimpleDHT.h>

// ============================================================
// 設定區塊（依需求修改）
// ============================================================
const char* WIFI_SSID     = "miro";      // 修改為你的 WiFi 名稱 (範例來自 Requirements.pdf)
const char* WIFI_PASSWORD = "28360060";  // 修改為你的 WiFi 密碼 (範例來自 Requirements.pdf)

const char* SERVER_HOST = "10.0.12.57";  // 修改為你的電腦 IP (目前偵測到為 10.0.12.57)
const int   SERVER_PORT = 5001;             // Python 伺服器的 Port

const int   DHT11_PIN       = 25;   // ESP32 GPIO15
const int   READ_INTERVAL_S = 10;   // 每幾秒上傳一次
// ============================================================

SimpleDHT11 dht11;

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

// ─── 上傳資料至 Python 伺服器 ─────────────────────────────
bool uploadData(float temp, float hum) {
  if (WiFi.status() != WL_CONNECTED) {
    Serial.println("[Upload] WiFi 未連線，跳過上傳");
    return false;
  }

  HTTPClient http;
  String url = String("http://") + SERVER_HOST + ":" + SERVER_PORT + "/upload";
  http.begin(url);
  http.addHeader("Content-Type", "application/json");

  // 組成 JSON 字串
  String body = String("{\"temp\":") + temp + ",\"humidity\":" + hum + "}";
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

// ─── Setup ────────────────────────────────────────────────
void setup() {
  Serial.begin(115200);
  delay(500);
  Serial.println("==============================");
  Serial.println("  ESP32 DHT11 WiFi DB 版");
  Serial.println("==============================");
  connectWiFi();
  Serial.println("[DHT11] 感測器初始化完成，開始讀取...");
}

// ─── Loop ─────────────────────────────────────────────────
void loop() {
  byte temperature = 0;
  byte humidity    = 0;
  int  err         = SimpleDHTErrSuccess;

  Serial.println("---------------------------------");

  // 讀取 DHT11
  if ((err = dht11.read(DHT11_PIN, &temperature, &humidity, NULL)) != SimpleDHTErrSuccess) {
    Serial.printf("[DHT11] 讀取失敗，err=%d\n", err);
    delay(3000);
    return;
  }

  float temp = (float)temperature;
  float hum  = (float)humidity;

  // 印出讀值
  Serial.printf("[DHT11] 溫度=%.1f°C  濕度=%.1f%%\n", temp, hum);
  // 同樣也輸出舊格式，與 dht11_server.py 相容
  Serial.printf("TEMP:%d,HUM:%d\n", (int)temp, (int)hum);

  // 若 WiFi 斷線則重新連線
  if (WiFi.status() != WL_CONNECTED) {
    Serial.println("[WiFi] 連線中斷，重新連線...");
    connectWiFi();
  }

  // 上傳資料
  bool ok = uploadData(temp, hum);
  Serial.printf("[Status] 上傳%s\n", ok ? "成功 ✓" : "失敗 ✗");

  // 等待下次讀取
  delay(READ_INTERVAL_S * 1000);
}
