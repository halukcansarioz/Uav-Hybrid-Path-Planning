# Rapor ve sunum için kaynak kullanım rehberi

**Depo:** `Uav-Hybrid-Path-Planning`  
**Sürüm tarihi:** 17 Aralık 2026  
**Kanonik kaynak dizini:** [`00_KAYNAK_DIZINI.txt`](00_KAYNAK_DIZINI.txt)  
**BibTeX:** [`references.bib`](references.bib)  
**Kaynak denetimi:** [`01_KAYNAK_DOGRULAMA_RAPORU.md`](01_KAYNAK_DOGRULAMA_RAPORU.md)

## 1. Kapsam

Bu dosya, rapor ve sunumda hangi kaynakların hangi teknik iddiaları desteklediğini ve [1]–[38] kaynak numaralarının BibTeX anahtarlarını gösterir. Tek geçerli numaralandırma `00_KAYNAK_DIZINI.txt` içindeki güncel 38 kaynaklı listedir.

[26] Uçar ve İşleyen (2019) DergiPark'ta ücretsiz erişilebilen bir makaledir. [27] Xu için UNSW resmi öğrenci/tez sayfası ve PDF kapağı 2026 bilgisini doğrular; yerel dosya `28_Xu_2026_UAV_Trajectory_Thesis.pdf` adını taşır. Kapakta 25 Ekim 2026 teslim tarihi ve Master of Engineering (Telecommunications) derecesi görülür. [29] Fast-Planner bir yazılım deposudur; hakemli makale olarak sınıflandırılmamalıdır.

## 2. Tematik kaynak eşleştirmesi

| Konu | Kaynaklar | Kullanım |
|---|---|---|
| Optimizasyon matematiği ve kısıtlar | [1], [2], [5] | Amaç fonksiyonu ve kısıtlı optimizasyon |
| L-BFGS / sınır kısıtlı yöntem | [1], [6], [30] | L-BFGS ailesi ve L-BFGS-B |
| Armijo ve Nesterov | [31], [32] | Karşılaştırma çözücülerinde adım arama ve hızlandırılmış gradyan |
| İHA modeli ve rota planlama | [3], [4], [15], [25] | Küçük İHA sistemleri ve planlama temelleri |
| PSO ve değişkenleri | [12], [13], [16], [20], [33], [37] | Özgün/değiştirilmiş PSO ve güvenlik odaklı UAV-PSO |
| Genetik algoritma | [14], [35] | GA uygulaması ve algoritma temeli |
| Gradyan tabanlı hareket planlama / CHOMP | [7], [22], [23] | CHOMP ve sürekli-zamanlı yörünge optimizasyonu |
| Quadrotor yörünge üretimi ve B-spline | [8], [9], [10], [18], [21], [29] | Hızlı yörünge üretimi, B-spline planlama ve yazılım örneği |
| Çok amaçlı kentsel 3B planlama | [19], [28] | Karmaşık/kentsel 3B rota planlama |
| Türkiye İHA literatürü | [11], [12], [13], [14], [15], [16], [26] | Yerel araştırma bağlamı; [26] açık erişimli Türkçe makale |
| İHA haberleşmesi ve kaynak çizelgeleme | [27] | UNSW 2026 Master of Engineering tezi; kapak teslim tarihini 25 Ekim 2026 olarak doğrular |
| Yazılım ve bilimsel hesaplama | [29], [36] | Fast-Planner ve SciPy altyapısı |
| Enerji modeli | [3], [38] | Rotary-wing enerji literatürü; projenin çıktısı yine model tahminidir |
| Adam karşılaştırması | [34] | Adam optimize edicisinin özgün çalışması |

## 3. Kaynak numarası → BibTeX anahtarı

