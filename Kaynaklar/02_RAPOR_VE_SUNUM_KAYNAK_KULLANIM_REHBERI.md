# Rapor ve sunum için kaynak kullanım rehberi

**Depo:** `Uav-Hybrid-Path-Planning`  
**Sürüm tarihi:** 17 Aralık 2026  
**Kanonik kaynak dizini:** [`00_KAYNAK_DIZINI.txt`](00_KAYNAK_DIZINI.txt)  
**BibTeX:** [`references.bib`](references.bib)  
**Kaynak denetimi:** [`01_KAYNAK_DOGRULAMA_RAPORU.md`](01_KAYNAK_DOGRULAMA_RAPORU.md)

## 1. Kapsam

Bu dosya, rapor ve sunumda hangi kaynakların hangi teknik iddiaları desteklediğini ve [1]–[39] kaynak numaralarının BibTeX anahtarlarını gösterir. Tek geçerli numaralandırma `00_KAYNAK_DIZINI.txt` içindeki güncel 39 kaynaklı listedir.

[27] Pullu'nun bibliyografik alanları Balıkesir Üniversitesi resmi akademik sistemindeki danışman profiliyle teyit edilmiştir; tam metin PDF repoda yoktur. [28] Xu için UNSW resmi öğrenci/tez sayfası ve PDF kapağı 2026 bilgisini doğrular; yerel dosya `28_Xu_2026_UAV_Trajectory_Thesis.pdf` adını taşır. Kapakta 25 Ekim 2026 teslim tarihi ve Master of Engineering (Telecommunications) derecesi görülür. [30] Fast-Planner bir yazılım deposudur; hakemli makale olarak sınıflandırılmamalıdır.

## 2. Tematik kaynak eşleştirmesi

| Konu | Kaynaklar | Kullanım |
|---|---|---|
| Optimizasyon matematiği ve kısıtlar | [1], [2], [5] | Amaç fonksiyonu ve kısıtlı optimizasyon |
| L-BFGS / sınır kısıtlı yöntem | [1], [6], [31] | L-BFGS ailesi ve L-BFGS-B |
| Armijo ve Nesterov | [32], [33] | Karşılaştırma çözücülerinde adım arama ve hızlandırılmış gradyan |
| İHA modeli ve rota planlama | [3], [4], [15], [26] | Küçük İHA sistemleri ve planlama temelleri |
| PSO ve değişkenleri | [12], [13], [16], [21], [34], [38] | Özgün/değiştirilmiş PSO ve güvenlik odaklı UAV-PSO |
| Genetik algoritma | [14], [36] | GA uygulaması ve algoritma temeli |
| Gradyan tabanlı hareket planlama / CHOMP | [7], [23], [24] | CHOMP ve sürekli-zamanlı yörünge optimizasyonu |
| Quadrotor yörünge üretimi ve B-spline | [8], [9], [10], [18], [22], [30] | Hızlı yörünge üretimi, B-spline planlama ve yazılım örneği |
| Çok amaçlı kentsel 3B planlama | [19], [29] | Karmaşık/kentsel 3B rota planlama |
| Türkiye İHA literatürü | [11], [12], [13], [14], [15], [16], [27] | Yerel araştırma bağlamı; [27] için teyit notu korunmalı |
| İHA haberleşmesi ve kaynak çizelgeleme | [28] | UNSW 2026 Master of Engineering tezi; kapak teslim tarihini 25 Ekim 2026 olarak doğrular |
| Yazılım ve bilimsel hesaplama | [30], [37] | Fast-Planner ve SciPy altyapısı |
| Enerji modeli | [3], [39] | Rotary-wing enerji literatürü; projenin çıktısı yine model tahminidir |
| Adam karşılaştırması | [35] | Adam optimize edicisinin özgün çalışması |

## 3. Kaynak numarası → BibTeX anahtarı

| Kaynak | BibTeX anahtarı |
|---:|---|
| [1] | `nocedal2006numerical` |
| [2] | `boyd2004convex` |
| [3] | `beard2012small` |
| [4] | `lavalle2006planning` |
| [5] | `rao2019engineering` |
| [6] | `liu1989limited` |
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
| [19] | `cheng2025hybrid` |
| [20] | `du2026fixedwing` |
| [21] | `kennedy1995pso` |
| [22] | `mellinger2011minimumsnap` |
| [23] | `ratliff2009chomp` |
| [24] | `oleynikova2016continuous` |
| [25] | `ergezer2014multiple` |
| [26] | `koyuncu2006uav` |
| [27] | `pullu2023uavrouting` |
| [28] | `xu2026trajectory` |
| [29] | `hohmann2022multiobjective` |
| [30] | `zhou_fastplanner` |
| [31] | `byrd1995lbfgsb` |
| [32] | `armijo1966` |
| [33] | `nesterov1983` |
| [34] | `shi1998modified` |
| [35] | `kingma2015adam` |
| [36] | `holland1992` |
| [37] | `virtanen2020scipy` |
| [38] | `phung2021spso` |
| [39] | `zeng2019energy` |

## 4. Yöntem ve sonuçların doğru yorumlanması

