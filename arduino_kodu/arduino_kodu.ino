#include <DHT.h>

// Veri USB seri port uzerinden bilgisayara gonderiliyor (sunucu.py okuyor).
// Not: Misafir WiFi cihazlarin birbirine erismesini engelledigi icin ESP-01/TCP kullanilmiyor.

#define DHT_PIN 8
#define DHT_TIP DHT11

#define KURU  1006
#define ISLAK 385


DHT dht(DHT_PIN, DHT_TIP);

void setup() {
  Serial.begin(9600);
  dht.begin();
  delay(2000);
}

void loop() {
  float havaSic = dht.readTemperature();
  float havaNem = dht.readHumidity();
  int toprakNem = constrain(map(analogRead(A0), KURU, ISLAK, 0, 100), 0, 100);

  if (isnan(havaSic) || isnan(havaNem)) {
    Serial.println("DHT okunamadi!");
  } else {
    String veri = String(havaSic) + "," + String(havaNem) + "," + String(toprakNem);
    Serial.println("Gonderiliyor: " + veri);
  }
  delay(10000);
}
