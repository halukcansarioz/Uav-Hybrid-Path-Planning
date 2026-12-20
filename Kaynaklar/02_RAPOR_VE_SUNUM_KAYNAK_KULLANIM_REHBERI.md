# Rapor ve sunum için kaynak kullanım rehberi

**Depo:** `Uav-Hybrid-Path-Planning`  
**Sürüm tarihi:** 20 Aralık 2026  
**Kanonik kaynak dizini:** [`00_KAYNAK_DIZINI.txt`](00_KAYNAK_DIZINI.txt)  
**BibTeX:** [`references.bib`](references.bib)  
**Kaynak denetimi:** [`01_KAYNAK_DOGRULAMA_RAPORU.md`](01_KAYNAK_DOGRULAMA_RAPORU.md)

## 1. Kapsam

Bu dosya, rapor ve sunumda hangi kaynakların hangi teknik iddiaları desteklediğini gösterir. Tek geçerli numaralandırma `00_KAYNAK_DIZINI.txt` içindeki 38 kaynaklı listedir; hepsi 2020 ve sonrasıdır.

## 2. Tematik kaynak eşleştirmesi

| Konu | Kaynaklar | Kullanım |
|---|---|---|
| Optimizasyon yöntemleri ve gradyan temelleri | [1], [2], [22] | Gradyan yöntemleri, adım arama, otomatik türev |
| L-BFGS / sınır kısıtlı yöntem | [6], [30] | L-BFGS ailesi (SciPy L-BFGS-B için [36]) |
| Armijo, Nesterov ve Adam | [31], [32], [34] | Karşılaştırma çözücüleri: adım arama, hızlandırılmış gradyan, Adam |
| İHA genel bakışı ve rota planlama derlemeleri | [3], [4], [5], [11] | Uygulama alanları, meta-sezgisel ve biyo-esinli planlama derlemeleri |
| Gradyan tabanlı yörünge optimizasyonu | [7], [8], [9], [17], [18], [19], [21], [23], [24] | B-spline ve gradyan tabanlı planlayıcılar |
| Zaman-parametreli yörünge ve diferansiyel düzlük | [10], [21] | Fiziksel zaman parametrelemesi, kinodinamik uygulanabilirlik (kapsam dışı) |
| PSO / meta-sezgisel / GA | [12], [13], [14], [15], [16], [20], [25], [26], [28], [29], [33], [35], [37] | Meta-sezgisel arama ve hibrit algoritmalar |
| Çok amaçlı 3B planlama | [5], [28] | Amaç fonksiyonunun ağırlıklı toplamı |
| Enerji | [38] | Dört rotorlu İHA enerji modeli (projedeki model basitleştirilmiştir) |
| Yazılım ve bilimsel hesaplama | [36] | SciPy 1.0 (L-BFGS-B çözücüsü) |
| Tez kaynakları | [25], [27] | Meta-sezgisel yol planlama tezi; İHA yörünge/kaynak çizelgeleme tezi |

## 3. Kaynak numarası → BibTeX anahtarı

| No | BibTeX anahtarı |
|---:|---|
| 1 | `sun2020survey` |
| 2 | `murphy2022probabilistic` |
| 3 | `mohsan2022uav` |
| 4 | `poudel2023bioinspired` |
| 5 | `hooshyar2023metaheuristic` |
| 6 | `berahas2022quasi` |
| 7 | `tordesillas2022faster` |
| 8 | `zhou2021raptor` |
| 9 | `zhou2021egoplanner` |
| 10 | `romero2022mpcc` |
| 11 | `aksungur2024bibliometric` |
| 12 | `aydin2021hesapsal` |
| 13 | `altun2025pso_gwo` |
| 14 | `gezer2024hucresel` |
| 15 | `cosar2023swarm` |
| 16 | `acar2023tsp` |
| 17 | `beskirli2021gradient` |
| 18 | `sun2024bspline` |
| 19 | `du2026fixedwing` |
| 20 | `freitas2020pso` |
| 21 | `wang2022gcopter` |
| 22 | `blondel2024elements` |
| 23 | `ye2021tgk` |
| 24 | `zhou2021egoswarm` |
| 25 | `dogan2024metasezgisel` |
| 26 | `lv2025sdpgwo` |
| 27 | `xu2026trajectory` |
| 28 | `hohmann2022multiobjective` |
| 29 | `zheng2025hsbgwo` |
| 30 | `berahas2020robust` |
| 31 | `galli2023monotone` |
| 32 | `daspremont2021acceleration` |
| 33 | `shami2022pso` |
| 34 | `defossez2022simple` |
| 35 | `katoch2021ga` |
| 36 | `virtanen2020scipy` |
| 37 | `phung2021spso` |
| 38 | `jacewicz2022quadrotor` |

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

- [x] Kaynakçadaki 38 kaynağın tamamı 2020 ve sonrasıdır; ders kuralı (en az 20 kaynak; kitap, dergi, bildiri, tez; internet adresi en çok %20) sağlanmıştır.
- [x] [27] Xu PDF kapağı metin ve görsel olarak incelendi; başlık, yazar, Master of Engineering (Telecommunications), danışman ve 25 Ekim 2026 teslim tarihi doğrulandı. Dosya `27_Xu_2026_UAV_Trajectory_Thesis.pdf` adıyla arşivlendi.
- [x] Raporun metin içi numaralı atıfları [1]–[38] aralığındaki 38 kaynağın tamamını kapsıyor; kaynak dizini ve BibTeX anahtar sırası kanonik kontrolle eşleşiyor.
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
- [38] Jacewicz et al. (2022) dört rotorlu İHA için altı serbestlik dereceli, uçuş testleriyle doğrulanmış bir enerji tüketimi modeli sunar. Projedeki enerji hesabı bu modelin doğrudan uygulanması değil, ayrı ve basitleştirilmiş bir tahmindir.
- 30/30 güvenlik kabulü, bu depodaki idealize simülasyon ve sayısal kabul kapısı için geçerlidir; gerçek uçuş emniyeti, sürekli çarpışmasızlık ispatı veya mevzuat onayı değildir.