- **Ana araştırma uygulaması:** Python/Colab tarafında PSO taslağı kübik B-spline ile temsil edilir ve SciPy `L-BFGS-B` ile analitik gradyan kullanılarak iyileştirilir.
- **Tarayıcı CBS demosu:** İkinci aşama Barzilai–Borwein (BB) adım boyu/momentum yaklaşımıdır; tam SciPy L-BFGS-B değildir. Web demo sonuçları Python/Colab sonuçlarıyla aynı çözücünün çıktısı gibi sunulmamalıdır.
- **Güvenlik:** Optimizasyon sonrasında ayrı kabul kapısı minimum 3 m açıklığı yoğun/adaptif örneklemeyle kontrol eder. Bu, resmî havacılık emniyet sertifikasyonu veya gerçek uçuş onayı değildir.
- **Enerji:** Basitleştirilmiş tahmin ana rota optimizasyonu içinde doğrudan minimize edilmez; rüzgâr, aerodinamik sürükleme ve gerçek batarya davranışı içermez. Gerçek enerji ölçümü veya garantili tasarruf gibi ifade edilmemelidir.
- **PSO/GA:** Bu projede meta-sezgisel optimizasyon yöntemleridir. PSO global optimum garantisi vermez; L-BFGS-B ise başlangıç taslağından yerel iyileştirme yapar.
- **Coğrafi deney:** Tennessee USGS DEM arazi verisi ve Türkiye koridorlarının sanal engel/tampon geometrileriyle yapılan çalışma bilgisayar simülasyonudur. Koridorlar güncel NOTAM veya resmî yasaklı hava sahası verisi olarak doğrulanmış değildir.

## 5. 30 tohumlu eşleştirilmiş istatistik
`Kod/results/multi_seed_trials.csv` içindeki aynı 30 seed için PSO + kurtarma ve Hibrit + kurtarma sonuçları eşleştirilmiştir. Hibrit − PSO + kurtarma rota uzunluğu farkı **-20,20 m**; eşleştirilmiş t %95 aralığı **[-28,54; -11,86] m**, 30.000 tekrarlı bootstrap %95 aralığı **[-28,64; -12,99] m**'dir. Toplam işlem süresi farkı **0,80 s**; eşleştirilmiş t aralığı **[0,08; 1,51] s**, bootstrap aralığı **[0,09; 1,42] s**'dir. Minimum açıklık farkı **-0,46 m** (bootstrap %95 aralığı **[-0,60; -0,34] m**). Wilcoxon işaretli sıra testi: rota uzunluğu W=19.0, p=5.72e-07, eşleştirilmiş Cohen d=-0.9044; toplam süre W=107.0, p=0.00871, d=0.4163; minimum açıklık W=7.0, p=3.54e-08, d=-1.2489. Her iki yöntem de 30/30 ve 30/30 simülasyonda 3,0 m güvenlik kabulünü sağlamış, L-BFGS-B yakınsaması 27/30 olmuştur. Sonuçlar keşifsel olup yalnızca mevcut idealize simülasyon örneklemi için geçerlidir.

## 6. Gelecek çalışma ve doğrulama

1. Zaman parametreleştirme, hız/ivme/jerk ve minimum dönüş yarıçapı kısıtlarını içeren kinodinamik model.
2. Rüzgâr, GPS/sensör belirsizliği ve dinamik engeller altında daha geniş Monte Carlo deneyleri.
3. Güncel/resmî hava sahası ve NOTAM verilerini doğrulayarak geofence kısıtlarını ekleme.
4. Software-in-the-loop / hardware-in-the-loop; ardından yalnızca gerekli izinlerle saha uçuşu.
5. Daha fazla seed/harita ve eşleştirilmiş parametrik-parametrik olmayan istatistiksel testler.

## 7. Son teslim kontrolü

- [x] [27] Pullu tezinin başlık/yazar/tür/yıl/durum bilgileri resmî Balıkesir Üniversitesi akademik danışman profilinden doğrulandı; tam metin PDF'nin repoda olmadığı kaydedildi.
- [x] [28] Xu PDF kapağı metin ve görsel olarak incelendi; başlık, yazar, Master of Engineering (Telecommunications), danışman ve 25 Ekim 2026 teslim tarihi doğrulandı. Dosya `28_Xu_2026_UAV_Trajectory_Thesis.pdf` olarak düzeltildi.
- [x] Raporun metin içi numaralı atıfları [1]–[39] aralığındaki 39 kaynağın tamamını kapsıyor; kaynak dizini ve BibTeX anahtar sırası kanonik kontrolle eşleşiyor.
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
- [39] Zeng et al. (2019) kaynağı kapalı biçimli rotorlu İHA itki gücü ve haberleşme/zaman tahsisi optimizasyonu sunar. Projedeki enerji hesabı bu modelin doğrudan uygulanması değil, ayrı ve basitleştirilmiş bir tahmindir.
- 30/30 güvenlik kabulü, bu depodaki idealize simülasyon ve sayısal kabul kapısı için geçerlidir; gerçek uçuş emniyeti, sürekli çarpışmasızlık ispatı veya mevzuat onayı değildir.
