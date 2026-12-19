# Yangın (Ateş ve Duman) Algılama Sistemi

Görüntü İşleme dersi projesi. Python ve OpenCV ile klasik görüntü işleme
yöntemleri kullanılarak fotoğraf, video ve canlı kamera görüntüsünde ateş ve
duman algılanması hedeflenmektedir.

## Durum

- [x] 1. aşama: Fotoğraftan ateş algılama
- [x] **2. aşama:** Duman algılama + video desteği + hareket filtresi
- [ ] 3. aşama: Canlı kamera, alarm sistemi ve arayüz

## Kurulum

```bash
python -m venv .venv
.venv\Scripts\activate        # Windows
# source .venv/bin/activate   # macOS / Linux
pip install -r requirements.txt
```

## Kullanım

```bash
python main.py --foto ornekler/ates.jpg
python main.py --video ornekler/yangin.mp4
python main.py --video ornekler/yangin.mp4 --kaydet      # sonucu ciktilar/ klasörüne yazar
python main.py --video ornekler/yangin.mp4 --hareketsiz  # hareket filtresi kapalı
```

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

### Hareket filtresi (video)
Ateş titrer, duman yükselir; kırmızı bir tabela ya da gri bir duvar ise sabittir.
**MOG2 arka plan çıkarma** ile hareket maskesi üretilir ve son birkaç karenin
maskesi birleştirilir. İçinde yeterli hareket olmayan renk bölgeleri elenir.
İlk 30 kare, modelin arka planı öğrenmesi için atlanır. Görüntünün yarısından
fazlası birden değişirse (kameranın parlaklık ayarı, ışık açılıp kapanması) o kare
hareket sayılmaz.
