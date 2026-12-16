# İnsansız Hava Araçlarında (İHA) Meta-Sezgisel (PSO / GA) ve Analitik Gradyan (L-BFGS-B) Tabanlı Hibrit 3B Rota Planlama

Kocaeli Üniversitesi, Fen Bilimleri Enstitüsü, Bilgisayar Mühendisliği — **BLM 599 Optimizasyon Teorisi** Dönem Projesi

**Hazırlayan:** Haluk Can Sarıöz (`255112046`) · **Sürüm / Tarih:** 15 Aralık 2026

> **Terminoloji Notu:** Bu çalışmada küresel arama aşamasında kullanılan PSO (Parçacık Sürüsü Optimizasyonu) ve GA (Genetik Algoritma), makine öğrenmesiyle eğitilen modeller değil **meta-sezgisel optimizasyon yöntemleridir**; ikinci aşamadaki L-BFGS-B ise analitik gradyan tabanlı yerel yörünge iyileştirmesidir.

> 🚀 **Live Demo:** **[https://halukcansarioz.github.io/Uav-Hybrid-Path-Planning/CBS/iha_turkiye_harita_rota_planlama.html](https://halukcansarioz.github.io/Uav-Hybrid-Path-Planning/CBS/iha_turkiye_harita_rota_planlama.html)**

[![Colab'da Aç](https://colab.research.google.com/assets/colab-badge.svg)](https://colab.research.google.com/github/halukcansarioz/Uav-Hybrid-Path-Planning/blob/main/Colab/IHA_Hibrit_Rota_Planlama_Colab.ipynb)

## Kurulum ve Çalıştırma

* **Python Gereksinimi:** `Python >= 3.10` (Doğrulanan ortamlar: `Python 3.11` ve `3.13`, Linux `x86_64` CPU)

```
git clone https://github.com/halukcansarioz/Uav-Hybrid-Path-Planning.git
cd Uav-Hybrid-Path-Planning
pip install -r Kod/requirements.txt


```

### Hızlı Yöntem Karşılaştırması

```
python Kod/iha_hibrit_rota_planlama.py


```

### Tüm Deneyleri, JSON/CSV Çıktılarını ve Grafikleri Üretme

```
python Kod/experiments/run_all.py
python Kod/experiments/multi_seed_eval.py


```

### Birim Testleri Çalıştırma (`22/22 OK`)

```
python -m unittest discover -s Kod/tests -p "test_*.py" -v


```

> **Son yerel test çalıştırması:** `22/22` test başarılı. Test paketi iki ayrı doğrulama katmanından oluşur: **(1) Canlı algoritma yürütme testleri** (`PSO`, `GA`, `Sadece L-BFGS-B`, `PSO + L-BFGS-B`, `PSO + Armijo GD`, `PSO + Nesterov`, `PSO + Adam`, `GA + L-BFGS-B` ve `lbfgs_b_sifirdan`; analitik gradyan sonlu fark doğrulaması, `B-spline` $d_1/d_2$ türev tutarlılığı, 10.000 noktalı + adaptif güvenlik kapısı, otomatik kurtarma [`zorunlu_kabul=True` → `RuntimeError`, `zorunlu_kabul=False` başarısız kurtarmada tüm denemelerin birikimli `optimization_time_s` ve `total_pipeline_time_s` toplamı, katı `max_deneme >= 1` doğrulaması], `L-BFGS-B` yakınsama meta verisi [`nit`, `status`, `success`, `zorunlu_yakinsama=True`] ve CBS 8 senaryo değişmezlik kontrolleri) ve **(2) Önceden üretilmiş JSON/CSV çıktı tutarlılık testleri** (`test_all_eight_optimizers_safety_classification_and_csv_consistency` ve `test_results_artifacts_exist_and_consistent`).

## Deney Sonuçları (`100 × 100 × 50 m`, 8 Engel, `d_güv = 3,0 m`, `w_obs = 28,0`)

### Tekil Senaryo Karşılaştırması (`seed = 42`)

| Yöntem | Rota (m) | Min. Açıklık (10k) | 3 m Şartı | Maks. Dönüş (°) | Maks. Eğrilik (m⁻¹) | Parametrik Jerk² |
| ----- | ----- | ----- | ----- | ----- | ----- | ----- |
| Sadece Gradyan (SciPy L-BFGS-B) | 151,77 | −0,5864 m | Başarısız | — | 0,2098 | 9,85 × 10⁷ |
| Sadece PSO (Parçalı Doğrusal) | 150,91 | 3,0160 m | Başarılı | 41,25 | — | — |
| Sadece GA (Parçalı Doğrusal) | 150,14 | 3,0878 m | Başarılı | 22,15 | — | — |
| Hibrit (PSO + Armijo GD) | 149,05 | 2,2057 m | Başarısız | — | 0,0241 | 3,11 × 10⁶ |
| Hibrit (PSO + Nesterov) | 149,17 | 2,4463 m | Başarısız | — | 0,0260 | 1,69 × 10⁶ |
| Hibrit (PSO + Adam) | 150,36 | 3,0299 m | Başarılı | — | 0,0320 | 3,75 × 10⁶ |
| **Hibrit (PSO + SciPy L-BFGS-B)** | **151,26** | **3,3270 m** | **Başarılı** | — | **0,0209** | **2,87 × 10⁵** |
| Hibrit (GA + SciPy L-BFGS-B) | 151,26 | 3,3268 m | Başarılı | — | 0,0209 | 2,87 × 10⁵ |

> **Metrik notu:** Dönüş açısı yalnızca parçalı doğrusal rotalar (waypoint köşeleri), eğrilik ve jerk yalnızca B-spline rotaları için raporlanır. Parçalı doğrusal bir rotanın köşesinde eğrilik/jerk tanımsızdır; düzgün bir eğride ise ardışık örnekler arası dönüş açısı örnek sayısı arttıkça sıfıra gider. Bu nedenle iki rota tipi arasında bu metriklerden yüzde iyileşme hesaplanmaz.

* **Güvenlik kabul kapısı (`guvenlik_kabul_kontrolu`):** Optimizasyon sonrasında 10.000 nokta ve kritik segmentlerde adaptif alt-örnekleme uygulanır; yalnızca `min_aciklik >= 3,0 m` koşulunu sağlayan rotalar kabul edilir.
* **Çözücü:** Ana hibrit akış `maxiter=2000, ftol=1e-9, gtol=1e-5` ayarlı SciPy `L-BFGS-B` kullanır. Yakınsama bilgisi `lbfgs_meta` alanına kaydedilir. İterasyon sayısı ve son basamaklar BLAS/SciPy sürümüne göre hafif değişebilir.

### Çoklu Tohum Deneyi (`30 seed: 0–29`)

Tüm yöntemler aynı `3,0 m` kabul kapısıyla değerlendirilir. Kurtarma: en fazla 4 deneme, 60–120 parçacık.

| Yöntem (`n = 30`) | Optimizasyon payı | İlk deneme | 4 denemeyle | Rota Uzunluğu (Ort ± SS) | Süre (Ort ± SS) |
| ----- | ----- | ----- | ----- | ----- | ----- |
| Sadece PSO | 3,00 m | 10/30 (%33) | 24/30 (%80) | 166,89 ± 21,85 m | 7,64 ± 5,16 s |
| Sadece PSO (aynı pay) | 3,72 m | 15/30 (%50) | **30/30 (%100)** | 173,66 ± 21,58 m | 5,53 ± 3,97 s |
| **Hibrit (PSO + L-BFGS-B)** | 3,72 m (L-BFGS-B aşaması) | 17/30 (%57) | **30/30 (%100)** | **152,54 ± 3,84 m** | 6,44 ± 4,31 s |

* Hibritin L-BFGS-B aşaması `3,0 + 0,72 = 3,72 m` payla optimize eder. PSO'ya da aynı pay verildiğinde o da kurtarma ile `30/30` başarıya ulaşır; yani **başarı oranındaki %100–%80 farkı yöntemden değil, paydan kaynaklanır.**
* Aynı başarı oranında hibritin üstünlüğü **ortalama ~21 m (%12) daha kısa, çok daha az değişken ve C² sürekli rota** üretmesidir (ortalama maksimum eğrilik `0,0361 m⁻¹`). Süre avantajı yoktur.
* Süreler tek çekirdekte ölçülmüştür ve donanıma bağlıdır; `n = 30` sınırlı bir örneklemdir.

> **Simülasyon Sınırı:** Tüm sonuçlar rüzgar, sensör/GPS gürültüsü, dinamik engeller ve donanım uçuş testleri içermeyen **idealize edilmiş 3B silindirik engel simülasyonuna** aittir; gerçek uçuş başarısı olarak yorumlanmamalıdır.

## Proje Dosyaları ve Bağlantılar

- **Rapor:** [`Rapor/IHA_Hibrit_Rota_Planlama_Raporu.pdf`](Rapor/IHA_Hibrit_Rota_Planlama_Raporu.pdf) · [`DOCX`](Rapor/IHA_Hibrit_Rota_Planlama_Raporu.docx)
- **Sunum:** [`Sunum/Sunum_Haluk_Can_Sarioz.pptx`](Sunum/Sunum_Haluk_Can_Sarioz.pptx)
- **Google Colab:** [`Colab/IHA_Hibrit_Rota_Planlama_Colab.ipynb`](Colab/IHA_Hibrit_Rota_Planlama_Colab.ipynb)
- **Türkiye CBS Simülatörü:** [`CBS/iha_turkiye_harita_rota_planlama.html`](CBS/iha_turkiye_harita_rota_planlama.html) · [`CBS Doğrulama Sonuçları`](CBS/cbs_corridor_results.json)
- **Kaynaklar:** [`Kaynaklar/00_KAYNAK_DIZINI.txt`](Kaynaklar/00_KAYNAK_DIZINI.txt)

