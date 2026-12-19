import argparse
import os
import time

import cv2

from detector import AtesDedektoru, DumanDedektoru, HareketFiltresi, ciz

CIKTI_KLASORU = "ciktilar"


def boyutlandir(kare, max_genislik):
    h, w = kare.shape[:2]
    if w <= max_genislik:
        return kare
    oran = max_genislik / w
    return cv2.resize(kare, (max_genislik, int(h * oran)), interpolation=cv2.INTER_AREA)


def fotograf_isle(yol, kaydet=False):
    goruntu = cv2.imread(yol)
    if goruntu is None:
        print(f"Goruntu okunamadi: {yol}")
        return
    goruntu = boyutlandir(goruntu, 900)

    ates, ates_maske = AtesDedektoru().algila(goruntu)
    duman, duman_maske = DumanDedektoru().algila(goruntu)
    if not ates:
        duman = []
    sonuc = ciz(goruntu.copy(), ates, duman)

    print(f"Ates bolgesi: {len(ates)}   Duman bolgesi: {len(duman)}")

    cv2.imshow("Sonuc", sonuc)
    cv2.imshow("Ates maskesi", ates_maske)
    cv2.imshow("Duman maskesi", duman_maske)
    if kaydet:
        os.makedirs(CIKTI_KLASORU, exist_ok=True)
        hedef = os.path.join(CIKTI_KLASORU, "sonuc_" + os.path.basename(yol))
        cv2.imwrite(hedef, sonuc)
        print(f"Kaydedildi: {hedef}")
    print("Kapatmak icin bir tusa basin...")
    cv2.waitKey(0)
    cv2.destroyAllWindows()


def video_isle(yol, kaydet=False, hareket_kullan=True):
    cap = cv2.VideoCapture(yol)
    if not cap.isOpened():
        print(f"Video acilamadi: {yol}")
        return

    ates_d, duman_d = AtesDedektoru(), DumanDedektoru()
    hareket = HareketFiltresi() if hareket_kullan else None
    yazici = None
    kaynak_fps = cap.get(cv2.CAP_PROP_FPS) or 25

    while True:
        ok, kare = cap.read()
        if not ok:
            break
        kare = boyutlandir(kare, 640)

        hm = hareket.maske(kare) if hareket else None
        ates, _ = ates_d.algila(kare, hm)
        duman, _ = duman_d.algila(kare, hm)
        goster = ciz(kare.copy(), ates, duman)

        if kaydet:
            if yazici is None:
                os.makedirs(CIKTI_KLASORU, exist_ok=True)
                hedef = os.path.join(CIKTI_KLASORU, time.strftime("kayit_%Y%m%d_%H%M%S.mp4"))
                h, w = goster.shape[:2]
                yazici = cv2.VideoWriter(hedef, cv2.VideoWriter_fourcc(*"mp4v"),
                                         kaynak_fps, (w, h))
                print(f"Kayit: {hedef}")
            yazici.write(goster)

        cv2.imshow("Yangin Algilama (q: cikis)", goster)
        if (cv2.waitKey(1) & 0xFF) in (ord("q"), 27):
            break

    cap.release()
    if yazici is not None:
        yazici.release()
    cv2.destroyAllWindows()


def main():
    p = argparse.ArgumentParser(description="Ates ve duman algilama")
    grup = p.add_mutually_exclusive_group(required=True)
    grup.add_argument("--foto", help="Fotograf dosyasi yolu")
    grup.add_argument("--video", help="Video dosyasi yolu")
    p.add_argument("--kaydet", action="store_true", help="Sonucu ciktilar/ klasorune kaydet")
    p.add_argument("--hareketsiz", action="store_true",
                   help="Hareket filtresini kapat (daha cok yanlis alarm)")
    a = p.parse_args()

    if a.foto:
        fotograf_isle(a.foto, a.kaydet)
    else:
        video_isle(a.video, a.kaydet, not a.hareketsiz)


if __name__ == "__main__":
    main()
