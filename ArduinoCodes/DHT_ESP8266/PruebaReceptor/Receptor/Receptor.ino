#include <WiFi.h>
#include <esp_now.h>
#include <esp_wifi.h>
#include <WiFiClientSecure.h>

// ================= WIFI =================
const char* ssid     = "*****";
const char* password = "*****";

// ================= API =================
// API de construcción personal para mi sitio web de prueba, acá debes reemplazar con tu propia API
const char* server = "**********";
const int httpsPort = 443; //Generalmente es el 443, pero reemplazar en caso de ser necesario
const char* apiPath = "*********";
// Clave compartida con test_data.php (config.php -> api_key)
const char* API_KEY = "TU_API_KEY";

// ================= ESP-NOW DATA =================
// Está pensado para recibir los datos de temperatura (t) y humedad (h) de 3 sensores DHT22
typedef struct {
  float t1, h1;
  float t2, h2;
  float t3, h3;
} DHTData;

DHTData rxData;
volatile bool dataReceived = false;
unsigned long lastDebug = 0;

// ================= UTIL =================
// Acá buca e imprime el canal actual que tiene la conexión WIFI y lo usa también para definir el canal de recepción de datos del módulo emisor
void printChannel(const char* tag) {
  uint8_t primary;
  wifi_second_chan_t second;
  esp_wifi_get_channel(&primary, &second);
  Serial.printf("📡 [%s] Canal actual: %d\n", tag, primary);
}

// ================= ESP-NOW CALLBACK =================
void onReceive(const esp_now_recv_info_t *info,
               const uint8_t *data,
               int len) {

  Serial.println("\n⚡ CALLBACK ESP-NOW DISPARADO");
  Serial.printf("📏 Bytes recibidos: %d\n", len);

  // Acá se busca e imprime la MAC del módulo

  Serial.printf("📬 MAC emisor: %02X:%02X:%02X:%02X:%02X:%02X\n",
                info->src_addr[0], info->src_addr[1], info->src_addr[2],
                info->src_addr[3], info->src_addr[4], info->src_addr[5]);

  if (len != sizeof(DHTData)) {
    Serial.println("❌ Tamaño incorrecto, paquete descartado");
    return;
  }

  memcpy(&rxData, data, sizeof(rxData));
  dataReceived = true;

  Serial.println("✅ Datos válidos recibidos:");
  Serial.printf("🌤 Externo (ID 2) -> %.1f °C | %.1f %%\n", rxData.t1, rxData.h1);
  Serial.printf("🏠 Interno (ID 1) -> %.1f °C | %.1f %%\n", rxData.t2, rxData.h2);
  Serial.printf("🏠 Interno (ID 3) -> %.1f °C | %.1f %%\n", rxData.t3, rxData.h3);
  Serial.println("────────────────────────────");
}

// ================= HTTPS POST =================
void sendToAPI(float t, float h, int idSensor) {

  WiFiClientSecure client;
  // TODO: reemplazar por client.setCACert(rootCA) con el certificado del servidor.
  // setInsecure() desactiva la validación TLS y permite ataques MITM.
  client.setInsecure();

  Serial.printf("🌐 Enviando a API → Sensor ID %d\n", idSensor);

  if (!client.connect(server, httpsPort)) {
    Serial.println("❌ ERROR: conexión HTTPS fallida");
    return;
  }

  String postData =
    "temperatura=" + String(t, 1) +
    "&humedad=" + String(h, 1) +
    "&idSensor=" + String(idSensor);

  Serial.println("📦 Payload:");
  Serial.println(postData);

  client.println("POST " + String(apiPath) + " HTTP/1.1");
  client.println("Host: " + String(server));
  client.println("User-Agent: ESP32-S3");
  client.println("Connection: close");
  client.println("Content-Type: application/x-www-form-urlencoded");
  client.println("X-Api-Key: " + String(API_KEY));
  client.print("Content-Length: ");
  client.println(postData.length());
  client.println();
  client.println(postData);

  // Leer headers
  while (client.connected()) {
    if (client.readStringUntil('\n') == "\r") break;
  }

  // Leer respuesta
  Serial.println("📨 Respuesta API:");
  while (client.available()) {
    Serial.write(client.read());
  }

  client.stop();
  Serial.printf("✅ Sensor %d enviado correctamente\n\n", idSensor);
}

// ================= SETUP =================
void setup() {
  Serial.begin(115200);
  delay(500);

  Serial.println("\n===== BOOT RECEPTOR =====");

  WiFi.mode(WIFI_STA);
  WiFi.disconnect(true, true);
  delay(200);

  Serial.print("📟 MAC receptor: ");
  Serial.println(WiFi.macAddress());

  esp_wifi_set_channel(1, WIFI_SECOND_CHAN_NONE);
  printChannel("SETUP");

  if (esp_now_init() != ESP_OK) {
    Serial.println("❌ ESP-NOW init FAIL");
    return;
  }

  Serial.println("✅ ESP-NOW init OK");
  esp_now_register_recv_cb(onReceive);

  Serial.print("🌐 Conectando a WiFi");
  WiFi.begin(ssid, password);

  while (WiFi.status() != WL_CONNECTED) {
    delay(500);
    Serial.print(".");
  }

  Serial.println("\n✅ WiFi conectado");
  Serial.print("🌍 IP local: ");
  Serial.println(WiFi.localIP());

  printChannel("POST WIFI CONNECT");
}

// ================= LOOP =================
// El envío está pensado para 3 sensores DHT22
void loop() {

  // Debug periódico de canal
  if (millis() - lastDebug > 3000) {
    lastDebug = millis();
    printChannel("LOOP");
  }

  if (dataReceived) {
    dataReceived = false;

    Serial.println("\n🚀 Enviando datos a la API...");

    sendToAPI(rxData.t1, rxData.h1, 2); // Externo
    delay(1000);

    sendToAPI(rxData.t2, rxData.h2, 1); // Interno
    delay(1000);

    sendToAPI(rxData.t3, rxData.h3, 3); // Interno

    Serial.println("📤 Envío completo");
    Serial.println("================================\n");
  }

  delay(50);
}
