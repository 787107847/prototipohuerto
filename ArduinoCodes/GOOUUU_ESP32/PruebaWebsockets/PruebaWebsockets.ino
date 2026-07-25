/* Sketch ESP32-S3-CAM -> WebSocket (con HMAC opcional + heartbeat)
   Requisitos:
   - Librería WebSocketsClient instalada
   - mbedtls (incluido en core ESP32) para HMAC
*/

#include "esp_camera.h"
#include <WiFi.h>
#include <WebSocketsClient.h>
#include <mbedtls/md.h>
#include <time.h>

// ===== CONFIG WiFi =====
// No subir credenciales reales al repositorio: reemplazar localmente.
const char* ssid = "TU_SSID";
const char* password = "TU_PASSWORD";

// ===== CONFIG VPS WebSocket =====
const char* serverIP = "ecofloat.site";  // dominio o IP
const uint16_t serverPort = 9876;        // puerto WebSocket

// Token compartido con stream_server.py (variable de entorno STREAM_TOKEN)
const char* STREAM_TOKEN = "TU_STREAM_TOKEN";

// ===== Seguridad HMAC (opcional) =====
const bool USE_HMAC = true;              // poner false para desactivar
const char* SECRET_KEY = "TU_CLAVE_HMAC";

// ===== Pines ESP32-S3-CAM =====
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

// ===== Variables de control =====
WebSocketsClient webSocket;
bool wsConnected = false;
unsigned long lastPing = 0;
const unsigned long PING_INTERVAL = 10000; // 10s

// Timing / calidad
const int JPEG_QUALITY = 18;   // 10-30, menor = mejor calidad(& mayor peso). Ajusta.
const int SEND_DELAY_MS  = 200; // intervalo entre frames (~5 FPS). Ajusta para fluidez

// ===== Función HMAC SHA256 -> hex string =====
String generateHMAC(const String &data) {
  unsigned char hmac[32];
  mbedtls_md_context_t ctx;
  mbedtls_md_init(&ctx);
  mbedtls_md_setup(&ctx, mbedtls_md_info_from_type(MBEDTLS_MD_SHA256), 1);
  mbedtls_md_hmac_starts(&ctx, (const unsigned char*)SECRET_KEY, strlen(SECRET_KEY));
  mbedtls_md_hmac_update(&ctx, (const unsigned char*)data.c_str(), data.length());
  mbedtls_md_hmac_finish(&ctx, hmac);
  mbedtls_md_free(&ctx);

  char hex[65];
  for (int i = 0; i < 32; ++i) sprintf(hex + i*2, "%02x", hmac[i]);
  hex[64] = 0;
  return String(hex);
}

// ===== Inicializa cámara =====
void initCamera() {
  camera_config_t config;
  config.ledc_channel = LEDC_CHANNEL_0;
  config.ledc_timer   = LEDC_TIMER_0;
  config.pin_d0 = Y2_GPIO_NUM;
  config.pin_d1 = Y3_GPIO_NUM;
  config.pin_d2 = Y4_GPIO_NUM;
  config.pin_d3 = Y5_GPIO_NUM;
  config.pin_d4 = Y6_GPIO_NUM;
  config.pin_d5 = Y7_GPIO_NUM;
  config.pin_d6 = Y8_GPIO_NUM;
  config.pin_d7 = Y9_GPIO_NUM;
  config.pin_xclk = XCLK_GPIO_NUM;
  config.pin_pclk = PCLK_GPIO_NUM;
  config.pin_vsync = VSYNC_GPIO_NUM;
  config.pin_href = HREF_GPIO_NUM;
  config.pin_sscb_sda = SIOD_GPIO_NUM;
  config.pin_sscb_scl = SIOC_GPIO_NUM;
  config.pin_pwdn = PWDN_GPIO_NUM;
  config.pin_reset = RESET_GPIO_NUM;
  config.xclk_freq_hz = 20000000;

  config.pixel_format = PIXFORMAT_JPEG;
  config.frame_size = FRAMESIZE_QVGA;   // 320x240
  config.fb_count = 1;
  config.fb_location = CAMERA_FB_IN_DRAM;
  config.grab_mode = CAMERA_GRAB_LATEST;
  config.jpeg_quality = JPEG_QUALITY;

  if (esp_camera_init(&config) != ESP_OK) {
    Serial.println("❌ Error inicializando cámara");
    while (true) delay(1000);
  }
}

// ===== WebSocket event handler =====
void webSocketEvent(WStype_t type, uint8_t * payload, size_t length) {
  switch (type) {
    case WStype_DISCONNECTED:
      Serial.println("🔴 WebSocket desconectado");
      wsConnected = false;
      break;
    case WStype_CONNECTED:
      Serial.println("🟢 WebSocket conectado");
      wsConnected = true;
      break;
    case WStype_TEXT:
      // Mensajes de texto del servidor (p. ej. ACKs)
      Serial.printf("<< TXT: %.*s\n", (int)length, payload);
      break;
    case WStype_BIN:
      // no esperamos bin del servidor, pero imprimimos si llega
      Serial.printf("<< BIN (%u bytes)\n", (unsigned)length);
      break;
    case WStype_ERROR:
      Serial.println("⚠️ Error WebSocket");
      wsConnected = false;
      break;
    default:
      break;
  }
}

void setup() {
  Serial.begin(115200);
  delay(100);

  // WiFi
  WiFi.begin(ssid, password);
  Serial.print("Conectando a WiFi");
  while (WiFi.status() != WL_CONNECTED) {
    delay(500);
    Serial.print(".");
  }
  Serial.println("\n✅ WiFi conectado: " + WiFi.localIP().toString());

  // Cámara
  initCamera();

  // WebSocket
  // El servidor exige el token compartido (STREAM_TOKEN) en la query string.
  webSocket.begin(serverIP, serverPort, String("/?token=") + STREAM_TOKEN);
  webSocket.onEvent(webSocketEvent);
  webSocket.setReconnectInterval(5000); // reintentar cada 5s
}

void loop() {
  webSocket.loop();

  // heartbeat / keepalive (texto ping cada PING_INTERVAL)
  if (millis() - lastPing > PING_INTERVAL && wsConnected) {
    webSocket.sendTXT("ping");
    lastPing = millis();
  }

  if (!wsConnected) {
    delay(100); // espera mientras reconecta
    return;
  }

  // tomar frame
  camera_fb_t * fb = esp_camera_fb_get();
  if (!fb) {
    Serial.println("⚠️ Error capturando frame");
    delay(200);
    return;
  }

  // PREP: opcional enviar metadata (timestamp + hmac) como mensaje de texto
  if (USE_HMAC) {
    String ts = String(time(nullptr)); // unix seconds; si necesitas ms usa millis() o time*1000
    String sig = generateHMAC(ts);
    // JSON simple: { "t": 12345, "sig": "..." }
    String meta = "{\"t\":" + ts + ",\"sig\":\"" + sig + "\"}";
    webSocket.sendTXT(meta);
    // pequeña pausa para que el servidor reciba meta antes del binario (mínima)
    delay(5);
  }

  // enviar JPEG como binario
  webSocket.sendBIN(fb->buf, fb->len);
  esp_camera_fb_return(fb);

  // control del FPS
  delay(SEND_DELAY_MS);
}
