# İnsansız Hava Araçlarında (İHA) Meta-Sezgisel (PSO / GA) ve Analitik Gradyan (L-BFGS-B) Tabanlı Hibrit 3B Rota Planlama

Kocaeli Üniversitesi, Fen Bilimleri Enstitüsü, Bilgisayar Mühendisliği — **BLM 599 Optimizasyon Teorisi** Dönem Projesi  
**Hazırlayan:** Haluk Can Sarıöz (`255112046`) · **Sürüm / Tarih:** 15 Aralık 2026

> **Terminoloji Notu:** Bu çalışmada küresel arama aşamasında kullanılan PSO (Parçacık Sürüsü Optimizasyonu) ve GA (Genetik Algoritma), makine öğrenmesiyle eğitilen modeller değil **meta-sezgisel optimizasyon yöntemleridir**; ikinci aşamadaki L-BFGS-B ise analitik gradyan tabanlı yerel yörünge iyileştirmesidir.

> 🚀 **Live Demo:** **[https://halukcansarioz.github.io/Uav-Hybrid-Path-Planning/CBS/iha\_turkiye\_harita\_rota\_planlama.html](https://www.google.com/search?q=https%3A%2F%2Fhalukcansarioz.github.io%2FUav-Hybrid-Path-Planning%2FCBS%2Fiha_turkiye_harita_rota_planlama.html)**

[Colab'da Aç](https://www.google.com/search?q=https%3A%2F%2Fcolab.research.google.com%2Fgithub%2Fhalukcansarioz%2FUav-Hybrid-Path-Planning%2Fblob%2Fmain%2FColab%2FIHA_Hibrit_Rota_Planlama_Colab.ipynb)

---

## Kurulum ve Çalıştırma

- **Python Gereksinimi:** `Python >= 3.10` (Doğrulanan ortam: `Python 3.11`, Linux `x86_64` CPU)

```bash
git clone https://github.com/halukcansarioz/Uav-Hybrid-Path-Planning.git
cd Uav-Hybrid-Path-Planning
pip install -r Kod/requirements.txt
```

### Hızlı Yöntem Karşılaştırması
```bash
python Kod/iha_hibrit_rota_planlama.py
```

### Tüm Deneyleri, JSON/CSV Çıktılarını ve Grafikleri Üretme
```bash
python Kod/experiments/run_all.py
python Kod/experiments/multi_seed_eval.py
```

### Birim Testleri Çalıştırma (`15/15 OK — Yerel Doğrulama`)
```bash
python -m unittest discover -s Kod/tests -p "test_*.py" -v
```
> **Son yerel test çalıştırması:** `Ran 15 tests in 23.658s — OK` (`15/15` başarılı; analitik gradyan sonlu fark doğrulaması, 10.000 noktalı + adaptif segment tabanlı zorunlu `guvenlik_kabul_kontrolu`, güvenlik başarısızlığında otomatik yeniden rota üretimi (`hibrit_guvenli_rota_uret`), 8 çözücünün tamamı için güvenlik sınıflandırması, `B-spline` $d_1/d_2$ sonlu fark türev tutarlılığı, tüm JSON/CSV çıktılarının doğrulaması ve CBS 8 senaryo değişmezlik kontrolleri dahil).

---

## Deney Sonuçları (`100 × 100 × 50 m`, 8 Engel, `d_güv = 3,0 m`, `w_obs = 28,0`)

### Tekil Senaryo Karşılaştırması (`seed = 42`)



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

### Çoklu Tohum (Monte Carlo) Deney Sonuçları (`30 Farklı Seed: 0–29`)

Tekil başlangıç değerine bağlı yanlılığı ortadan kaldırmak için `Kod/experiments/multi_seed_eval.py` ile 30 farklı rastgele tohum (`seed = 0..29`) üzerinde tekrarlanan deneylerin ortalama ve standart sapma sonuçları (`Kod/results/multi_seed_summary.json`):

| Yöntem (`n = 30`) | Başarı Oranı (`≥ 3,0 m`) | Rota Uzunluğu (Ort ± SS) | Min. Açıklık (Ort ± SS) | Maks. Dönüş / Eğrilik | Çalışma Süresi (Ort ± SS) |
|---|---:|---:|---:|---:|---:|
| Sadece PSO | %33,33 (`10/30`) | `229,50 ± 86,44 m` | `2,4328 ± 0,9170 m` | — | `2,5808 ± 0,0741 s` |
| **Hibrit (PSO + L-BFGS-B + Güvenlik Kurtarma)** | **%96,67** (`29/30`)* | **`153,40 ± 3,24 m`** | **`3,3941 ± 0,3392 m`** | `1,54 ± 0,63°` / `0,0324 ± 0,0155` | `3,9493 ± 0,7841 s` |

\* *İlk denemede güvenlik kapısı başarı oranı `%16,67` iken, `hibrit_guvenli_rota_uret()` mekanizmasının başarısızlık durumunda engel ceza ağırlığını (`w_obs`), parçacık sayısını ve tohumu otomatik olarak artırmasıyla başarı oranı `%96,67` (`29/30`) seviyesine yükselmiştir.*

---

## Proje Dosyaları ve Bağlantılar

- **Rapor:** [Rapor/IHA\_Hibrit\_Rota\_Planlama\_Raporu.pdf](https://www.google.com/search?q=Rapor%2FIHA_Hibrit_Rota_Planlama_Raporu.pdf) · [DOCX](https://www.google.com/search?q=Rapor%2FIHA_Hibrit_Rota_Planlama_Raporu.docx)
- **Sunum:** [Sunum/Sunum\_Haluk\_Can\_Sarioz.pptx](https://www.google.com/search?q=Sunum%2FSunum_Haluk_Can_Sarioz.pptx)
- **Google Colab:** [Colab/IHA\_Hibrit\_Rota\_Planlama\_Colab.ipynb](https://www.google.com/search?q=Colab%2FIHA_Hibrit_Rota_Planlama_Colab.ipynb)
- **Türkiye CBS Simülatörü:** [CBS/iha\_turkiye\_harita\_rota\_planlama.html](https://www.google.com/search?q=CBS%2Fiha_turkiye_harita_rota_planlama.html) · [CBS Doğrulama Sonuçları](https://www.google.com/search?q=CBS%2Fcbs_corridor_results.json)
- **Kaynaklar:** [Kaynaklar/00\_KAYNAK\_DIZINI.txt](https://www.google.com/search?q=Kaynaklar%2F00_KAYNAK_DIZINI.txt)

---

## Sınırlılıklar
- B-spline türevleri (`acc_rms_param`, `jerk_kare_ort_param`) fiziksel zaman $t$ yerine normalize eğri parametresi $u \in [0,1]$ üzerinden hesaplanan **parametrik düzgünlük göstergeleridir** (fiziksel $\text{m/s}^2$ veya $\text{m/s}^3$ değildir).
- Mevcut benzetimde sert kinodinamik hız/ivme/itki kısıtları, fiziksel zaman parametrizasyonu $s(t)$ ve batarya/enerji tüketim modeli bulunmamaktadır.
- Gerçek donanım/uçuş testi henüz yapılmamıştır; Jetson Orin Nano + ROS 2 + Pixhawk/PX4 entegrasyonu yalnızca **önerilen sistem mimarisi** olarak sunulmaktadır.
- Türkiye CBS koridor doğrulamaları (5 Türkiye koridoru + `short_25km`, `long_2500km`, `dateline_180`; `d_güv = 6 km`, Open-Meteo Copernicus DEM 8×8 ızgara ve LTAA/LTBB FIR hava sahası katmanları) `100 × 100 × 50 m` benzetiminden ayrı bir CBS doğrulama grubudur; gerçek uçuş testi değildir. Uç noktalar NFZ/TMA tamponu dışına konumlandırıldıktan sonra engel içeren 7 senaryonun tamamı 6 km şartını sağlamaktadır (`Kocaeli–Ankara` `6,10 km`, `İstanbul–Bursa` `7,38 km`, `Ankara–Konya` `6,32 km`, `İzmir–Antalya` `7,74 km`, `Erzurum–Trabzon` `6,36 km`, `short_25km` `15,88 km`, `long_2500km` `7,65 km`; engelsiz `dateline_180` ise `null`).
