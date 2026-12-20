# Yangın (Ateş ve Duman) Algılama Sistemi

Görüntü İşleme dersi projesi. Python ve OpenCV ile klasik görüntü işleme
yöntemleri kullanılarak **fotoğraf**, **video** ve **canlı kamera** görüntüsünde
ateş ve duman algılanır. Derin öğrenme modeli kullanılmaz.

## Durum

- [x] 1. aşama: Fotoğraftan ateş algılama
- [x] 2. aşama: Duman algılama + video desteği + hareket filtresi
- [x] **3. aşama:** Canlı kamera, alarm sistemi ve arayüz

## Kurulum

```bash
python -m venv .venv
.venv\Scripts\activate        # Windows
# source .venv/bin/activate   # macOS / Linux
pip install -r requirements.txt
```

## Kullanım

### Arayüz ile (önerilen)
```bash
python gui.py
```

Tek pencerede her şey:

- **Fotoğraf Yükle / Video Yükle:** dosya seçme penceresi açılır
- **Kamerayı Aç / Kapat:** canlı kamera (kamera numarası ayarlardan seçilir)
- **Durdur**, **Ekran Görüntüsü Al**
- **Ayarlar:** ateş ve duman algılamayı ayrı ayrı açıp kapatma, hareket filtresi,
  video/kamera kaydı
- **Görünüm:** sonuç, ateş maskesi ya da duman maskesi (görüntü işleme adımlarını
  göstermek için)
- **Durum:** Normal / Algılama var / YANGIN ALARMI
- **Olay kaydı:** alarmlar, kayıtlar ve açılan kaynaklar

### Komut satırı ile
```bash
python main.py --foto ornekler/ates.jpg
python main.py --video ornekler/yangin.mp4 --kaydet
python main.py --kamera            # varsayılan kamera (0)
python main.py --kamera 1          # ikinci kamera
```

Video / kamera penceresinde: `q` veya `ESC` çıkış, `s` ekran görüntüsü.

## Dosyalar

| Dosya | Görevi |
|---|---|
| `detector.py` | Ateş ve duman dedektörleri, hareket filtresi, çizim |
| `alarm.py` | Zamansal doğrulama, sesli alarm, kayıt |
| `main.py` | Ortak işleme sınıfı (`Isleyici`), komut satırı |
| `gui.py` | Tkinter arayüzü (görüntü pencerenin içinde gösterilir) |

## Yöntem

### Ateş
1. **Gaussian bulanıklaştırma** ile gürültü azaltılır.
2. Üç renk kuralını birden sağlayan pikseller ateş adayıdır:
   - **HSV:** ton 0–35, doygunluk ≥ 90, parlaklık ≥ 170
   - **RGB:** R > 180 ve R ≥ G > B
   - **YCrCb:** Y > Cb ve Cr − Cb > 40
3. **Morfolojik açma / kapama**, ardından **kontur** ve alan filtresi.

### Duman
1. Duman grimsidir: **düşük doygunluk** (S < 40), orta parlaklık (100 < V < 220)
   ve R, G, B değerleri birbirine yakın (en büyük fark < 20).
2. Gri duvar, tavan, gri kıyafet de bu renge uyduğu için ek koşullar var:
   - Video/kamerada yalnızca **hem gri hem hareketli** pikseller alınır
     (duman sürüklenir, duvar durur).
   - Bölge görüntünün %40'ından büyük olamaz.
   - Duman bulanıktır: bölgedeki **Canny kenar yoğunluğu** %5'in altında olmalı
     (desenli kıyafet, kitaplık vb. elenir).
3. Tek fotoğrafta hareket bilgisi olmadığından, fotoğrafta duman **yalnızca ateş de
   bulunduysa** raporlanır.

### Hareket filtresi (video / kamera)
**MOG2 arka plan çıkarma** ile hareket maskesi üretilir, son birkaç karenin
maskesi birleştirilir. Sabit renk bölgeleri (kırmızı tabela, gri duvar vb.) elenir.
İlk 30 kare atlanır; görüntünün yarısından fazlası birden değişirse (kameranın
parlaklık ayarı, ışık açılıp kapanması) o kare hareket sayılmaz.

### Alarm
Tek karelik hatalı algılamalar alarm çaldırmasın diye **son 15 karenin en az 8'inde**
algılama olması beklenir. Alarm çaldığında:
- sesli uyarı verilir (Windows'ta `winsound`),
- ekranın üstünde kırmızı uyarı bandı çıkar,
- o anın görüntüsü `kayitlar/` klasörüne kaydedilir,
- olay `kayitlar/olay_kaydi.csv` dosyasına yazılır.

## Sınırlamalar

- Renk tabanlı yöntem olduğu için turuncu ışık, gün batımı, kırmızı kıyafet gibi
  nesneler fotoğrafta yanlış ateş olarak algılanabilir. Video ve kamerada hareket
  filtresi bunu büyük ölçüde azaltır.
- Tek fotoğrafta hareket bilgisi olmadığı için duman yalnızca ateşle birlikte
  raporlanır; sadece duman olan bir fotoğrafta duman bulunmaz.
- Kamerada düz gri renkli, hareket eden bir nesne (ör. gri tişörtlü biri) yine de
  kısa süreli duman algılanmasına yol açabilir; alarm için 15 karenin 8'inde
  algılama gerektiğinden bu genelde alarma dönüşmez.
- Eşik değerleri `detector.py` içinden ortam ışığına göre ayarlanabilir.
