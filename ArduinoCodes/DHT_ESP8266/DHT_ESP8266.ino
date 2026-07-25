#include "esp_camera.h"
#include <WiFi.h>
#include <WebServer.h>

// 📶 CONFIGURA TU RED WiFi
// No subir credenciales reales al repositorio: reemplazar localmente.
const char* ssid = "TU_SSID";
const char* password = "TU_PASSWORD";

// 📷 CONFIGURACIÓN DE PINES PARA GOOUUU ESP32-S3-CAM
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

WebServer server(80);

// --- Función para mostrar video en vivo ---
void handle_jpg_stream() {
  WiFiClient client = server.client();
  String response = "HTTP/1.1 200 OK\r\n";
  response += "Content-Type: multipart/x-mixed-replace; boundary=frame\r\n\r\n";
  server.sendContent(response);

  while (client.connected()) {
    camera_fb_t *fb = esp_camera_fb_get();
    if (!fb) {
      Serial.println("Error obteniendo frame");
      continue;
    }

    String part = "--frame\r\nContent-Type: image/jpeg\r\n\r\n";
    server.sendContent(part);
    client.write(fb->buf, fb->len);
    server.sendContent("\r\n");

    esp_camera_fb_return(fb);
    delay(50);
  }
}

// Página principal simple con la vista del stream
void handle_root() {
  String html = "<html><head><title>ESP32-S3-CAM Stream</title></head><body>";
  html += "<center><h2>Goouuu ESP32-S3-CAM Streaming</h2>";
  html += "<img src='/stream' width='640'></center>";
  html += "</body></html>";
  server.send(200, "text/html", html);
}

// Inicializa el servidor HTTP
void startCameraServer() {
  server.on("/", handle_root);
  server.on("/stream", handle_jpg_stream);
  server.begin();
  Serial.println("Servidor HTTP iniciado");
}

void setup() {
  Serial.begin(115200);
  Serial.setDebugOutput(true);
  Serial.println();
  Serial.println("🚀 Iniciando cámara Goouuu ESP32-S3-CAM...");

  // Configuración de la cámara
  camera_config_t config;
  config.ledc_channel = LEDC_CHANNEL_0;
  config.ledc_timer = LEDC_TIMER_0;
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
  config.frame_size = FRAMESIZE_VGA;
  config.pixel_format = PIXFORMAT_JPEG;

  if (psramFound()) {
    config.fb_location = CAMERA_FB_IN_DRAM;
    config.jpeg_quality = 15;
    config.fb_count = 1;
  } else {
    config.fb_location = CAMERA_FB_IN_DRAM;
    config.jpeg_quality = 15;
    config.fb_count = 1;
  }

  // Inicializa la cámara
  esp_err_t err = esp_camera_init(&config);
  if (err != ESP_OK) {
    Serial.printf("❌ Error al inicializar cámara: 0x%x\n", err);
    if (err == 0x106) {
      Serial.println("⚠️ Posible error de mapeo de pines o cámara desconectada.");
    }
    return;
  }

  Serial.println("✅ Cámara inicializada correctamente");

  // Conexión WiFi
  WiFi.begin(ssid, password);
  Serial.print("🔗 Conectando a WiFi");
  while (WiFi.status() != WL_CONNECTED) {
    delay(500);
    Serial.print(".");
  }
  Serial.println("");
  Serial.println("✅ WiFi conectado!");
  Serial.print("🌐 Dirección IP: ");
  Serial.println(WiFi.localIP());

  // Iniciar servidor
  startCameraServer();
  Serial.printf("📸 Abre en tu navegador: http://%s\n", WiFi.localIP().toString().c_str());
}

void loop() {
  server.handleClient();
}
