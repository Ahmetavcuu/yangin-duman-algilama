import csv
import os
import threading
import time
from collections import deque
from datetime import datetime

import cv2


def _bip():
    try:
        import winsound
        winsound.Beep(1000, 400)
    except ImportError:
        print("\a", end="", flush=True)


class AlarmYoneticisi:
    def __init__(self, pencere=15, esik=8, bekleme_sn=5, klasor="kayitlar", bildir=None):
        self.bildir = bildir
        self.gecmis = {"ATES": deque(maxlen=pencere), "DUMAN": deque(maxlen=pencere)}
        self.esik = esik
        self.bekleme_sn = bekleme_sn
        self.klasor = klasor
        self.son_alarm = 0.0

    def guncelle(self, kare, ates_var, duman_var):
        self.gecmis["ATES"].append(1 if ates_var else 0)
        self.gecmis["DUMAN"].append(1 if duman_var else 0)
        aktif = [tur for tur, g in self.gecmis.items() if sum(g) >= self.esik]

        if aktif and time.time() - self.son_alarm > self.bekleme_sn:
            self.son_alarm = time.time()
            threading.Thread(target=_bip, daemon=True).start()
            self._kaydet(kare, aktif)
        return aktif

    def _kaydet(self, kare, aktif):
        os.makedirs(self.klasor, exist_ok=True)
        zaman = datetime.now()
        dosya = os.path.join(self.klasor, zaman.strftime("alarm_%Y%m%d_%H%M%S.jpg"))
        cv2.imwrite(dosya, kare)
        log = os.path.join(self.klasor, "olay_kaydi.csv")
        yeni = not os.path.exists(log)
        with open(log, "a", newline="", encoding="utf-8") as f:
            yazici = csv.writer(f)
            if yeni:
                yazici.writerow(["zaman", "tur", "goruntu"])
            yazici.writerow([zaman.isoformat(timespec="seconds"), "+".join(aktif), dosya])
        print(f"[ALARM] {zaman:%H:%M:%S} {' + '.join(aktif)} -> {dosya}")
        if self.bildir is not None:
            self.bildir(f"ALARM: {' + '.join(aktif)}  ->  {os.path.basename(dosya)}")


def alarm_bandi_ciz(kare, aktif):
    if not aktif:
        return kare
    cv2.rectangle(kare, (0, 0), (kare.shape[1], 40), (0, 0, 255), -1)
    cv2.putText(kare, "YANGIN ALARMI: " + " + ".join(aktif), (10, 28),
                cv2.FONT_HERSHEY_SIMPLEX, 0.8, (255, 255, 255), 2)
    return kare
