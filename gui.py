import base64
import os
import time
import tkinter as tk
from tkinter import filedialog, messagebox, ttk

import cv2

from main import CIKTI_KLASORU, Isleyici, boyutlandir, goruntu_oku, kaynak_ac

EKRAN_W, EKRAN_H = 800, 540
GORUNUMLER = ["Sonuç", "Ateş maskesi", "Duman maskesi"]
ANAHTAR = {"Sonuç": "sonuc", "Ateş maskesi": "ates_maske", "Duman maskesi": "duman_maske"}

RENK_ARKA = "#1e1e24"
RENK_PANEL = "#2a2a33"
RENK_YAZI = "#f0f0f0"


def alana_sigdir(kare, w, h):
    kh, kw = kare.shape[:2]
    oran = min(w / kw, h / kh)
    yeni = (max(1, int(kw * oran)), max(1, int(kh * oran)))
    return cv2.resize(kare, yeni, interpolation=cv2.INTER_AREA if oran < 1 else cv2.INTER_LINEAR)


def tk_resmi(kare):
    ok, tampon = cv2.imencode(".png", kare, [cv2.IMWRITE_PNG_COMPRESSION, 1])
    return tk.PhotoImage(data=base64.b64encode(tampon.tobytes()).decode("ascii"))


class Uygulama:
    def __init__(self, kok):
        self.kok = kok
        kok.title("Yangın Algılama Sistemi")
        kok.configure(bg=RENK_ARKA)
        kok.resizable(False, False)
        kok.protocol("WM_DELETE_WINDOW", self.kapat)

        self.cap = None
        self.kaynak_turu = None
        self.isleyici = None
        self.son = None
        self.yazici = None
        self.nesil = 0
        self.onceki_zaman = time.time()

        self._arayuz_kur()
        self._bos_ekran("Başlamak için soldan bir kaynak seçin")

    def _arayuz_kur(self):
        sol = tk.Frame(self.kok, bg=RENK_PANEL, padx=14, pady=14)
        sol.pack(side=tk.LEFT, fill=tk.Y)

        tk.Label(sol, text="🔥 Yangın Algılama", font=("Segoe UI", 15, "bold"),
                 bg=RENK_PANEL, fg=RENK_YAZI).pack(anchor="w", pady=(0, 12))

        dugme = dict(font=("Segoe UI", 10), width=24, height=2, relief="flat",
                     cursor="hand2", activebackground="#555")
        tk.Button(sol, text="🖼  Fotoğraf Yükle", bg="#3b6ea5", fg="white",
                  command=self.foto_yukle, **dugme).pack(pady=3)
        tk.Button(sol, text="🎞  Video Yükle", bg="#3b6ea5", fg="white",
                  command=self.video_yukle, **dugme).pack(pady=3)
        self.kamera_btn = tk.Button(sol, text="📷  Kamerayı Aç", bg="#2e8b57", fg="white",
                                    command=self.kamera_ac_kapat, **dugme)
        self.kamera_btn.pack(pady=3)
        tk.Button(sol, text="⏹  Durdur", bg="#7a3b3b", fg="white",
                  command=self.durdur, **dugme).pack(pady=3)
        tk.Button(sol, text="💾  Ekran Görüntüsü Al", bg="#555", fg="white",
                  command=self.ekran_goruntusu, **dugme).pack(pady=3)

        ayar = tk.LabelFrame(sol, text=" Ayarlar ", bg=RENK_PANEL, fg=RENK_YAZI,
                             font=("Segoe UI", 9, "bold"), padx=8, pady=6)
        ayar.pack(fill=tk.X, pady=(12, 6))
        self.ates_acik = tk.BooleanVar(value=True)
        self.duman_acik = tk.BooleanVar(value=True)
        self.hareket_acik = tk.BooleanVar(value=True)
        self.kaydet = tk.BooleanVar(value=False)
        kutu = dict(bg=RENK_PANEL, fg=RENK_YAZI, selectcolor=RENK_ARKA,
                    activebackground=RENK_PANEL, activeforeground=RENK_YAZI, anchor="w")
        tk.Checkbutton(ayar, text="Ateş algıla", variable=self.ates_acik,
                       command=self.ayar_degisti, **kutu).pack(fill=tk.X)
        tk.Checkbutton(ayar, text="Duman algıla", variable=self.duman_acik,
                       command=self.ayar_degisti, **kutu).pack(fill=tk.X)
        tk.Checkbutton(ayar, text="Hareket filtresi (önerilir)",
                       variable=self.hareket_acik, **kutu).pack(fill=tk.X)
        tk.Checkbutton(ayar, text="Video / kamerayı kaydet", variable=self.kaydet,
                       **kutu).pack(fill=tk.X)

        satir = tk.Frame(ayar, bg=RENK_PANEL)
        satir.pack(fill=tk.X, pady=(6, 0))
        tk.Label(satir, text="Kamera no:", bg=RENK_PANEL, fg=RENK_YAZI).pack(side=tk.LEFT)
        self.kamera_no = tk.Spinbox(satir, from_=0, to=5, width=4)
        self.kamera_no.pack(side=tk.LEFT, padx=6)

        satir2 = tk.Frame(ayar, bg=RENK_PANEL)
        satir2.pack(fill=tk.X, pady=(6, 0))
        tk.Label(satir2, text="Görünüm:", bg=RENK_PANEL, fg=RENK_YAZI).pack(side=tk.LEFT)
        self.gorunum = ttk.Combobox(satir2, values=GORUNUMLER, state="readonly", width=15)
        self.gorunum.current(0)
        self.gorunum.bind("<<ComboboxSelected>>", lambda e: self.goster())
        self.gorunum.pack(side=tk.LEFT, padx=6)

        self.durum = tk.Label(sol, text="Hazır", font=("Segoe UI", 11, "bold"),
                              bg="#444", fg="white", pady=8)
        self.durum.pack(fill=tk.X, pady=(8, 4))
        self.bilgi = tk.Label(sol, text="", bg=RENK_PANEL, fg="#aaa", font=("Segoe UI", 9),
                              justify="left", anchor="w")
        self.bilgi.pack(fill=tk.X)

        tk.Label(sol, text="Olay kaydı", bg=RENK_PANEL, fg=RENK_YAZI,
                 font=("Segoe UI", 9, "bold")).pack(anchor="w", pady=(8, 2))
        self.olaylar = tk.Listbox(sol, height=8, width=34, bg=RENK_ARKA, fg=RENK_YAZI,
                                  borderwidth=0, highlightthickness=0, font=("Consolas", 8))
        self.olaylar.pack(fill=tk.X)

        sag = tk.Frame(self.kok, bg="black", width=EKRAN_W, height=EKRAN_H)
        sag.pack(side=tk.RIGHT, padx=10, pady=10)
        sag.pack_propagate(False)
        self.ekran = tk.Label(sag, bg="black")
        self.ekran.pack(expand=True)

    def _bos_ekran(self, yazi):
        self.ekran.configure(image="", text=yazi, fg="#888", font=("Segoe UI", 13))
        self.ekran.image = None

    def olay_ekle(self, mesaj):
        self.olaylar.insert(0, time.strftime("%H:%M:%S  ") + mesaj)
        if self.olaylar.size() > 200:
            self.olaylar.delete(200, tk.END)

    def durum_yaz(self, yazi, renk):
        self.durum.configure(text=yazi, bg=renk)

    def foto_yukle(self):
        yol = filedialog.askopenfilename(
            title="Fotoğraf seç",
            filetypes=[("Görüntüler", "*.jpg *.jpeg *.png *.bmp *.webp"), ("Tüm dosyalar", "*.*")])
        if not yol:
            return
        self.durdur()
        kare = goruntu_oku(yol)
        if kare is None:
            messagebox.showerror("Hata", f"Görüntü okunamadı:\n{yol}")
            return
        kare = boyutlandir(kare, 900)
        self.kaynak_turu = "foto"
        self.foto_kare = kare
        self.isleyici = Isleyici(bildir=self.olay_ekle)
        self._foto_isle()
        self.olay_ekle(f"Fotoğraf: {os.path.basename(yol)}")

    def _foto_isle(self):
        self.son = self.isleyici.isle(self.foto_kare, self.ates_acik.get(),
                                      self.duman_acik.get(), foto=True)
        self.goster()
        a, d = len(self.son["ates"]), len(self.son["duman"])
        if a:
            self.durum_yaz(f"🔥 ATEŞ BULUNDU ({a} bölge)", "#c0392b")
        else:
            self.durum_yaz("✔ Ateş bulunamadı", "#2e8b57")
        self.bilgi.configure(text=f"Ateş bölgesi: {a}   Duman bölgesi: {d}")

    def video_yukle(self):
        yol = filedialog.askopenfilename(
            title="Video seç",
            filetypes=[("Videolar", "*.mp4 *.avi *.mov *.mkv *.wmv"), ("Tüm dosyalar", "*.*")])
        if yol:
            self.baslat(yol, "video", f"Video: {os.path.basename(yol)}")

    def kamera_ac_kapat(self):
        if self.kaynak_turu == "kamera" and self.cap is not None:
            self.durdur()
            return
        try:
            no = int(self.kamera_no.get())
        except ValueError:
            no = 0
        self.baslat(no, "kamera", f"Kamera {no} açıldı")

    def baslat(self, kaynak, tur, mesaj):
        self.durdur()
        self._bos_ekran("Açılıyor...")
        self.kok.update_idletasks()
        cap = kaynak_ac(kaynak)
        if not cap.isOpened():
            self._bos_ekran("Kaynak açılamadı")
            messagebox.showerror("Hata", "Kaynak açılamadı.\n\n"
                                 "Kamera ise başka bir program kullanıyor olabilir ya da "
                                 "farklı bir kamera numarası deneyin.\n"
                                 "Video ise dosya adında Türkçe karakter olmamasını deneyin.")
            return
        self.cap = cap
        self.kaynak_turu = tur
        self.fps = cap.get(cv2.CAP_PROP_FPS) or 25
        self.isleyici = Isleyici(bildir=self.olay_ekle)
        self.olay_ekle(mesaj)
        self.durum_yaz("Arka plan öğreniliyor...", "#666")
        if tur == "kamera":
            self.kamera_btn.configure(text="📷  Kamerayı Kapat", bg="#b8860b")
        self.nesil += 1
        self.onceki_zaman = time.time()
        self.dongu(self.nesil)

    def dongu(self, nesil):
        if nesil != self.nesil or self.cap is None:
            return
        basla = time.time()
        ok, kare = self.cap.read()
        if not ok:
            bitti = self.kaynak_turu == "video"
            self.durdur()
            self.olay_ekle("Video bitti" if bitti else "Kameradan görüntü alınamadı")
            return

        kare = boyutlandir(kare, 640)
        self.son = self.isleyici.isle(kare, self.ates_acik.get(), self.duman_acik.get(),
                                      self.hareket_acik.get())
        self._kayit_yaz(self.son["sonuc"])
        self.goster()
        self._durum_guncelle()

        simdi = time.time()
        fps = 1.0 / max(simdi - self.onceki_zaman, 1e-6)
        self.onceki_zaman = simdi
        self.bilgi.configure(text=f"FPS: {fps:4.1f}   Ateş: {len(self.son['ates'])}   "
                                  f"Duman: {len(self.son['duman'])}")

        bekle = 1
        if self.kaynak_turu == "video":
            bekle = max(1, int(1000 / self.fps - (time.time() - basla) * 1000))
        self.kok.after(bekle, self.dongu, nesil)

    def _durum_guncelle(self):
        s = self.son
        if s["alarm"]:
            self.durum_yaz("🚨 YANGIN ALARMI: " + " + ".join(s["alarm"]), "#c0392b")
        elif s["ates"] or s["duman"]:
            self.durum_yaz("⚠ Algılama var, doğrulanıyor...", "#d68910")
        elif self.isleyici.hareket.sayac < self.isleyici.hareket.isinma_karesi:
            self.durum_yaz("Arka plan öğreniliyor...", "#666")
        else:
            self.durum_yaz("✔ Normal", "#2e8b57")

    def _kayit_yaz(self, kare):
        if not self.kaydet.get():
            if self.yazici is not None:
                self.yazici.release()
                self.yazici = None
                self.olay_ekle("Kayıt durduruldu")
            return
        if self.yazici is None:
            os.makedirs(CIKTI_KLASORU, exist_ok=True)
            hedef = os.path.join(CIKTI_KLASORU, time.strftime("kayit_%Y%m%d_%H%M%S.mp4"))
            h, w = kare.shape[:2]
            fps = self.fps if self.kaynak_turu == "video" else 20
            self.yazici = cv2.VideoWriter(hedef, cv2.VideoWriter_fourcc(*"mp4v"), fps, (w, h))
            self.olay_ekle(f"Kayıt başladı: {os.path.basename(hedef)}")
        self.yazici.write(kare)

    def goster(self):
        if self.son is None:
            return
        kare = self.son[ANAHTAR[self.gorunum.get()]]
        resim = tk_resmi(alana_sigdir(kare, EKRAN_W, EKRAN_H))
        self.ekran.configure(image=resim, text="")
        self.ekran.image = resim

    def ayar_degisti(self):
        if self.kaynak_turu == "foto" and self.isleyici is not None:
            self._foto_isle()

    def ekran_goruntusu(self):
        if self.son is None:
            messagebox.showinfo("Bilgi", "Önce bir fotoğraf, video ya da kamera açın.")
            return
        os.makedirs(CIKTI_KLASORU, exist_ok=True)
        hedef = os.path.join(CIKTI_KLASORU, time.strftime("ekran_%Y%m%d_%H%M%S.jpg"))
        cv2.imwrite(hedef, self.son[ANAHTAR[self.gorunum.get()]])
        self.olay_ekle(f"Kaydedildi: {os.path.basename(hedef)}")

    def durdur(self):
        self.nesil += 1
        if self.cap is not None:
            self.cap.release()
            self.cap = None
            self.durum_yaz("Durduruldu", "#444")
        if self.yazici is not None:
            self.yazici.release()
            self.yazici = None
            self.olay_ekle("Kayıt kaydedildi")
        if self.kaynak_turu in ("video", "kamera"):
            self.kaynak_turu = None
        self.kamera_btn.configure(text="📷  Kamerayı Aç", bg="#2e8b57")

    def kapat(self):
        self.durdur()
        self.kok.destroy()


if __name__ == "__main__":
    kok = tk.Tk()
    Uygulama(kok)
    kok.mainloop()
