# 🌱 TarımAI — Yapay Zeka Destekli Toprak ve Ortam İzleme Sistemi

Arduino ile sıcaklık, hava nemi ve toprak nemini ölçen; verileri Python'da işleyip **çevrimdışı çalışan bir
yerel LLM (Ollama)** ile sulama/bakım tavsiyesi üreten kişisel proje.

## Donanım
- Arduino Uno
- DHT11 sıcaklık & nem sensörü (pin 8)
- Kapasitif/rezistif toprak nem sensörü (A0)
- ESP8266 (ESP-01) Wi-Fi modülü (opsiyonel, TCP üzerinden)
- MB102 breadboard güç modülü

## Nasıl çalışır?
1. `arduino_kodu/arduino_kodu.ino` sensörleri okur ve seri port üzerinden gönderir.
2. `sunucu.py` veriyi okur, `veriler.csv` dosyasına kaydeder.
3. Belirli aralıklarla veriyi yerel Ollama modeline (`qwen2.5:7b`) gönderir ve Türkçe tavsiye alır.

## Çalıştırma
```bash
pip install pyserial
ollama pull qwen2.5:7b
python sunucu.py
```

**Teknolojiler:** Arduino (C++), ESP8266, Python, Ollama
