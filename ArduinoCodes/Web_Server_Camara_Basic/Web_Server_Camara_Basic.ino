/* ESP32-S3-CAM -> WebSocket uploader (adaptive quality, 5s stable)
   GOOUUU ESP32-S3-CAM (OV2640)
*/

#include "esp_camera.h"
#include <WiFi.h>
#include <WebSocketsClient.h>

//
// ------------- CONFIG ----------------
//
// No subir credenciales reales al repositorio: reemplazar localmente.
const char* ssid       = "TU_SSID";
const char* password   = "TU_PASSWORD";

const char* serverHost = "ecofloat.site";
const uint16_t serverPort = 9876;

// Token compartido con stream_server.py (variable de entorno STREAM_TOKEN)
const char* STREAM_TOKEN = "TU_STREAM_TOKEN";

// 🔴 INTERVALO DE ENVÍO: 5s
const unsigned long SEND_INTERVAL_MS   = 5000UL;

// 🔴 UMBRAL DE ADAPTACIÓN (clave para 5s)
const unsigned long MAX_UPLOAD_TIME_MS = 4000UL;

const size_t CHUNK_MAX = 120000;

//
// ------------- PINOUT GOOUUU ESP32-S3 ----------------
//
#define PWDN_GPIO_NUM    -1
#define RESET_GPIO_NUM   -1
#define XCLK_GPIO_NUM    15
#define SIOD_GPIO_NUM    4
#define SIOC_GPIO_NUM    5
#define Y9_GPIO_NUM      16
#define Y8_GPIO_NUM      17
#define Y7_GPIO_NUM      18
#define Y6_GPIO_NUM      12
#define Y5_GPIO_NUM      10
#define Y4_GPIO_NUM      8
#define Y3_GPIO_NUM      9
#define Y2_GPIO_NUM      11
#define VSYNC_GPIO_NUM   6
#define HREF_GPIO_NUM    7
#define PCLK_GPIO_NUM    13

//
// ------------- VARIABLES ----------------
//
WebSocketsClient webSocket;
bool wsConnected = false;

unsigned long lastSendMillis = 0;
unsigned long lastPing = 0;
unsigned long lastAdapt = 0;

const unsigned long PING_INTERVAL = 10000UL;

bool hasPSRAM = false;
framesize_t target_framesize;
int target_jpeg_quality;
int fb_count_cfg;

//
// ------------- WEBSOCKET EVENTS ----------------
//
void webSocketEvent(WStype_t type, uint8_t * payload, size_t length) {
  if (type == WStype_CONNECTED) {
    wsConnected = true;
    Serial.println("🟢 WebSocket conectado");
  }
  else if (type == WStype_DISCONNECTED) {
    wsConnected = false;
    Serial.println("🔴 WebSocket desconectado");
  }
}

//
// ------------- CAMERA INIT ----------------
//
void initCameraConfig() {
  camera_config_t c;
  c.ledc_channel = LEDC_CHANNEL_0;
  c.ledc_timer   = LEDC_TIMER_0;

  c.pin_d0 = Y2_GPIO_NUM; c.pin_d1 = Y3_GPIO_NUM;
  c.pin_d2 = Y4_GPIO_NUM; c.pin_d3 = Y5_GPIO_NUM;
  c.pin_d4 = Y6_GPIO_NUM; c.pin_d5 = Y7_GPIO_NUM;
  c.pin_d6 = Y8_GPIO_NUM; c.pin_d7 = Y9_GPIO_NUM;

  c.pin_xclk = XCLK_GPIO_NUM;
  c.pin_pclk = PCLK_GPIO_NUM;
  c.pin_vsync = VSYNC_GPIO_NUM;
  c.pin_href = HREF_GPIO_NUM;
  c.pin_sscb_sda = SIOD_GPIO_NUM;
  c.pin_sscb_scl = SIOC_GPIO_NUM;
  c.pin_pwdn = PWDN_GPIO_NUM;
  c.pin_reset = RESET_GPIO_NUM;

  c.xclk_freq_hz = 20000000;
  c.pixel_format = PIXFORMAT_JPEG;
  c.grab_mode = CAMERA_GRAB_LATEST;

  hasPSRAM = psramFound();

  if (hasPSRAM) {
    Serial.println("✅ PSRAM detectada → XGA + calidad alta (modo 5s)");
    target_framesize = FRAMESIZE_XGA;     // 🔴 clave
    target_jpeg_quality = 10;
    c.fb_location = CAMERA_FB_IN_PSRAM;
    c.fb_count = 2;
    fb_count_cfg = 2;
  } else {
    Serial.println("⚠️ Sin PSRAM → SVGA");
    target_framesize = FRAMESIZE_SVGA;
    target_jpeg_quality = 12;
    c.fb_location = CAMERA_FB_IN_DRAM;
    c.fb_count = 1;
    fb_count_cfg = 1;
  }

  c.frame_size = target_framesize;
  c.jpeg_quality = target_jpeg_quality;

  if (esp_camera_init(&c) != ESP_OK) {
    Serial.println("❌ Error cámara");
    while (true) delay(1000);
  }
}

//
// ------------- SEND WITH CHUNKING ----------------
//
bool sendBinary(const uint8_t* data, size_t len) {
  size_t sent = 0;
  while (sent < len) {
    size_t n = min(CHUNK_MAX, len - sent);
    if (!webSocket.sendBIN((uint8_t*)(data + sent), n)) return false;
    sent += n;
    delay(10);
  }
  return true;
}

//
// ------------- SETUP ----------------
//
void setup() {
  Serial.begin(115200);
  delay(200);

  WiFi.begin(ssid, password);
  while (WiFi.status() != WL_CONNECTED) {
    delay(500);
    Serial.print(".");
  }
  Serial.println("\n✅ WiFi conectado");

  initCameraConfig();

  // El servidor exige el token compartido (STREAM_TOKEN) en la query string.
  webSocket.begin(serverHost, serverPort, String("/?token=") + STREAM_TOKEN);
  webSocket.onEvent(webSocketEvent);
  webSocket.setReconnectInterval(5000);

  lastSendMillis = millis();
}

//
// ------------- LOOP ----------------
//
void loop() {
  webSocket.loop();

  if (millis() - lastPing > PING_INTERVAL && wsConnected) {
    webSocket.sendTXT("ping");
    lastPing = millis();
  }

  if (!wsConnected || WiFi.status() != WL_CONNECTED) return;
  if (millis() - lastSendMillis < SEND_INTERVAL_MS) return;

  camera_fb_t *fb = esp_camera_fb_get();
  if (!fb) return;

  unsigned long t0 = millis();
  bool ok = sendBinary(fb->buf, fb->len);
  unsigned long sendTime = millis() - t0;

  Serial.printf("📸 %u bytes | %ums | Q=%d | FS=%d\n",
                fb->len, sendTime, target_jpeg_quality, target_framesize);

  esp_camera_fb_return(fb);

  // 🔴 ADAPTACIÓN SUAVE (máx 1 vez cada 30s)
  if (sendTime > MAX_UPLOAD_TIME_MS && millis() - lastAdapt > 30000) {
    lastAdapt = millis();
    Serial.println("⚠️ Upload lento → bajando calidad");

    target_jpeg_quality = min(25, target_jpeg_quality + 2);

    esp_camera_deinit();
    delay(200);
    initCameraConfig();
  }

  lastSendMillis = millis();
}