| Kaynak | BibTeX anahtarı |
|---:|---|
| [1] | `bottou2018optimization` |
| [2] | `boyd2004convex` |
| [3] | `mohsan2022uav` |
| [4] | `lavalle2006planning` |
| [5] | `kochenderfer2019algorithms` |
| [6] | `nocedal1980updating` |
| [7] | `zucker2013chomp` |
| [8] | `zhou2019fast` |
| [9] | `zhou2021egoplanner` |
| [10] | `ding2019bspline` |
| [11] | `aksungur2024bibliometric` |
| [12] | `aydin2021hesapsal` |
| [13] | `cavus2017bee` |
| [14] | `pakkan2010genetic` |
| [15] | `ercan2013dynamic` |
| [16] | `acar2023tsp` |
| [17] | `beskirli2021gradient` |
| [18] | `sun2024bspline` |
| [19] | `du2026fixedwing` |
| [20] | `freitas2020pso` |
| [21] | `richter2016polynomial` |
| [22] | `ratliff2009chomp` |
| [23] | `oleynikova2016continuous` |
| [24] | `zhou2021egoswarm` |
| [25] | `koyuncu2006uav` |
| [26] | `ucar2019routing` |
| [27] | `xu2026trajectory` |
| [28] | `hohmann2022multiobjective` |
| [29] | `zhou_fastplanner` |
| [30] | `byrd1995lbfgsb` |
| [31] | `armijo1966` |
| [32] | `nesterov1983` |
| [33] | `shami2022pso` |
| [34] | `kingma2015adam` |
| [35] | `katoch2021ga` |
| [36] | `virtanen2020scipy` |
| [37] | `phung2021spso` |
| [38] | `zeng2019energy` |

## 4. Yöntem ve sonuçların doğru yorumlanması

- **Ana araştırma uygulaması:** Python/Colab tarafında PSO taslağı kübik B-spline ile temsil edilir ve SciPy `L-BFGS-B` ile analitik gradyan kullanılarak iyileştirilir.
- **Tarayıcı CBS demosu:** İkinci aşama Barzilai–Borwein (BB) adım boyu/momentum yaklaşımıdır; tam SciPy L-BFGS-B değildir. Web demo sonuçları Python/Colab sonuçlarıyla aynı çözücünün çıktısı gibi sunulmamalıdır.
- **Güvenlik:** Optimizasyon sonrasında ayrı kabul kapısı minimum 3 m açıklığı yoğun/adaptif örneklemeyle kontrol eder. Bu, resmî havacılık emniyet sertifikasyonu veya gerçek uçuş onayı değildir.
- **Enerji:** Basitleştirilmiş tahmin ana rota optimizasyonu içinde doğrudan minimize edilmez; rüzgâr, aerodinamik sürükleme ve gerçek batarya davranışı içermez. Gerçek enerji ölçümü veya garantili tasarruf gibi ifade edilmemelidir.
- **PSO/GA:** Bu projede meta-sezgisel optimizasyon yöntemleridir. PSO global optimum garantisi vermez; L-BFGS-B ise başlangıç taslağından yerel iyileştirme yapar.
- **Coğrafi deney:** Tennessee USGS DEM arazi verisi ve Türkiye koridorlarının sanal engel/tampon geometrileriyle yapılan çalışma bilgisayar simülasyonudur. Koridorlar güncel NOTAM veya resmî yasaklı hava sahası verisi olarak doğrulanmış değildir.

## 5. 30 tohumlu eşleştirilmiş istatistik
`Kod/results/multi_seed_trials.csv` içindeki aynı 30 seed için PSO + kurtarma ve Hibrit + kurtarma sonuçları eşleştirilmiştir. Hibrit − PSO + kurtarma rota uzunluğu farkı **-20,11 m**; eşleştirilmiş t %95 aralığı **[-28,46; -11,75] m**, 30.000 tekrarlı bootstrap %95 aralığı **[-28,54; -12,89] m**'dir. Toplam işlem süresi farkı **1,93 s**; eşleştirilmiş t aralığı **[0,57; 3,29] s**, bootstrap aralığı **[0,58; 3,12] s**'dir. Minimum açıklık farkı **-0,46 m** (bootstrap %95 aralığı **[-0,60; -0,34] m**). Wilcoxon işaretli sıra testi: rota uzunluğu W=19.0, p=1.13e-05, eşleştirilmiş Cohen d=-0.8987; toplam süre W=87.0, p=0.00202, d=0.5286; minimum açıklık W=6.0, p=3.18e-06, d=-1.2620. Her iki yöntem de 30/30 ve 30/30 simülasyonda 3,0 m güvenlik kabulünü sağlamış, L-BFGS-B yakınsaması 28/30 olmuştur. Sonuçlar keşifsel olup yalnızca mevcut idealize simülasyon örneklemi için geçerlidir.

