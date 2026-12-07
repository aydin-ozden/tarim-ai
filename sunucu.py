import csv
import json
import os
import socket
import sys
import threading
import time
import urllib.request
from datetime import datetime

import serial
import serial.tools.list_ports

BITKI = "domates"
MODEL = "qwen2.5:7b"
AI_ARALIGI = 6          # her 6 okumada bir (~1 dk) AI tavsiyesi
TCP_PORT = 5000         # ESP-01 kullanilirsa buraya baglanir
BAUD = 9600
KAYIT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "veriler.csv")

sayac = 0
kilit = threading.Lock()


def tavsiye_al(havaSic, havaNem, toprakNem):
    prompt = f"""Sen bir tarım uzmanısın. {BITKI} yetiştiriyorum.
Sensör verileri:
- Hava sıcaklığı: {havaSic}°C
- Hava nemi: %{havaNem}
- Toprak nemi: %{toprakNem}
Durumu kısaca değerlendir, en fazla 3 maddelik Türkçe tavsiye ver."""

    istek = json.dumps({
        "model": MODEL,
        "messages": [
            {"role": "system", "content": "Sadece Türkçe yaz. Asla Çince, İngilizce veya başka bir dil kullanma. Kısa ve net ol."},
            {"role": "user", "content": prompt},
        ],
        "stream": False,
        "options": {"temperature": 0.3}
    }).encode("utf-8")

    req = urllib.request.Request(
        "http://localhost:11434/api/chat",
        data=istek,
        headers={"Content-Type": "application/json"}
    )
    try:
        with urllib.request.urlopen(req, timeout=180) as cevap:
            return json.loads(cevap.read())["message"]["content"]
    except Exception as e:
        return f"AI'ya ulaşılamadı: {e}"


def kaydet(havaSic, havaNem, toprakNem, kaynak):
    yeni = not os.path.exists(KAYIT)
    with open(KAYIT, "a", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        if yeni:
            w.writerow(["zaman", "hava_sicaklik", "hava_nem", "toprak_nem", "kaynak"])
        w.writerow([datetime.now().isoformat(timespec="seconds"), havaSic, havaNem, toprakNem, kaynak])


def isle(satir, kaynak):
    """'sicaklik,nem,toprakNem' satirini isler ('Gonderiliyor: ' oneki olabilir)."""
    global sayac
    satir = satir.strip()
    if ":" in satir:
        satir = satir.split(":", 1)[1].strip()
    parcalar = satir.split(",")
    if len(parcalar) != 3:
        if satir:
            print(f"[{kaynak}] {satir}")
        return
    try:
        havaSic, havaNem, toprakNem = (float(p) for p in parcalar)
    except ValueError:
        return

    with kilit:
        zaman = datetime.now().strftime("%H:%M:%S")
        print(f"{zaman} Hava: {havaSic:.1f}°C, %{havaNem:.0f} | Toprak nemi: %{toprakNem:.0f}")
        kaydet(havaSic, havaNem, toprakNem, kaynak)
        sayac += 1
        if sayac % AI_ARALIGI == 1:   # ilk okumada ve sonra her AI_ARALIGI okumada bir
            threading.Thread(target=ai_yazdir, args=(havaSic, havaNem, toprakNem), daemon=True).start()


def ai_yazdir(havaSic, havaNem, toprakNem):
   
    tavsiye = tavsiye_al(f"{havaSic:.1f}", f"{havaNem:.0f}", f"{toprakNem:.0f}")
    with kilit:
        print("\n--- AI Tavsiyesi ---")
        print(tavsiye)
        print("--------------------\n")


def arduino_portu_bul():
    if len(sys.argv) > 1:
        return sys.argv[1]
    for p in serial.tools.list_ports.comports():
        if "arduino" in (p.description or "").lower() or p.vid == 0x2341:
            return p.device
    return None


def seri_dinle():
    while True:
        port = arduino_portu_bul()
        if not port:
            print("Arduino bulunamadı, 5 sn sonra tekrar denenecek...")
            time.sleep(5)
            continue
        try:
            with serial.Serial(port, BAUD, timeout=1) as s:
                print(f"Seri port dinleniyor: {port}")
                while True:
                    satir = s.readline().decode("utf-8", errors="ignore")
                    if satir:
                        isle(satir, "USB")
        except serial.SerialException as e:
            print(f"Seri port hatası ({port}): {e} — 5 sn sonra tekrar...")
            time.sleep(5)


def tcp_dinle():
    s = socket.socket()
    s.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
    s.bind(("0.0.0.0", TCP_PORT))
    s.listen()
    print(f"TCP dinleniyor: port {TCP_PORT} (ESP-01 için)")
    while True:
        conn, addr = s.accept()
        with conn:
            conn.settimeout(5)
            try:
                veri = conn.recv(1024).decode(errors="ignore")
            except socket.timeout:
                continue
        for satir in veri.splitlines():
            isle(satir, f"ESP {addr[0]}")


if __name__ == "__main__":
    print("Veri bekleniyor... (Ctrl+C ile çık)")
    threading.Thread(target=tcp_dinle, daemon=True).start()
    try:
        seri_dinle()
    except KeyboardInterrupt:
        print("\nÇıkılıyor.")
