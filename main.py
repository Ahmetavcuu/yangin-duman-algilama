import argparse
import os

import cv2

from detector import AtesDedektoru, ciz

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
    sonuc = ciz(goruntu.copy(), ates)
    print(f"Ates bolgesi sayisi: {len(ates)}")

    cv2.imshow("Sonuc", sonuc)
    cv2.imshow("Ates maskesi", ates_maske)
    if kaydet:
        os.makedirs(CIKTI_KLASORU, exist_ok=True)
        hedef = os.path.join(CIKTI_KLASORU, "sonuc_" + os.path.basename(yol))
        cv2.imwrite(hedef, sonuc)
        print(f"Kaydedildi: {hedef}")
    print("Kapatmak icin bir tusa basin...")
    cv2.waitKey(0)
    cv2.destroyAllWindows()


def main():
    p = argparse.ArgumentParser(description="Fotograftan ates algilama")
    p.add_argument("--foto", required=True, help="Fotograf dosyasi yolu")
    p.add_argument("--kaydet", action="store_true", help="Sonucu ciktilar/ klasorune kaydet")
    a = p.parse_args()
    fotograf_isle(a.foto, a.kaydet)


if __name__ == "__main__":
    main()
