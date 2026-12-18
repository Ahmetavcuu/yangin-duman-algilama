import cv2
import numpy as np

KERNEL = cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (5, 5))


def maske_temizle(maske, acma=1, kapama=2):
    maske = cv2.morphologyEx(maske, cv2.MORPH_OPEN, KERNEL, iterations=acma)
    maske = cv2.morphologyEx(maske, cv2.MORPH_CLOSE, KERNEL, iterations=kapama)
    return maske


def kutulari_bul(maske, min_alan):
    konturlar, _ = cv2.findContours(maske, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)
    return [cv2.boundingRect(c) for c in konturlar if cv2.contourArea(c) >= min_alan]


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

    def algila(self, kare):
        maske = self.maske(kare)
        return kutulari_bul(maske, self.min_alan), maske


def ciz(kare, ates_kutulari):
    for (x, y, w, h) in ates_kutulari:
        cv2.rectangle(kare, (x, y), (x + w, y + h), (0, 0, 255), 2)
        cv2.putText(kare, "ATES", (x, max(y - 6, 12)), cv2.FONT_HERSHEY_SIMPLEX,
                    0.6, (0, 0, 255), 2)
    return kare
