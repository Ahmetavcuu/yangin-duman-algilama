from collections import deque

import cv2
import numpy as np

KERNEL = cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (5, 5))


def maske_temizle(maske, acma=1, kapama=2):
    maske = cv2.morphologyEx(maske, cv2.MORPH_OPEN, KERNEL, iterations=acma)
    maske = cv2.morphologyEx(maske, cv2.MORPH_CLOSE, KERNEL, iterations=kapama)
    return maske


def kutulari_bul(maske, min_alan, hareket_maskesi=None, min_hareket_orani=0.05):
    konturlar, _ = cv2.findContours(maske, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)
    kutular = []
    for c in konturlar:
        if cv2.contourArea(c) < min_alan:
            continue
        x, y, w, h = cv2.boundingRect(c)
        if hareket_maskesi is not None:
            bolge = maske[y:y + h, x:x + w] > 0
            hareketli = hareket_maskesi[y:y + h, x:x + w][bolge] > 0
            if hareketli.mean() < min_hareket_orani:
                continue
        kutular.append((x, y, w, h))
    return kutular


class AtesDedektoru:
    def __init__(self, min_alan=300):
        self.min_alan = min_alan

    def maske(self, kare):
        bulanik = cv2.GaussianBlur(kare, (5, 5), 0)

        hsv = cv2.cvtColor(bulanik, cv2.COLOR_BGR2HSV)
        m_hsv = cv2.inRange(hsv, (0, 90, 170), (35, 255, 255))

        b, g, r = cv2.split(bulanik)
        m_rgb = ((r > 180) & (r >= g) & (g > b)).astype(np.uint8) * 255

        ycrcb = cv2.cvtColor(bulanik, cv2.COLOR_BGR2YCrCb)
        y, cr, cb = cv2.split(ycrcb)
        fark = cr.astype(np.int16) - cb.astype(np.int16)
        m_ycc = ((y > cb) & (fark > 40)).astype(np.uint8) * 255

        maske = cv2.bitwise_and(m_hsv, cv2.bitwise_and(m_rgb, m_ycc))
        return maske_temizle(maske)

    def algila(self, kare, hareket_maskesi=None):
        maske = self.maske(kare)
        return kutulari_bul(maske, self.min_alan, hareket_maskesi), maske


class DumanDedektoru:
    def __init__(self, min_alan=1500, max_alan_orani=0.40, max_kenar_yogunlugu=0.05):
        self.min_alan = min_alan
        self.max_alan_orani = max_alan_orani
        self.max_kenar_yogunlugu = max_kenar_yogunlugu

    def maske(self, kare):
        bulanik = cv2.GaussianBlur(kare, (7, 7), 0)
        hsv = cv2.cvtColor(bulanik, cv2.COLOR_BGR2HSV)
        s, v = hsv[:, :, 1], hsv[:, :, 2]
        m_renk = (s < 40) & (v > 100) & (v < 220)

        b, g, r = [k.astype(np.int16) for k in cv2.split(bulanik)]
        en_buyuk_fark = np.maximum(np.maximum(np.abs(r - g), np.abs(g - b)), np.abs(r - b))
        m_gri = en_buyuk_fark < 20

        maske = (m_renk & m_gri).astype(np.uint8) * 255
        return maske_temizle(maske, acma=1, kapama=3)

    def algila(self, kare, hareket_maskesi=None):
        maske = self.maske(kare)
        if hareket_maskesi is not None:
            maske = cv2.bitwise_and(maske, hareket_maskesi)
        adaylar = kutulari_bul(maske, self.min_alan)

        gri = cv2.cvtColor(kare, cv2.COLOR_BGR2GRAY)
        kenarlar = cv2.Canny(gri, 50, 150)
        max_alan = self.max_alan_orani * kare.shape[0] * kare.shape[1]
        sonuc = []
        for (x, y, w, h) in adaylar:
            if w * h > max_alan:
                continue
            yogunluk = np.count_nonzero(kenarlar[y:y + h, x:x + w]) / float(w * h)
            if yogunluk < self.max_kenar_yogunlugu:
                sonuc.append((x, y, w, h))
        return sonuc, maske


class HareketFiltresi:
    def __init__(self, isinma_karesi=30, hafiza=6, max_hareket_orani=0.5):
        self.bg = cv2.createBackgroundSubtractorMOG2(history=200, varThreshold=20,
                                                     detectShadows=False)
        self.buyuk_kernel = cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (15, 15))
        self.isinma_karesi = isinma_karesi
        self.max_hareket_orani = max_hareket_orani
        self.sayac = 0
        self.gecmis = deque(maxlen=hafiza)

    def maske(self, kare):
        on_plan = self.bg.apply(kare)
        self.sayac += 1
        if self.sayac < self.isinma_karesi:
            return np.zeros(kare.shape[:2], np.uint8)
        on_plan = cv2.medianBlur(on_plan, 5)
        if np.count_nonzero(on_plan) > self.max_hareket_orani * on_plan.size:
            on_plan[:] = 0
        on_plan = cv2.dilate(on_plan, self.buyuk_kernel, iterations=1)
        self.gecmis.append(on_plan)
        birlesik = self.gecmis[0].copy()
        for m in list(self.gecmis)[1:]:
            birlesik = cv2.bitwise_or(birlesik, m)
        return birlesik


def ciz(kare, ates_kutulari, duman_kutulari):
    for (x, y, w, h) in ates_kutulari:
        cv2.rectangle(kare, (x, y), (x + w, y + h), (0, 0, 255), 2)
        cv2.putText(kare, "ATES", (x, max(y - 6, 12)), cv2.FONT_HERSHEY_SIMPLEX,
                    0.6, (0, 0, 255), 2)
    for (x, y, w, h) in duman_kutulari:
        cv2.rectangle(kare, (x, y), (x + w, y + h), (200, 200, 200), 2)
        cv2.putText(kare, "DUMAN", (x, max(y - 6, 12)), cv2.FONT_HERSHEY_SIMPLEX,
                    0.6, (200, 200, 200), 2)
    return kare