## 6. Gelecek çalışma ve doğrulama

1. Zaman parametreleştirme, hız/ivme/jerk ve minimum dönüş yarıçapı kısıtlarını içeren kinodinamik model.
2. Rüzgâr, GPS/sensör belirsizliği ve dinamik engeller altında daha geniş Monte Carlo deneyleri.
3. Güncel/resmî hava sahası ve NOTAM verilerini doğrulayarak geofence kısıtlarını ekleme.
4. Software-in-the-loop / hardware-in-the-loop; ardından yalnızca gerekli izinlerle saha uçuşu.
5. Daha fazla seed/harita ve eşleştirilmiş parametrik-parametrik olmayan istatistiksel testler.

## 7. Son teslim kontrolü

- [x] [26] Uçar & İşleyen (2019) açık erişimli makale olarak kaynakçaya alındı (tez kaydı tam metne erişilemediği için çıkarıldı).
- [x] [27] Xu PDF kapağı metin ve görsel olarak incelendi; başlık, yazar, Master of Engineering (Telecommunications), danışman ve 25 Ekim 2026 teslim tarihi doğrulandı. Dosya `28_Xu_2026_UAV_Trajectory_Thesis.pdf` olarak düzeltildi.
- [x] Raporun metin içi numaralı atıfları [1]–[38] aralığındaki 39 kaynağın tamamını kapsıyor; kaynak dizini ve BibTeX anahtar sırası kanonik kontrolle eşleşiyor.
- [ ] Her atıfın desteklediği teknik iddia, özgün birincil kaynak içeriğiyle akademik olarak satır satır karşılaştırıldı.
- [x] DOCX rapor PDF'ye aktarıldı; finalizasyon iş akışında üretilen tüm sayfalar render edilip görsel QA temas sayfasına eklendi. Boş veya belirgin biçimde kesilmiş sayfa görülmedi.
- [x] Tablo 1–5 ve Şekil 1–4 için açık başlıklar/numaralar ve metin içi atıflar kontrol edildi.
- [ ] Tablo/şekil içeriklerindeki teknik iddiaların birincil kaynaklar ve deney verileriyle satır satır akademik doğrulaması tamamlandı.
- [x] PPTX'in 30 slaydının tamamı PDF'ye dönüştürülüp render edildi ve görsel QA temas sayfasına eklendi.
- [x] CBS arazi ve Türkiye koridor senaryolarının simülasyon olduğu README, rapor ve sunumda görünür biçimde belirtildi; 23., 25. ve 26. slaytların başlık ve kapsam notları kontrol edildi.
- [x] GitHub About Description ve 15 Topics değeri GitHub depo metadata alanlarından okunarak doğrulandı; `GITHUB_ABOUT_DESCRIPTION.md` güncel kayıtla eşleştirildi.


## 8. Birincil kaynak denetimi: yorum sınırları

Seçilmiş birincil kaynaklarla içerik kontrolü ve düzeltilen yorumlar için [kaynak doğrulama raporunun 8. bölümüne](01_KAYNAK_DOGRULAMA_RAPORU.md#8-teknik-iddialar-için-birincil-kaynakla-sınırlı-içerik-denetimi-18-aralık-2026) bakınız. Özellikle:

- Bu projedeki B-spline türevleri normalize eğri parametresi $u$'ya göredir; gerçek zamana göre fiziksel hız/ivme/jerk değildir. Dinamik uçuş uygulanabilirliği ayrıca kanıtlanmamıştır.
- [38] Zeng et al. (2019) kaynağı kapalı biçimli rotorlu İHA itki gücü ve haberleşme/zaman tahsisi optimizasyonu sunar. Projedeki enerji hesabı bu modelin doğrudan uygulanması değil, ayrı ve basitleştirilmiş bir tahmindir.
- 30/30 güvenlik kabulü, bu depodaki idealize simülasyon ve sayısal kabul kapısı için geçerlidir; gerçek uçuş emniyeti, sürekli çarpışmasızlık ispatı veya mevzuat onayı değildir.
