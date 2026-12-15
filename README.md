# İnsansız Hava Araçlarında (İHA) Yapay Zeka (PSO / GA) ve Analitik Gradyan (L-BFGS-B) Hibrit 3B Rota Planlama

Kocaeli Üniversitesi, Fen Bilimleri Enstitüsü, Bilgisayar Mühendisliği — **BLM 599 Optimizasyon Teorisi** Dönem Projesi  
**Hazırlayan:** Haluk Can Sarıöz (`255112046`) · **Sürüm / Tarih:** 13 Aralık 2026

> 🚀 **Live Demo:** **[[https://adimplan.vercel.app/](https://adimplan.vercel.app/](https://halukcansarioz.github.io/Uav-Hybrid-Path-Planning/CBS/iha_turkiye_harita_rota_planlama.html))**

[![Colab'da Aç](https://colab.research.google.com/assets/colab-badge.svg)](https://colab.research.google.com/github/halukcansarioz/iha-hibrit-rota-planlama/blob/main/Colab/IHA_Hibrit_Rota_Planlama_Colab.ipynb)

---

## Kurulum ve Çalıştırma

- **Python Gereksinimi:** `Python >= 3.10` (Doğrulanan ortam: `Python 3.11`, Linux `x86_64` CPU)

```bash
git clone https://github.com/halukcansarioz/Uav-Hybrid-Path-Planning.git
cd iha-hibrit-rota-planlama
pip install -r Kod/requirements.txt
```

### Hızlı Yöntem Karşılaştırması
```bash
python Kod/iha_hibrit_rota_planlama.py
```

### Tüm Deneyleri, JSON/CSV Çıktılarını ve Grafikleri Üretme
```bash
python Kod/experiments/run_all.py
```

### Birim Testleri Çalıştırma (`14/14 OK — Yerel Doğrulama`)
```bash
python -m unittest discover -s Kod/tests -p "test_*.py" -v
```
> **Son yerel test çalıştırması:** `Ran 14 tests in 32.400s — OK` (`14/14` başarılı; analitik gradyan sonlu fark doğrulaması, 10.000 noktalı + adaptif segment tabanlı zorunlu `guvenlik_kabul_kontrolu`, 8 çözücünün tamamı için güvenlik sınıflandırması, `B-spline` $d_1/d_2$ sonlu fark türev tutarlılığı, tüm JSON/CSV çıktılarının doğrulaması ve CBS 8 senaryo değişmezlik kontrolleri dahil). GitHub Actions CI iş akışı `.github/workflows/tests.yml` içinde tanımlıdır; her `push` ve `pull_request` olayında otomatik çalışır.

---

## Deney Sonuçları (`100 × 100 × 50 m`, 8 Engel, `d_güv = 3,0 m`, `w_obs = 28,0`)

![3B Yörünge Karşılaştırması](Kod/results/figures/fig1_3d_trajectories.png)

| Yöntem | Rota (m) | Min. Açıklık (10k) | 3 m Şartı | Maks. Dönüş (°) | Maks. Eğrilik | Parametrik Jerk² |
|---|---:|---:|:---:|---:|---:|---:|
| Sadece Gradyan (SciPy L-BFGS-B) | 151,07 | −0,6970 m | Başarısız | 6,08 | 0,2028 | 9,67 × 10⁷ |
| Sadece PSO (Parçalı Doğrusal) | 150,91 | 3,0160 m | Başarılı | 41,25 (WP) | 0,2928 (Proxy) | 9,68 × 10⁹ |
| Sadece GA (Parçalı Doğrusal) | 150,14 | 3,0878 m | Başarılı | 22,15 (WP) | 0,1692 (Proxy) | 4,27 × 10⁹ |
| Hibrit (PSO + Armijo GD) | 149,05 | 2,2057 m | Başarısız | 1,17 | 0,0241 | 3,11 × 10⁶ |
| Hibrit (PSO + Nesterov) | 149,17 | 2,4463 m | Başarısız | 1,27 | 0,0260 | 1,69 × 10⁶ |
| Hibrit (PSO + Adam) | 150,36 | 3,0299 m | Başarılı | 1,50 | 0,0320 | 3,75 × 10⁶ |
| **Hibrit (PSO + SciPy L-BFGS-B)** | **150,93** | **3,3188 m** | **Başarılı** | **1,18** | **0,0234** | **5,24 × 10⁵** |
| Hibrit (GA + SciPy L-BFGS-B) | 150,33 | 2,9933 m | Başarısız | 1,24 | 0,0255 | 5,54 × 10⁵ |

* **Ana Hibrit İyileşme (`PSO → PSO + L-BFGS-B`, Geometrik Düzgünlük):** Hibrit aşama rotayı kısaltmaz (`150,91 m → 150,93 m`, `+0,02 m`); temel kazanım **benzer uzunlukta geometrik düzgünlük iyileştirmesidir** — maksimum dönüş açısında **%97,14** (`41,25° → 1,18°`), eğrilikte **%92,01** (`0,2928 → 0,0234`), parametrik 2. türev RMS değerinde **%75,13** (`1089,98 → 271,05`) ve parametrik jerk² göstergesinde **%99,995** (`9,68×10⁹ → 524.231,6`) azalma.
* **Zorunlu Güvenlik Kabul Kapısı (`guvenlik_kabul_kontrolu`):** Optimizasyon sonrasında 10.000 nokta ve kritik segmentlerde adaptif alt-örnekleme uygulanır; yalnızca `min_aciklik >= 3,0 m` koşulunu sağlayan rotalar (`PSO + L-BFGS-B` `3,3188 m`, `PSO + Adam` `3,0299 m`) kabul edilir, altındaki hibritler (`Armijo GD`, `Nesterov`, `GA + L-BFGS-B`) başarısız işaretlenir.
* **Algoritma Notu:** Ana hibrit akış (`yontem="lbfgs"`) standart **SciPy `L-BFGS-B`** çözücüsünü kullanır. Kodda ayrıca eğitim/test karşılaştırması için tanımlı `lbfgs_b_sifirdan()` (kutu projeksiyonlu L-BFGS benzeri özel çözücü) yer alır.

---

## Proje Dosyaları ve Bağlantılar

- **Rapor:** [`Rapor/IHA_Hibrit_Rota_Planlama_Raporu.pdf`](Rapor/IHA_Hibrit_Rota_Planlama_Raporu.pdf) · [`DOCX`](Rapor/IHA_Hibrit_Rota_Planlama_Raporu.docx)
- **Sunum:** [`Sunum/Sunum_Haluk_Can_Sarioz.pptx`](Sunum/Sunum_Haluk_Can_Sarioz.pptx)
- **Google Colab:** [`Colab/IHA_Hibrit_Rota_Planlama_Colab.ipynb`](Colab/IHA_Hibrit_Rota_Planlama_Colab.ipynb)
- **Türkiye CBS Simülatörü:** [`CBS/iha_turkiye_harita_rota_planlama.html`](CBS/iha_turkiye_harita_rota_planlama.html) · [`CBS Doğrulama Sonuçları`](CBS/cbs_corridor_results.json)
- **Kaynaklar:** [`Kaynaklar/00_KAYNAK_DIZINI.txt`](Kaynaklar/00_KAYNAK_DIZINI.txt)

---

## Sınırlılıklar
- B-spline türevleri (`acc_rms_param`, `jerk_kare_ort_param`) fiziksel zaman $t$ yerine normalize eğri parametresi $u \in [0,1]$ üzerinden hesaplanan **parametrik düzgünlük göstergeleridir** (fiziksel $\text{m/s}^2$ veya $\text{m/s}^3$ değildir).
- Mevcut benzetimde sert kinodinamik hız/ivme/itki kısıtları, fiziksel zaman parametrizasyonu $s(t)$ ve batarya/enerji tüketim modeli bulunmamaktadır.
- Gerçek donanım/uçuş testi henüz yapılmamıştır; Jetson Orin Nano + ROS 2 + Pixhawk/PX4 entegrasyonu yalnızca **önerilen sistem mimarisi** olarak sunulmaktadır.
- Türkiye CBS koridor doğrulamaları (5 Türkiye koridoru + `short_25km`, `long_2500km`, `dateline_180`; `d_güv = 6 km`, Open-Meteo Copernicus DEM 8×8 ızgara ve LTAA/LTBB FIR hava sahası katmanları) `100 × 100 × 50 m` benzetiminden ayrı bir CBS doğrulama grubudur; gerçek uçuş testi değildir. Uç noktalar NFZ/TMA tamponu dışına konumlandırıldıktan sonra engel içeren 7 senaryonun tamamı 6 km şartını sağlamaktadır (`Kocaeli–Ankara` `6,10 km`, `İstanbul–Bursa` `7,38 km`, `Ankara–Konya` `6,32 km`, `İzmir–Antalya` `7,74 km`, `Erzurum–Trabzon` `6,36 km`, `short_25km` `15,88 km`, `long_2500km` `7,65 km`; engelsiz `dateline_180` ise `null`).
