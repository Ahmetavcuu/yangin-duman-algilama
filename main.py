import argparse
import os
import time

import cv2
import numpy as np

from alarm import AlarmYoneticisi, alarm_bandi_ciz
from detector import AtesDedektoru, DumanDedektoru, HareketFiltresi, ciz

CIKTI_KLASORU = "ciktilar"


def boyutlandir(kare, max_genislik):
    h, w = kare.shape[:2]
    if w <= max_genislik:
        return kare
    oran = max_genislik / w
    return cv2.resize(kare, (max_genislik, int(h * oran)), interpolation=cv2.INTER_AREA)


def goruntu_oku(yol):
    try:
        veri = np.fromfile(yol, dtype=np.uint8)
    except OSError:
        return None
    return cv2.imdecode(veri, cv2.IMREAD_COLOR)


def kaynak_ac(kaynak):
    if isinstance(kaynak, int) and os.name == "nt":
        return cv2.VideoCapture(kaynak, cv2.CAP_DSHOW)
    return cv2.VideoCapture(kaynak)


class Isleyici:
    def __init__(self, bildir=None):
        self.ates_d = AtesDedektoru()
        self.duman_d = DumanDedektoru()
        self.hareket = HareketFiltresi()
        self.alarm = AlarmYoneticisi(bildir=bildir)

    def isle(self, kare, ates_acik=True, duman_acik=True, hareket_acik=True, foto=False):
        bos = np.zeros(kare.shape[:2], np.uint8)
        hm = None
        if not foto:
            hm_hesap = self.hareket.maske(kare)
            hm = hm_hesap if hareket_acik else None

        ates, ates_maske = self.ates_d.algila(kare, hm) if ates_acik else ([], bos)
        duman, duman_maske = self.duman_d.algila(kare, hm) if duman_acik else ([], bos)
        if foto and not ates:
            duman = []

        sonuc = ciz(kare.copy(), ates, duman)
        aktif = [] if foto else self.alarm.guncelle(sonuc, bool(ates), bool(duman))
        alarm_bandi_ciz(sonuc, aktif)
        return {"sonuc": sonuc, "ates_maske": ates_maske, "duman_maske": duman_maske,
                "ates": ates, "duman": duman, "alarm": aktif}


def fotograf_isle(yol, kaydet=False):
    goruntu = goruntu_oku(yol)
    if goruntu is None:
        print(f"Goruntu okunamadi: {yol}")
        return
    goruntu = boyutlandir(goruntu, 900)

    s = Isleyici().isle(goruntu, foto=True)
    print(f"Ates bolgesi: {len(s['ates'])}   Duman bolgesi: {len(s['duman'])}")

    cv2.imshow("Sonuc", s["sonuc"])
    cv2.imshow("Ates maskesi", s["ates_maske"])
    cv2.imshow("Duman maskesi", s["duman_maske"])
    if kaydet:
        os.makedirs(CIKTI_KLASORU, exist_ok=True)
        hedef = os.path.join(CIKTI_KLASORU, "sonuc_" + os.path.basename(yol))
        cv2.imwrite(hedef, s["sonuc"])
        print(f"Kaydedildi: {hedef}")
    print("Kapatmak icin bir tusa basin...")
    cv2.waitKey(0)
    cv2.destroyAllWindows()


def akis_isle(kaynak, kaydet=False, hareket_kullan=True):
    cap = kaynak_ac(kaynak)
    if not cap.isOpened():
        print(f"Kaynak acilamadi: {kaynak}")
        return

    isleyici = Isleyici()
    yazici = None
    kaynak_fps = cap.get(cv2.CAP_PROP_FPS) or 25
    onceki = time.time()

    while True:
        ok, kare = cap.read()
        if not ok:
            break
        kare = boyutlandir(kare, 640)
        goster = isleyici.isle(kare, hareket_acik=hareket_kullan)["sonuc"]

        simdi = time.time()
        fps = 1.0 / max(simdi - onceki, 1e-6)
        onceki = simdi
        cv2.putText(goster, f"FPS: {fps:.1f}", (10, goster.shape[0] - 10),
                    cv2.FONT_HERSHEY_SIMPLEX, 0.6, (0, 255, 0), 2)

        if kaydet:
            if yazici is None:
                os.makedirs(CIKTI_KLASORU, exist_ok=True)
                hedef = os.path.join(CIKTI_KLASORU, time.strftime("kayit_%Y%m%d_%H%M%S.mp4"))
                h, w = goster.shape[:2]
                yazici = cv2.VideoWriter(hedef, cv2.VideoWriter_fourcc(*"mp4v"),
                                         kaynak_fps, (w, h))
                print(f"Kayit: {hedef}")
            yazici.write(goster)

        cv2.imshow("Yangin Algilama (q: cikis, s: ekran goruntusu)", goster)
        tus = cv2.waitKey(1) & 0xFF
        if tus in (ord("q"), 27):
            break
        if tus == ord("s"):
            os.makedirs(CIKTI_KLASORU, exist_ok=True)
            hedef = os.path.join(CIKTI_KLASORU, time.strftime("ekran_%Y%m%d_%H%M%S.jpg"))
            cv2.imwrite(hedef, goster)
            print(f"Ekran goruntusu: {hedef}")

    cap.release()
    if yazici is not None:
        yazici.release()
    cv2.destroyAllWindows()


def main():
    p = argparse.ArgumentParser(description="Ates ve duman algilama")
    grup = p.add_mutually_exclusive_group(required=True)
    grup.add_argument("--foto", help="Fotograf dosyasi yolu")
    grup.add_argument("--video", help="Video dosyasi yolu")
    grup.add_argument("--kamera", type=int, nargs="?", const=0,
                      help="Kamera numarasi (varsayilan 0)")
    p.add_argument("--kaydet", action="store_true", help="Sonucu ciktilar/ klasorune kaydet")
    p.add_argument("--hareketsiz", action="store_true",
                   help="Hareket filtresini kapat (daha cok yanlis alarm)")
    a = p.parse_args()

    if a.foto:
        fotograf_isle(a.foto, a.kaydet)
    elif a.video:
        akis_isle(a.video, a.kaydet, not a.hareketsiz)
    else:
        akis_isle(a.kamera, a.kaydet, not a.hareketsiz)


if __name__ == "__main__":
    main()
