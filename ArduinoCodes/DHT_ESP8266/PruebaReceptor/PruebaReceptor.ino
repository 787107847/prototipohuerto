#include <RH_NRF24.h>
#include <EEPROM.h>

int gatewayID = EEPROM.read(0);
 
RH_NRF24 nrf24(2, 4); // use this for NodeMCU Amica/AdaFruit Huzzah ESP8266 Feather
 
void setup()
{
  Serial.begin(115200);
  Serial.print("Receiver Started, ID: ");
  Serial.print(gatewayID);
  Serial.println();
  nrf24.init();
  nrf24.setChannel(3);
  nrf24.setRF(RH_NRF24::DataRate2Mbps, RH_NRF24::TransmitPower0dBm);
}
 
void loop()
{
  if (nrf24.available())
  {
    Serial.print("Sí!");
    
  } 
  else 
  {
 
    Serial.println("No");
  }
delay(5000);
}