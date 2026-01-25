#include <WiFi.h>
#include <esp_now.h>
#include <DHT.h>
#include <esp_wifi.h>
#include <esp_sleep.h>

#define DHTTYPE DHT22

#define DHTPIN1 4
#define DHTPIN2 16
#define DHTPIN3 17
#define DHT_VCC_GPIO 18   // VCC por GPIO

DHT dht1(DHTPIN1, DHTTYPE);
DHT dht2(DHTPIN2, DHTTYPE);
DHT dht3(DHTPIN3, DHTTYPE);

// MAC REAL DEL RECEPTOR, acá debes colocar la MAC del módulo que recibirá los datos.
uint8_t receiverMAC[] = {0x90, 0x70, 0x69, 0x18, 0x99, 0x28};

typedef struct {
  float t1, h1;
  float t2, h2;
  float t3, h3;
} DHTData;

DHTData data;

// 🔁 Flag de confirmación
volatile bool sendDone = false;

void onSend(const wifi_tx_info_t *info, esp_now_send_status_t status) {
  Serial.print("ESP-NOW send -> ");
  Serial.println(status == ESP_NOW_SEND_SUCCESS ? "OK" : "FAIL");
  sendDone = true;
}

void setup() {
  Serial.begin(115200);
  delay(300);

  // 🔌 VCC por GPIO
  pinMode(DHT_VCC_GPIO, OUTPUT);
  digitalWrite(DHT_VCC_GPIO, HIGH);
  delay(800);  // tiempo para estabilizar DHT22

  WiFi.mode(WIFI_STA);
  WiFi.disconnect();
  esp_wifi_set_channel(6, WIFI_SECOND_CHAN_NONE);

  if (esp_now_init() != ESP_OK) {
    Serial.println("❌ Error inicializando ESP-NOW");
    return;
  }

  esp_now_register_send_cb(onSend);

  esp_now_peer_info_t peerInfo = {};
  memcpy(peerInfo.peer_addr, receiverMAC, 6);
  peerInfo.channel = 6;
  peerInfo.encrypt = false;

  if (esp_now_add_peer(&peerInfo) != ESP_OK) {
    Serial.println("❌ Error agregando peer");
    return;
  }

  dht1.begin();
  dht2.begin();
  dht3.begin();

  Serial.println("📡 Emisor listo con 3 DHT22");
}

void loop() {

  // 📊 Leer sensores
  data.t1 = dht1.readTemperature();
  data.h1 = dht1.readHumidity();
  data.t2 = dht2.readTemperature();
  data.h2 = dht2.readHumidity();
  data.t3 = dht3.readTemperature();
  data.h3 = dht3.readHumidity();

  Serial.println("📤 Enviando datos...");
  sendDone = false;

  esp_now_send(receiverMAC, (uint8_t *)&data, sizeof(data));

  // ⏳ Esperar confirmación (máx 2s)
  unsigned long start = millis();
  while (!sendDone && millis() - start < 2000) {
    delay(10);
  }

  if (sendDone) {
    Serial.println("✅ Envío confirmado");
  } else {
    Serial.println("⚠️ Timeout esperando confirmación");
  }

  Serial.println("😴 Entrando en deep sleep 60 segundos...\n");

  // 💤 Deep sleep 8 minutos
esp_sleep_enable_timer_wakeup(480ULL * 1000000ULL);
esp_deep_sleep_start();

}
