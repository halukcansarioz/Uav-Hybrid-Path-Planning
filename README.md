# İnsansız Hava Araçları için Meta-Sezgisel ve Gradyan Tabanlı Hibrit Optimizasyon ile 3 Boyutlu Rota Planlama

[![Python CI](https://github.com/halukcansarioz/Uav-Hybrid-Path-Planning/actions/workflows/python-ci.yml/badge.svg?branch=main)](https://github.com/halukcansarioz/Uav-Hybrid-Path-Planning/actions/workflows/python-ci.yml)


Kocaeli Üniversitesi, Fen Bilimleri Enstitüsü, Bilgisayar Mühendisliği — **BLM 599 Optimizasyon Teorisi** Dönem Projesi

**Hazırlayan:** Haluk Can Sarıöz (`255112046`) · **Sürüm / Tarih:** 21 Aralık 2026

## Proje Konusu ve Özeti

Bu çalışmada, insansız hava araçlarının (İHA) engellerle dolu üç boyutlu ortamlarda güvenli ve geometrik açıdan düzgün rotalar oluşturabilmesi için meta-sezgisel ve gradyan tabanlı optimizasyon yöntemleri birleştirilmektedir. İlk aşamada PSO ile engelleri dikkate alan bir taslak rota oluşturulur; ikinci aşamada bu taslak kübik B-spline ile temsil edilir ve analitik gradyan hesabına dayalı L-BFGS-B ile iyileştirilir. GA, alternatif bir meta-sezgisel yöntem olarak karşılaştırmalara dâhildir.

Amaç fonksiyonunda rota uzunluğu, normalize eğri parametresi u'ya göre hesaplanan düzgünlük terimleri, engel cezası ve geometrik eğrilik birlikte değerlendirilir. Bu türev terimleri fiziksel zaman-parametreli hız/ivme/jerk veya sert uçuş dinamiği sınırları değildir. Elde edilen rota 10.000 noktalı yoğun/adaptif örneklemeye ek olarak, her B-spline düğüm aralığı veya poligon segmenti için Lipschitz tabanlı sürekli açıklık sertifikasyonundan geçirilir. Sertifika üretilemeyen aralıklar güvenli kabul edilmez. Performans, geometrik ölçütler, işlem süresi ve ayrı bir basitleştirilmiş enerji tüketimi tahmini üzerinden karşılaştırılır.

**Kapsam notu:** PSO global optimum garantisi vermez; L-BFGS-B yerel iyileştirme yapar. Enerji modeli ana optimizasyon amaç fonksiyonunun parçası değildir ve aerodinamik sürükleme, rüzgâr veya gerçek batarya davranışını içermez. Bu nedenle çalışma aerodinamik optimum veya gerçek uçuşta doğrulanmış enerji tasarrufu iddiasında bulunmaz.

Proje kapsamı ve uygulama ayrıntıları bu README ile `Kod/` altındaki kaynaklarda açıklanmıştır.

> **Terminoloji Notu:** Bu çalışmada küresel arama aşamasında kullanılan PSO (Parçacık Sürüsü Optimizasyonu) ve GA (Genetik Algoritma), makine öğrenmesiyle eğitilen modeller değil **meta-sezgisel optimizasyon yöntemleridir**; ikinci aşamadaki L-BFGS-B ise analitik gradyan tabanlı yerel yörünge iyileştirmesidir.

### Resmî Dönem Projesi Konu Metni ve Kapsam Eşleştirmesi

> **İnsansız Hava Araçlarında (İHA) Yapay Zeka ve Gradyan Tabanlı Hibrit Optimizasyon Yöntemi ile 3 Boyutlu Rota Planlama**
>
> İnsansız Hava Araçları (İHA) için yapay zeka ve gradyan yöntemlerini birleştiren hibrit bir rota planlama modeli geliştirilmektedir. Gradyan algoritmaları ile engelli ortamlarda yerel minimumlara takılırken, sadece yapay zeka (PSO) kullanımı uçuş dinamiğine aykırı keskin köşeli rotalar üretmektedir. Önce yapay zeka ile engellerden kaçınan global bir taslak rota oluşturulacak, ardından gradyan optimizasyonu devreye girerek bu yörüngeyi pürüzsüzleştirecektir. Böylece ani manevralardan arındırılmış, enerji verimli ve aerodinamik açıdan optimum bir uçuş rotası elde edilecektir.

| Resmî Metindeki İfade | Depodaki Gerçek Uygulama ve Kapsam |
| :--- | :--- |
| **Yapay zeka (PSO)** | Makine öğrenmesi modeli değil, klasik **meta-sezgisel optimizasyon** yöntemleri (`PSO` ve karşılaştırmalı `GA`) olarak uygulanır. |
| **Gradyan optimizasyonu** | Kübik B-spline kontrol noktaları üzerinde analitik gradyanlı SciPy `L-BFGS-B` (tarayıcıdaki CBS demosunda hafif web L-BFGS / `Barzilai–Borwein (BB)` seçenekleri) olarak uygulanır. |
| **Geometrik olarak düzgün yörünge** | Kübik B-spline geometrik olarak $C^2$ süreklidir; optimizasyondaki V/A/J terimleri normalize $u\in[0,1]$ parametresine göre düzgünlük göstergeleridir. Fiziksel ivme/jerk limitleri veya zamana bağlı uçuş dinamiği doğrulaması değildir. |
| **Enerji verimli** | Ana amaç fonksiyonunun parçası değildir; ayrı ve basitleştirilmiş bir modelle (`Kod/enerji_modeli.py` ve canlı Open-Meteo rüzgâr etkili `Kod/experiments/canli_hava_ve_iterasyon.py`) son-değerlendirme olarak tahmin edilir. |
| **Aerodinamik açıdan optimum** | CFD/sürükleme, batarya davranışı ve gerçek uçuş testi kapsam dışındadır; sonuçlar idealize edilmiş 3B simülasyon ve gerçek DEM arazi modelinde geometrik açıdan düzgün ($C^2$ sürekli, düşük eğrilikli) yörüngeler olarak yorumlanır. |

> 🚀 **Live Demo:** **[https://halukcansarioz.github.io/Uav-Hybrid-Path-Planning/CBS/iha_turkiye_harita_rota_planlama.html](https://halukcansarioz.github.io/Uav-Hybrid-Path-Planning/CBS/iha_turkiye_harita_rota_planlama.html)**
>
> **Demo/araştırma kodu ayrımı:** Tarayıcıdaki CBS demosunun ikinci aşamasında varsayılan çözücü, iki döngülü özyineleme ve Armijo geri izlemesiyle çalışan **sınırlı bellekli L-BFGS**'tir (5 Türkiye koridorunda 6 km şartı sağlanmıştır: [`CBS/cbs_corridor_results_lbfgs.json`](CBS/cbs_corridor_results_lbfgs.json)). Karşılaştırma için hafif Barzilai–Borwein (BB) momentum seçeneği de bulunur ve rapordaki Tablo 5 ise web L-BFGS sonuçlarıyla verilmiştir (BB sonuçları `CBS/cbs_corridor_results.json` içindedir). Ana Python/Colab uygulamasında ise SciPy `L-BFGS-B` (Wolfe çizgi araması, Cauchy noktası) kullanılır; web L-BFGS'i bunun birebir aynısı değildir, sayıları birbirine eşdeğer yorumlanmamalıdır.

[![Colab'da Aç](https://colab.research.google.com/assets/colab-badge.svg)](https://colab.research.google.com/github/halukcansarioz/Uav-Hybrid-Path-Planning/blob/main/Colab/IHA_Hibrit_Rota_Planlama_Colab.ipynb)

## Otomatik Kontrol (GitHub Actions)

Her `main` dalı gönderiminde ve pull request'te Python 3.10, 3.11, 3.12 ve 3.13 üzerinde aşağıdaki kontroller otomatik çalışır:

- Python dosyalarının derlenebilirlik kontrolü (`compileall`).
- Ana algoritma, analitik gradyan ve bağımsız güvenlik kabul denetimlerinin çalıştırılması.
- Depoya eklenmiş JSON ve CSV deney çıktılarının okunabilirlik/yapı kontrolü.
- Kaynakça BibTeX kayıtlarının benzersiz anahtar, dengeli parantez ve zorunlu alan kontrolü.
- Proje başlığı, kapsam metni, Colab sürüm seçimi ve CBS arayüzü terminoloji tutarlılığı.

İş akışının ayrıntıları: [`.github/workflows/python-ci.yml`](.github/workflows/python-ci.yml).

## Kurulum ve Çalıştırma

* **Python Gereksinimi:** `Python >= 3.10` (GitHub Actions üzerinde doğrulanan ortamlar: `Python 3.10`, `3.11`, `3.12` ve `3.13`; Linux `x86_64` CPU)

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

### İterasyonları Adım Adım Gösterme

PSO'nun tek bir parçacık güncellemesini ve SciPy L-BFGS-B çözücüsünün kabul edilen iterasyonlarını ayrı ayrı gösterir (`seed = 42`):

```
python Kod/experiments/iterasyon_goster.py           # özet tablolar
python Kod/experiments/iterasyon_goster.py --hepsi   # her iterasyon tek tek
```

Canlı Open-Meteo hava/rüzgâr verisiyle (ağ gerekir, `--offline` ağsız çalışır) iterasyonlu deney ve rüzgâr etkili enerji tahmini:

```
python Kod/experiments/canli_hava_ve_iterasyon.py

### L-BFGS-B İterasyon Bütçesi Deneyi

Bu deney, aynı seed için tek bir PSO taslağı üretir. Ardından 5, 10, 20, 40, 80 ve 2000 iterasyon üst sınırlarının her birinde optimizasyon aynı başlangıç kontrol noktalarından (`Q0`) bağımsız olarak başlatılır. Deney kümülatif değildir; süre, rota uzunluğu ve güvenlik kabulü üzerindeki etkiyi karşılaştırır.

```bash
python Kod/experiments/iterasyon_butcesi_deneyi.py
```
```

### Doğrulama Kapsamı

Depoda ayrı bir `Kod/tests` birim test klasörü bulunmadığından artık tarihsel test sayısı iddiası kullanılmamaktadır. GitHub Actions; Python kaynaklarının derlenmesini, CBS JavaScript sözdizimini, deney JSON/CSV çıktılarının yapısını, analitik gradyan ve güvenlik denetimlerini, kaynakça kayıtlarını ve rapor/sunum tutarlılığını kontrol eder. Bu kontroller, bulunmayan birim test paketinin yerine geçtiği iddiasında değildir.

## Deney Sonuçları (`100 × 100 × 50 m`, 8 Engel, `d_güv = 3,0 m`, `w_obs = 28,0`)

### Tekil Senaryo Karşılaştırması (`seed = 42`)

| Yöntem | Rota (m) | Min. Açıklık (10k) | 3 m Şartı | Maks. Dönüş (°) | Maks. Eğrilik | Parametrik Jerk² | 
| ----- | ----- | ----- | ----- | ----- | ----- | ----- | 
| Sadece Gradyan (SciPy L-BFGS-B) | 151,68 | −0,5757 m | Başarısız | 6,22 | 0,2075 | 9,86 × 10⁷ | 
| Sadece PSO (Parçalı Doğrusal) | 150,91 | 3,0160 m | Başarılı | 41,25 (WP) | 0,2928 (Proxy) | 9,30 × 10⁹ | 
| Sadece GA (Parçalı Doğrusal) | 150,14 | 3,0878 m | Başarılı | 22,15 (WP) | 0,1692 (Proxy) | 4,27 × 10⁹ | 
| Hibrit (PSO + Armijo GD) | 149,05 | 2,2057 m | Başarısız | 1,17 | 0,0241 | 3,11 × 10⁶ | 
| Hibrit (PSO + Nesterov) | 149,17 | 2,4463 m | Başarısız | 1,27 | 0,0260 | 1,69 × 10⁶ | 
| Hibrit (PSO + Adam) | 150,36 | 3,0299 m | Başarılı | 1,50 | 0,0320 | 3,75 × 10⁶ | 
| **Hibrit (PSO + SciPy L-BFGS-B)** | **151,26** | **3,3276 m** | **Başarılı** | **1,04** | **0,0209** | **2,87 × 10⁵** | 
| Hibrit (GA + SciPy L-BFGS-B) | 151,26 | 3,3282 m | Başarılı | 1,04 | 0,0209 | 2,87 × 10⁵ | 

* **Ana Hibrit İyileşme (`PSO → PSO + L-BFGS-B`, Geometrik Düzgünlük):** Tekil senaryoda (`seed=42`) hibrit aşama rotayı kısaltmaz (`150,91 m → 151,26 m`, `+0,35 m`); temel kazanım **benzer uzunlukta $C^2$ geometrik düzgünlüktür** — parçalı doğrusal PSO rotasında **41,25° keskin kırıklar** (köşelerde eğrilik ve jerk teorik olarak tanımsız) bulunurken, hibrit B-spline rota **$C^2$ sürekli** olup maksimum eğriliği **`0,0209 m⁻¹`** ($R_{\min} \approx 47,8\text{ m}$) düzeyindedir (aynı $C^2$ B-spline temelinde bile `Q₀ → Q*` maksimum eğrilik `0,1009 m⁻¹ → 0,0209 m⁻¹` düzeyine düşer; ayrıntılar için rapora bakınız).

* **Zorunlu Güvenlik Kabul Kapısı (`guvenlik_kabul_kontrolu`):** Optimizasyon sonrasında 10.000 nokta ve kritik segmentlerde adaptif alt-örnekleme uygulanır; yalnızca `min_aciklik >= 3,0 m` koşulunu sağlayan rotalar (`PSO + L-BFGS-B` `3,3276 m`, `GA + L-BFGS-B` `3,3282 m`, `PSO + Adam` `3,0299 m`) kabul edilir, altındaki hibritler (`Armijo GD`, `Nesterov`) başarısız işaretlenir.

* **Algoritma ve Yakınsama Politikası:** Ana hibrit akış (`yontem="lbfgs"`) `maxiter=2000, ftol=1e-9, gtol=1e-5` ayarlı **SciPy `L-BFGS-B`** çözücüsünü kullanır (`seed=42` üzerinde `nit=1168` ile `success=True, status=0` tam yakınsama sağlanır). Sonlu olmayan sayısal hata durumlarında (`not np.isfinite`) her zaman `RuntimeError` fırlatılır; yakınsama durumu ise güvenlik kabulünden ayrı olarak `lbfgs_meta` (`nit`, `status`, `success`, `message`) alanıyla JSON çıktısına kaydedilir ve `zorunlu_yakinsama=True` ile zorunlu tutulabilir. Kodda ayrıca eğitim/test karşılaştırması için tanımlı `lbfgs_b_sifirdan()` yer alır.

### Çoklu Tohum (Monte Carlo) Deney Sonuçları (`30 Farklı Seed: 0–29`)

Tekil başlangıç değerine bağlı yanlılığı ortadan kaldırmak için `Kod/experiments/multi_seed_eval.py` ile 30 farklı rastgele tohum (`seed = 0..29`) üzerinde tekrarlanan deneylerin ortalama ve standart sapma sonuçları (`Kod/results/multi_seed_summary.json`):

| Yöntem (`n = 30`) | Başarı Oranı (`≥ 3,0 m`) | Rota Uzunluğu (Ort ± SS) | Min. Açıklık (Ort ± SS) | Maks. Dönüş / Eğrilik | Çalışma Süresi (Ort ± SS) | 
| ----- | ----- | ----- | ----- | ----- | ----- | 
| Sadece PSO (Tek Deneme, 60 Parçacık, 3,72 m pay) | %50,00 (15/30) | 274,56 ± 111,86 m | 2,6530 ± 1,3230 m | — | 3,4074 ± 0,0419 s |
| Sadece PSO + Kurtarma (4-Deneme/Parçacık, 3,72 m pay) | %100,00 (30/30) | 173,66 ± 21,58 m | 3,8214 ± 0,3302 m | — | Opt: 7,8000 ± 5,6305 s · Toplam: 7,8163 ± 5,6384 s |
| **Hibrit (PSO + L-BFGS-B + Kurtarma, 3,72 m pay)** | **%100,00** (30/30) | **153,55 ± 5,12 m** | **3,3624 ± 0,2956 m** | 1,65 ± 0,65° / 0,0367 ± 0,0163 | Opt: **9,6662 ± 6,0219 s** · Toplam: **9,7260 ± 6,0389 s** |

\* *Eşit güvenlik hedefi ve karşılaştırma notu (n = 30):* Her iki yöntemin küresel PSO aramasında aynı 3,72 m hedef açıklığı kullanılmış, bağımsız son kabul kapısında iki yöntem de 3,0 m eşiğine tabi tutulmuştur. Tek denemede başarı Hibrit 17/30 (%56,67) vs. PSO 15/30 (%50,00); 4 denemelik kurtarma ile PSO 30/30 ve Hibrit 30/30 başarı sağlamıştır. Hibrit L-BFGS-B yakınsaması 28/30 (%93,33). Eşleştirilmiş ortalama rota farkı **-20,11 m** (hibrit − PSO + kurtarma; yaklaşık %11,6 daha kısa), PSO'ya göre rota uzunluğu standart sapması **4,2×** daha düşüktür. Sonuçlar sınırlı sayıdaki idealize edilmiş simülasyon seed'ine aittir.

> **Simülasyon Sınırı:** Bu çalışmadaki tüm metrikler ve `%100,00 (30/30)` başarı oranı, rüzgâr bozuntusu, sensör/GPS gürültüsü, dinamik engeller ve fiziksel donanım uçuş testlerini içermeyen **idealize edilmiş 3B silindirik engel bilgisayar simülasyonuna** aittir; gerçek uçuş başarısı olarak yorumlanmamalıdır.

### Basitleştirilmiş Model ile Tahmini Enerji Tüketimi Karşılaştırması

Enerji deneyi, aynı 30 seed ve iki yöntem için eşit 3,72 m PSO güvenlik hedefi ile dört denemelik kurtarma kuralını kullanır. Her seed'de iki yöntemin nihai rotası güvenlik kabulünden geçmeden enerji hesabına alınmaz. Model; seyir süresi, tırmanış ve viraj sonrası yeniden hızlanmayı kapsayan basitleştirilmiş bir tahmindir. Enerji terimi ana rota optimizasyon amaç fonksiyonuna doğrudan eklenmemiştir.

| Yöntem | Enerji (kJ, Ort ± SS) |
|---|---:|
| Sadece PSO + Kurtarma | 5,28 ± 1,01 |
| **Hibrit + Kurtarma** | **4,04 ± 0,11** (−%23,5) |

Hibrit yöntem 30 eşleştirilmiş seed'in 30/30 tanesinde daha düşük model enerjisi üretmiştir. Aynı PSO taslağının doğrudan yumuşatıldığı tekil senaryoda (seed = 42) uzunluklar neredeyse eşit olduğundan fark küçüktür (4,22 kJ → 4,12 kJ, −%2,3). Duyarlılık senaryolarında tahmini fark %15,5–%29,3 aralığındadır. Bu aralık gerçek uçuş tasarrufu değildir. Model aerodinamik sürükleme, rüzgâr bozuntusu, motor-pervane performans haritası ve gerçek batarya davranışını içermez; enerji sonuçları ölçüm değil model tahminidir.

### Rüzgâr Farkındalıklı Optimizasyon (`n = 30`)

Amaç fonksiyonunun uzunluk terimi isteğe bağlı olarak rüzgârlı uçuş süresiyle değiştirilebilir (`ruzgar`, `ruzgar_kesme` parametreleri; varsayılan rüzgârsız, önceki tüm sonuçlar bu kipte). Aynı PSO taslağından rüzgârsız hibrit (A) ve rüzgâr farkındalıklı hibrit (B) üretilip aynı rüzgârda değerlendirilir (hava hızı 10 m/s, yatay rüzgâr):

| Rüzgâr koşulu | A süre (s) | B süre (s) | Fark |
|---|---:|---:|---:|
| Sabit 5 m/s, arkadan | 11,20 | 11,20 | -0,000 s (%-0,00) |
| Sabit 5 m/s, karşıdan | 28,17 | 28,17 | -0,000 s (%-0,00) |
| Sabit 5 m/s, yandan | 18,26 | 18,26 | 0,004 s (%0,02) |
| Kesmeli 4 m/s (α = 0,3), arkadan | 10,90 | 10,90 | -0,001 s (%-0,01) |
| Kesmeli 4 m/s (α = 0,3), karşıdan | 32,11 | 32,03 | -0,072 s (%-0,22) |
| Kesmeli 4 m/s (α = 0,3), yandan | 19,21 | 19,20 | -0,011 s (%-0,06) |

Tüm koşullarda B rotaları güvenlik kapısını geçmiştir (30/30). Kazanç çok küçüktür: başlangıç ve hedef sabit olduğundan düzgün rüzgârda en hızlı rota zaten neredeyse düz çizgidir. Sonuç, rüzgârın amaç fonksiyonuna katılabildiğini gösteren bir genişletme olarak okunmalıdır; gerçek rüzgâr verisi, türbülans ve zamanla değişim yoktur.

Sayısal hesapta $q_i=W_i^\top\Delta p_i$ işaretine göre eşdeğer iki kararlı uçuş-süresi formu seçilir: kuyruk rüzgârında $\lVert\Delta p_i\rVert^2/(S_i+q_i)$, karşı rüzgârında $(S_i-q_i)/K_i$. $K_i=(V_a-\lVert W_i\rVert)(V_a+\lVert W_i\rVert)>0$ koşulu her segmentte rüzgâr hızının hava hızından küçük olmasını gerektirir. Bu, sabit/irtifaya bağlı rüzgâr için kinematik bir prototiptir; gerçek meteoroloji, türbülans veya 6-DoF aerodinamik model değildir.

Yeniden üretmek için: `python Kod/experiments/ruzgar_deneyi.py` (yaklaşık 5 dakika; çıktılar `Kod/results/ruzgar_*`).

### L-BFGS-B İterasyon Bütçesi ve Çalışma Süresi (`n = 30`)

Soru: Hibritin PSO'ya göre ek süresi, L-BFGS-B iterasyon üst sınırı düşürülerek azaltılabilir mi? Aynı PSO taslağı (deneme 0, `w_obs = 28`, kurtarma yok) farklı `maxiter` değerleriyle rafine edildi.

| maxiter | L-BFGS-B süresi (s) | Ort. uzunluk (m) | Ort. min. açıklık (m) | İlk denemede güvenli |
|---:|---:|---:|---:|---:|
| 5 | 0,01 | 230,18 | 1,778 | 12/30 |
| 10 | 0,01 | 216,90 | 0,854 | 7/30 |
| 20 | 0,02 | 199,81 | −0,018 | 6/30 |
| 40 | 0,04 | 181,27 | 0,138 | 1/30 |
| 80 | 0,08 | 167,50 | 1,085 | 4/30 |
| 2000 (varsayılan) | 0,86 | 152,87 | 2,091 | 17/30 |

Bulgu (olumsuz sonuç): PSO taslağı ortalama 2,40 s, L-BFGS-B yalnızca 0,86 s sürüyor. İterasyon sayısını kesmek süreyi kazandırmıyor, rota kalitesini ve güvenliği bozuyor (kısa bütçede rota hâlâ taslağa yakın ve engel cezası tam çalışmamış). Hibritin ek süresinin asıl kaynağı, ilk denemede güvenlik kapısını geçemeyen seed'ler için çalışan PSO yeniden deneme (kurtarma) döngüsüdür; varsayılan ayarlar korunmuştur. Tekrar üretmek için: `python Kod/experiments/iterasyon_butcesi_deneyi.py`.

### USGS DEM Üzerinde Arazi Simülasyonu (`n = 30`)

Aynı yaklaşım, USGS'in Jacksboro fayı (Tennessee) sayısal yükselti modeli üzerinde denenmiştir (~30 × 32 km, ~90 m çözünürlük; Matplotlib örnek verisi, internet gerekmez). Uçuş tavanı 900 m, araziye en az mesafe 50 m.

| Yöntem | Güvenli rota | Rota uzunluğu (km, güvenli rotalar) |
| ----- | ----- | ----- |
| Sadece Gradyan | Hayır (araziye 21 m giriyor) | — |
| Sadece PSO | 22/30 | 32,74 ± 6,79 |
| **Hibrit (PSO + L-BFGS-B)** | **30/30** | **25,17 ± 1,25** |

![USGS DEM üzerinde üretilen simülasyon rotaları](Kod/results/figures/fig5_gercek_arazi.png)

USGS DEM gerçek topoğrafik yükseklik verisi sağlar; rota üretimi, güvenlik kontrolü ve başarı oranları bilgisayar simülasyonudur. Bu deney gerçek bir İHA uçuş testi veya uçuş emniyeti sertifikasyonu değildir.

Yeniden üretmek için: `python Kod/experiments/gercek_arazi_deneyi.py` (yaklaşık 3 dakika).

### Zaman Parametreleme: Translasyonel Kinematik Katmanı

Geometrik B-spline rota üretildikten ve mevcut bağımsız güvenlik kapısından geçtikten sonra, örneklenmiş rota `Kod/zaman_parametreleme.py` ile zamana bağlanabilir. Katman; toplam hız, dikey hız, toplam ivme, jerk ve eğrilikten türetilen yanal ivme limitlerini uygular. Başlangıç ve bitiş hızı sıfırdır; keskin dönüşlerde hız üst sınırı düşer. Rota geometrisini değiştirmez.

Çalıştırma:

```bash
python Kod/experiments/zaman_parametreleme_ornegi.py
```

Kendi rotana uygulamak için:

```python
from zaman_parametreleme import KinematikSinirlar, zaman_parametrele

limits = KinematikSinirlar(
    maks_hiz_mps=10.0,
    maks_dikey_hiz_mps=3.0,
    maks_ivme_mps2=4.0,
    maks_jerk_mps3=8.0,
    maks_yanal_ivme_mps2=3.0,
)
timed_route = zaman_parametrele(route["P"], limits)
print(timed_route.sure_s, timed_route.metrikler)
```

**Kapsam sınırı:** Varsayılan sayılar yalnızca örnek limitlerdir; gerçek İHA'nın üretici verisi veya ölçülmüş performansıyla değiştirilmelidir. Bu katman örneklenmiş translasyonel kinematik kontrolüdür; 6-DoF dinamik, yönelim/itki, motor-pervane, aerodinamik sürükleme, batarya, rüzgâr veya uçuş kontrolcüsü modeli değildir. Gerçek uçuşa uygunluk veya emniyet sertifikasyonu sağlamaz.

### Sürekli Çarpışma / Açıklık Sertifikasyonu

`Kod/surekli_guvenlik.py`, yalnızca örnek noktaları değil, örnek noktaların arasındaki tüm eğri/segment parçalarını da muhafazakâr biçimde denetler. Dikey silindir engeller için işaretli mesafe fonksiyonu 1-Lipschitz'tir. Bir `[a,b]` parametre aralığının orta noktası `m` ve o aralıkta geçerli hız üst sınırı `V_max` ise:

```text
d(P(u)) >= d(P(m)) - V_max * (b-a)/2
```

Bu alt sınır istenen güvenlik payını karşılıyorsa aralığın tamamı sertifikalandırılır. Karşılamıyorsa aralık ikiye bölünür. B-spline hız üst sınırı, ilgili düğüm aralığında etkin türev kontrol noktalarının normlarının maksimumundan; poligonlarda ise doğru parçasının uzunluğundan elde edilir.

Bilinen toplam konum ve engel haritası geometri belirsizliği için kullanıcı muhafazakâr bir üst sınır verebilir. Bu değer nominal açıklıktan düşülür: `d_robust(P(u)) ≥ d_nominal(P(m)) − η − V_max (b−a)/2`. Kodda `uncertainty_margin_m=η` olarak iletilir. `η`, konum ve harita geometri belirsizliklerinin toplam deterministik üst sınırı olmalıdır; GPS standart sapması kendiliğinden bu sınır yerine geçmez. Varsayılan `0.0 m` mevcut davranışı korur.

**Fail-closed davranışı:** Bir örnek nokta güvenlik payını ihlal ederse veya maksimum alt bölme derinliği/işlem bütçesi içinde matematiksel alt sınır üretilemezse sonuç güvenli değildir. Böylece “örneklenen noktalar temiz” olması tek başına rotayı kabul ettirmez.

```python
from surekli_guvenlik import check_bspline_continuous_safety

check = check_bspline_continuous_safety(
    control_points,
    obstacles,
    safety_margin_m=3.0,
    uncertainty_margin_m=0.75,  # örnek: ölçümle belirlenmiş toplam üst sınır
)
if not check["certified"]:
    raise RuntimeError("Rota sürekli açıklık kontrolünü geçemedi.")
```

Bu sertifika, mevcut kodun dikey silindir engel geometrisi ve verilen B-spline/poligon eğrisi için geçerlidir. Konum/harita belirsizliği yalnızca kullanıcı tarafından sağlanan deterministik üst sınırla hesaba katılır; GPS/sensör verisinden otomatik kestirilmez. Gerçek bina/terrain mesh'leri, hareketli engeller, hava sahası veya uçuş dinamiği için sertifika değildir.

### Eşleştirilmiş 30-tohum istatistiksel değerlendirmesi
Aynı 30 seed üzerinden PSO + güvenlik kurtarması ile Hibrit (PSO + L-BFGS-B + kurtarma) yöntemleri eşleştirilmiştir. Her iki yöntemin küresel PSO arama aşamasında aynı 3,72 m optimizasyon güvenlik hedefi kullanılmış; nihai kabul kapısında iki yöntem de en az 3,0 m açıklık şartına tabi tutulmuştur. Hibrit rota uzunluğu farkı (hibrit − PSO + kurtarma) **-20,11 m**; %95 eşleştirilmiş t güven aralığı **[-28,46; -11,75] m**, 30.000 tekrarlı eşleştirilmiş bootstrap %95 aralığı **[-28,54; -12,89] m** olarak hesaplanmıştır. Toplam işlem süresi farkı **1,91 s**; eşleştirilmiş t güven aralığı **[0,54; 3,28] s**, 30.000 tekrarlı bootstrap %95 aralığı **[0,55; 3,11] s** olarak hesaplanmıştır. Her iki %95 güven aralığı da sıfırın üzerindedir; bu 30 eşleştirilmiş denemede hibrit işlem hattı daha uzun sürmüştür. Hibrit minimum açıklık farkı **-0,46 m** olup bootstrap %95 aralığı **[-0,60; -0,34] m**'dir. PSO + kurtarma güvenlik başarısı 30/30, hibrit başarı 30/30; L-BFGS-B yakınsaması 28/30 olmuştur. Sonuçlar yalnızca mevcut 30 simülasyon seed'i için keşifsel karşılaştırmadır.

## Türkiye koridorları ve coğrafi kapsam

CBS demosundaki Kocaeli–Ankara, İstanbul–Bursa, Ankara–Konya, İzmir–Antalya ve Erzurum–Trabzon gibi koridorlar sanal/temsili senaryolardır. Kullanılan 6 km tamponlar ve engel geometrileri gerçek zamanlı NOTAM, resmî yasaklı hava sahası veya onaylı uçuş koridoru verisi olarak doğrulanmış değildir. Harita, rota planlama algoritmasının coğrafi senaryo görselleştirmesidir; uçuş izni ya da operasyonel uygunluk kanıtı değildir.

## Proje Dosyaları ve Bağlantılar

- **Rapor:** [`Rapor/IHA_Hibrit_Rota_Planlama_Raporu.pdf`](Rapor/IHA_Hibrit_Rota_Planlama_Raporu.pdf) · [`DOCX`](Rapor/IHA_Hibrit_Rota_Planlama_Raporu.docx)
- **Eşleştirilmiş istatistikler:** [`Kod/results/paired_stats_summary.json`](Kod/results/paired_stats_summary.json)
- **Sürekli açıklık doğrulaması:** [`Kod/surekli_guvenlik.py`](Kod/surekli_guvenlik.py)
- **Sunum:** [`Sunum/Sunum_Haluk_Can_Sarioz.pptx`](Sunum/Sunum_Haluk_Can_Sarioz.pptx) (27 slayt; tüm slaytlarda konuşmacı notları mevcuttur)
- **GitHub About açıklaması ve Topics:** [`GITHUB_ABOUT_DESCRIPTION.md`](GITHUB_ABOUT_DESCRIPTION.md)
- **Google Colab:** [`Colab/IHA_Hibrit_Rota_Planlama_Colab.ipynb`](Colab/IHA_Hibrit_Rota_Planlama_Colab.ipynb)
- **Türkiye CBS Simülatörü:** [`CBS/iha_turkiye_harita_rota_planlama.html`](CBS/iha_turkiye_harita_rota_planlama.html) · [`CBS Doğrulama Sonuçları`](CBS/cbs_corridor_results.json)
- **Kaynaklar:** [BibTeX](Kaynaklar/references.bib) (41 kaynak; hepsi 2020 ve sonrası; [39]–[41] kitap)

> Nihai kaynakça 41 kayıttan oluşur (33 dergi makalesi, 3 bildiri, 3 kitap, 2 yüksek lisans tezi); numaralar [1]–[41] olarak kesintisiz sıralanmıştır. Dağılım 33 dergi makalesi, 3 konferans bildirisi, 3 kitap ve 2 tezdir (doğrudan internet adresi oranı %0). Kaynaklar makine öğrenmesi odaklı değildir; gradyan tabanlı/yarı-Newton optimizasyon, meta-sezgisel arama ve İHA rota planlama literatürüne dayanır. [1]–[38] numaralı kayıtların PDF dosyaları Kaynaklar/ klasöründedir (38 yerel PDF). [39]–[41] kitap kayıtları references.bib içinde yayıncı/kitap bağlantılarıyla listelenir; bu üç kayıt için depoda yerel PDF bulunmaz. DOI ve kurumsal kayıt bağlantıları bibliyografik doğrulama amacı taşır. [27] Xu kaydı UNSW resmi öğrenci/tez sayfasında 2026 Master tezi olarak listelenmiştir; PDF'nin ilk sayfası da incelenmiş ve 25 Ekim 2026 teslim tarihi ile Master of Engineering (Telecommunications) derecesi doğrulanmıştır.

## Güncelleme Notu: Yorumlu Colab Defterleri

- **Colab defterleri (`Colab/IHA_Hibrit_Rota_Planlama_Colab.ipynb` ve `Colab/IHA_Hibrit_Rota_Planlama_Sunum_Demonstrasyonu.ipynb`):** Tüm kod hücreleri satır satır Türkçe yorumlanmıştır (PSO keşif/sömürü döngüsü, B-spline türev matrisleri, analitik gradyan, `L-BFGS-B` ölçütleri `nit`/`status`/`success`, kurtarma döngüsü, bağımsız güvenlik kapısı). Sunumda gösterilecek yerler `▶ SUNUMDA GÖSTER` ile işaretlenmiş, her iki defterin başına "Sunum rehberi" hücresi eklenmiştir.
- **Sunum:** 27 slayttır ve tüm slaytların konuşma notları mevcuttur.
- **Kaynakça:** 41 benzersiz kayıt, [1]–[41] kesintisiz; [1]–[38] için 38 yerel PDF, [39]–[41] kitapları için çevrim içi bibliyografik bağlantılar bulunur.

---

## Author & Contact

- **Haluk Can Sarıöz** — System & Test Engineer @ TÜBİTAK BİLGEM
- **Portfolio:** [halukcansarioz.github.io](https://halukcansarioz.github.io/)
- **LinkedIn:** [halukcan-sarıöz](https://www.linkedin.com/in/halukcan-sar%C4%B1%C3%B6z/)
- **GitHub:** [@halukcansarioz](https://github.com/halukcansarioz)
- **X:** [@OzHalukcan](https://x.com/OzHalukcan)
- **Email:** [halukcansarioz19@gmail.com](mailto:halukcansarioz19@gmail.com)
