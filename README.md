# İnsansız Hava Araçlarında (İHA) Meta-Sezgisel (PSO / GA) ve Analitik Gradyan (L-BFGS-B) Tabanlı Hibrit 3B Rota Planlama

Kocaeli Üniversitesi, Fen Bilimleri Enstitüsü, Bilgisayar Mühendisliği — **BLM 599 Optimizasyon Teorisi** Dönem Projesi

**Hazırlayan:** Haluk Can Sarıöz (`255112046`) · **Sürüm / Tarih:** 15 Aralık 2026

> **Terminoloji Notu:** Bu çalışmada küresel arama aşamasında kullanılan PSO (Parçacık Sürüsü Optimizasyonu) ve GA (Genetik Algoritma), makine öğrenmesiyle eğitilen modeller değil **meta-sezgisel optimizasyon yöntemleridir**; ikinci aşamadaki L-BFGS-B ise analitik gradyan tabanlı yerel yörünge iyileştirmesidir.

> 🚀 **Live Demo:** **[https://halukcansarioz.github.io/Uav-Hybrid-Path-Planning/CBS/iha_turkiye_harita_rota_planlama.html](https://halukcansarioz.github.io/Uav-Hybrid-Path-Planning/CBS/iha_turkiye_harita_rota_planlama.html)**

[![Colab'da Aç](https://colab.research.google.com/assets/colab-badge.svg)](https://colab.research.google.com/github/halukcansarioz/Uav-Hybrid-Path-Planning/blob/main/Colab/IHA_Hibrit_Rota_Planlama_Colab.ipynb)

## Kurulum ve Çalıştırma

* **Python Gereksinimi:** `Python >= 3.10` (Doğrulanan ortam: `Python 3.11`, Linux `x86_64` CPU)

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

### Birim Testleri Çalıştırma (`20/20 OK — Yerel Doğrulama`)

```
python -m unittest discover -s Kod/tests -p "test_*.py" -v


```

> **Son yerel test çalıştırması:** `Ran 20 tests in 28.831s — OK` (`20/20` başarılı). Test paketi iki ayrı doğrulama katmanından oluşur: **(1) Canlı algoritma yürütme testleri** (`PSO`, `GA`, `Sadece L-BFGS-B`, `PSO + L-BFGS-B`, `PSO + Armijo GD`, `PSO + Nesterov`, `PSO + Adam`, `GA + L-BFGS-B` ve `lbfgs_b_sifirdan`; analitik gradyan sonlu fark doğrulaması, `B-spline` $d_1/d_2$ türev tutarlılığı, 10.000 noktalı + adaptif güvenlik kapısı, otomatik kurtarma [`zorunlu_kabul=True` → `RuntimeError`, `zorunlu_kabul=False` başarısız kurtarmada tüm denemelerin birikimli `optimization_time_s` ve `total_pipeline_time_s` toplamı, katı `max_deneme >= 1` doğrulaması], `L-BFGS-B` yakınsama meta verisi [`nit`, `status`, `success`, `zorunlu_yakinsama=True`] ve CBS 8 senaryo değişmezlik kontrolleri) ve **(2) Önceden üretilmiş JSON/CSV çıktı tutarlılık testleri** (`test_all_eight_optimizers_safety_classification_and_csv_consistency` ve `test_results_artifacts_exist_and_consistent`).

## Deney Sonuçları (`100 × 100 × 50 m`, 8 Engel, `d_güv = 3,0 m`, `w_obs = 28,0`)

### Tekil Senaryo Karşılaştırması (`seed = 42`)

| Yöntem | Rota (m) | Min. Açıklık (10k) | 3 m Şartı | Maks. Dönüş (°) | Maks. Eğrilik | Parametrik Jerk² | 
| ----- | ----- | ----- | ----- | ----- | ----- | ----- | 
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

* **Algoritma ve Yakınsama Politikası:** Ana hibrit akış (`yontem="lbfgs"`) sabit iterasyon bütçeli (`maxiter=130, ftol=1e-9, gtol=1e-5`) **SciPy `L-BFGS-B`** çözücüsünü kullanır. Olağandışı çözücü hataları (`status not in (0, 1)` veya `NaN`) her zaman `RuntimeError` fırlatır; `maxiter=130` sınırında durma (`status=1`) ise `lbfgs_meta` (`nit`, `status`, `success`, `message`) alanıyla JSON çıktısına kaydedilir ve katı yakınsama gerektiğinde `zorunlu_yakinsama=True` parametresiyle zorunlu tutulabilir. Kodda ayrıca eğitim/test karşılaştırması için tanımlı `lbfgs_b_sifirdan()` yer alır.

### Çoklu Tohum (Monte Carlo) Deney Sonuçları (`30 Farklı Seed: 0–29`)

Tekil başlangıç değerine bağlı yanlılığı ortadan kaldırmak için `Kod/experiments/multi_seed_eval.py` ile 30 farklı rastgele tohum (`seed = 0..29`) üzerinde tekrarlanan deneylerin ortalama ve standart sapma sonuçları (`Kod/results/multi_seed_summary.json`):

| Yöntem (`n = 30`) | Başarı Oranı (`≥ 3,0 m`) | Rota Uzunluğu (Ort ± SS) | Min. Açıklık (Ort ± SS) | Maks. Dönüş / Eğrilik | Çalışma Süresi (Ort ± SS) | 
| ----- | ----- | ----- | ----- | ----- | ----- | 
| Sadece PSO | %33,33 (`10/30`) | `229,50 ± 86,44 m` | `2,4328 ± 0,9170 m` | — | `2,4828 ± 0,0798 s` | 
| **Hibrit (PSO + L-BFGS-B + Güvenlik Kurtarma)** | **%96,67** (`29/30`)\* | **`153,40 ± 3,24 m`** | **`3,3941 ± 0,3392 m`** | `1,54 ± 0,63°` / `0,0324 ± 0,0155` | `Opt: `8,2824 ± 4,0098 s` · Toplam (güvenlik dahil): `8,3174 ± 4,0243 s`` | 

\\* *Sınırlı Örneklem ve %95 Güven Aralığı (`n = 30`):** İlk denemede L-BFGS-B hibritinin tek başına başarı oranı **`5/30` (`%16,67`, %95 Wilson GA: `%7,34–%33,56`)** iken, `hibrit_guvenli_rota_uret()` otomatik yeniden deneme/kurtarma mekanizması devreye alındığında toplam başarı **`29/30` (`%96,67`, %95 Wilson GA: `%83,33–%99,41`)** seviyesine çıkmıştır; **Sadece PSO** ise **`10/30` (`%33,33`, %95 Wilson GA: `%19,23–%51,22`)** oranında kalmıştır. Hibrit + kurtarma için %95 $t$-güven aralıkları rota uzunluğunda `[152,20; 154,61] m`, minimum açıklıkta `[3,2675; 3,5207] m` (Sadece PSO: `[197,23; 261,78] m` ve `[2,0904; 2,7752] m`) olarak hesaplanmıştır; `n = 30` sınırlı bir örneklem olup simülasyon tabanlıdır.*

## Proje Dosyaları ve Bağlantılar

- **Rapor:** [`Rapor/IHA_Hibrit_Rota_Planlama_Raporu.pdf`](Rapor/IHA_Hibrit_Rota_Planlama_Raporu.pdf) · [`DOCX`](Rapor/IHA_Hibrit_Rota_Planlama_Raporu.docx)
- **Sunum:** [`Sunum/Sunum_Haluk_Can_Sarioz.pptx`](Sunum/Sunum_Haluk_Can_Sarioz.pptx)
- **Google Colab:** [`Colab/IHA_Hibrit_Rota_Planlama_Colab.ipynb`](Colab/IHA_Hibrit_Rota_Planlama_Colab.ipynb)
- **Türkiye CBS Simülatörü:** [`CBS/iha_turkiye_harita_rota_planlama.html`](CBS/iha_turkiye_harita_rota_planlama.html) · [`CBS Doğrulama Sonuçları`](CBS/cbs_corridor_results.json)
- **Kaynaklar:** [`Kaynaklar/00_KAYNAK_DIZINI.txt`](Kaynaklar/00_KAYNAK_DIZINI.txt)

