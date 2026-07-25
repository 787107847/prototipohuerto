#include "esp_camera.h"
#include <WiFi.h>
#include "esp_http_server.h"

// ===== CONFIG WiFi =====
// No subir credenciales reales al repositorio: reemplazar localmente.
const char* ssid = "TU_SSID";
const char* password = "TU_PASSWORD";

// ===== Pines Goouuu ESP32-S3-CAM =====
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

// ===== Servidor HTTP =====
httpd_handle_t camera_httpd = NULL;

// ===== HTML de interfaz =====
static const char PROGMEM INDEX_HTML[] = R"rawliteral(
<!DOCTYPE html>
<html>
  <head>
    <meta charset="UTF-8">
    <title>ESP32-S3-CAM - Image Capture</title>
    <style>
      body { background:#111; color:#eee; font-family:Arial; text-align:center; }
      h2 { color:#0af; }
      img { width:320px; border-radius:8px; margin-top:10px; box-shadow:0 0 10px rgba(0,0,0,0.5); }
      button { background:#0af; border:none; padding:10px 20px; color:white; border-radius:5px; font-size:16px; cursor:pointer; margin-top:10px; }
      button:hover { background:#0077cc; }
      #msg { margin-top:10px; font-size:14px; color:#aaa; }
    </style>
  </head>
  <body>
    <h2>ESP32-S3-CAM — Image Collector</h2>
    <img id="photo" src="/capture" alt="Cámara" />
    <br>
    <button onclick="downloadImage()">📸 Capturar y Descargar</button>
    <p id="msg"></p>

    <script>
      async function downloadImage() {
        const btn = document.querySelector('button');
        btn.disabled = true;
        document.getElementById('msg').innerText = "⏳ Capturando...";
        try {
          const res = await fetch('/capture');
          const blob = await res.blob();
          const url = window.URL.createObjectURL(blob);
          const a = document.createElement('a');
          a.href = url;
          a.download = 'captura_' + Date.now() + '.jpg';
          a.click();
          document.getElementById('msg').innerText = "✅ Imagen descargada";
        } catch (e) {
          document.getElementById('msg').innerText = "❌ Error al capturar";
        } finally {
          btn.disabled = false;
        }
      }

      // Actualiza la vista cada 500 ms
      setInterval(() => {
        document.getElementById('photo').src = '/capture?time=' + new Date().getTime();
      }, 500);
    </script>
  </body>
</html>
)rawliteral";

// ===== Manejadores HTTP =====
static esp_err_t index_handler(httpd_req_t *req) {
  httpd_resp_set_type(req, "text/html");
  return httpd_resp_send(req, INDEX_HTML, strlen(INDEX_HTML));
}

static esp_err_t capture_handler(httpd_req_t *req) {
  camera_fb_t *fb = esp_camera_fb_get();
  if (!fb) {
    httpd_resp_send_500(req);
    return ESP_FAIL;
  }
  httpd_resp_set_type(req, "image/jpeg");
  httpd_resp_send(req, (const char *)fb->buf, fb->len);
  esp_camera_fb_return(fb);
  return ESP_OK;
}

// ===== Inicia servidor =====
void startCameraServer() {
  httpd_config_t config = HTTPD_DEFAULT_CONFIG();
  httpd_uri_t index_uri = { .uri = "/", .method = HTTP_GET, .handler = index_handler, .user_ctx = NULL };
  httpd_uri_t capture_uri = { .uri = "/capture", .method = HTTP_GET, .handler = capture_handler, .user_ctx = NULL };
  if (httpd_start(&camera_httpd, &config) == ESP_OK) {
    httpd_register_uri_handler(camera_httpd, &index_uri);
    httpd_register_uri_handler(camera_httpd, &capture_uri);
  }
}

// ===== Inicializa cámara =====
void setup() {
  Serial.begin(115200);
  Serial.println("🚀 Iniciando ESP32-S3-CAM...");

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
  config.pixel_format = PIXFORMAT_JPEG;
  config.frame_size = FRAMESIZE_QVGA; // puedes probar VGA si tu fuente lo permite
  config.jpeg_quality = 18;
  config.fb_count = 1;
  config.fb_location = CAMERA_FB_IN_DRAM;

  if (esp_camera_init(&config) != ESP_OK) {
    Serial.println("❌ Error al inicializar la cámara");
    while (true) delay(1000);
  }

  WiFi.begin(ssid, password);
  Serial.print("Conectando a WiFi");
  while (WiFi.status() != WL_CONNECTED) {
    delay(500);
    Serial.print(".");
  }

  Serial.printf("\n✅ WiFi conectado a %s\n", ssid);
  Serial.println(WiFi.localIP());

  startCameraServer();
  Serial.println("🌐 Servidor listo. Abre en tu navegador:");
  Serial.println(WiFi.localIP());
}

void loop() {
  delay(1);
}
