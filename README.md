# Yangın (Ateş ve Duman) Algılama Sistemi

Görüntü İşleme dersi projesi. Python ve OpenCV ile klasik görüntü işleme
yöntemleri kullanılarak fotoğraf, video ve canlı kamera görüntüsünde ateş ve
duman algılanması hedeflenmektedir.

## Durum

- [x] **1. aşama:** Fotoğraftan ateş algılama
- [ ] 2. aşama: Duman algılama + video desteği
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
python main.py --foto ornekler/ates.jpg --kaydet
```

## Yöntem: Ateş algılama

1. Gürültüyü azaltmak için **Gaussian bulanıklaştırma** uygulanır.
2. Her piksel üç renk kuralından geçirilir; üçünü birden sağlayanlar ateş adayıdır:
   - **HSV:** ton 0–35 (kırmızı–sarı), doygunluk ≥ 90, parlaklık ≥ 170
   - **RGB:** R > 180 ve R ≥ G > B
   - **YCrCb:** Y > Cb ve Cr − Cb > 40
3. **Morfolojik açma** küçük gürültüleri siler, **kapama** parçalı alevleri birleştirir.
4. **Kontur** bulunur, küçük alanlar elenir, kalan bölgeler kutu ile işaretlenir.
