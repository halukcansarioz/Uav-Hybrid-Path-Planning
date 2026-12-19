# Kaynak doğrulama ve arşiv denetim raporu

**Depo:** [Uav-Hybrid-Path-Planning](https://github.com/halukcansarioz/Uav-Hybrid-Path-Planning)  
**Kontrol tarihi:** 17 Aralık 2026  
**Kanonik kaynakça:** [`00_KAYNAK_DIZINI.txt`](00_KAYNAK_DIZINI.txt)  
**Kapsam:** 39 kaynak kaydı, 39 benzersiz BibTeX anahtarı ve depodaki 10 PDF.

## 1. Yönetici özeti

Geçerli numaralandırılmış kaynakça **39 kayıttan** oluşur. `references.bib` dosyası 39 benzersiz anahtara sahiptir ve anahtar sırası kaynak dizinindeki [1]–[39] sıralamasına hizalanmıştır. Önceki taslaklarda görülen [30] LaValle mükerrer kaydı, [31] Fast-Planner ve [32]–[33] eski yayın eşleştirmeleri artık geçerli değildir.

Önemli bibliyografik notlar:

- **[25] Ergezer & Leblebicioğlu (2014):** 2014 tarihli dergi makalesidir.
- **[27] Pullu (2023):** Balıkesir Üniversitesi resmi akademik sistemindeki tez danışmanı profili, tezin tam başlığını, Melike Pullu yazarını, yüksek lisans türünü, 2023 yılını ve tamamlanma durumunu listeler. Bibliyografik alanlar bu kurumsal kayıtla teyit edilmiştir. Tezin tam metin PDF'si depoda bulunmamaktadır. ([resmî profil](https://akbis.balikesir.edu.tr/profil.php?id=kucukkoc-ibrahim))
- **[28] Xu (2026):** UNSW akademik danışmanının resmî öğrenci/tez sayfası kaydı ve depodaki PDF kapağı birbiriyle uyumludur. İlk sayfa `Qianyu Xu`, tam tez başlığı, `Master of Engineering (Telecommunications)`, `Submitted: October 25, 2026`, `Course: ELEC9453 (Thesis Part C)` ve `Supervisor: Prof. Derrick Wing Kwan Ng` bilgilerini gösterir. Sayfa metin olarak çıkarılmış ve 180 dpi PNG render üzerinden görsel kontrol edilmiştir. Dosya `28_Xu_2026_UAV_Trajectory_Thesis.pdf` olarak adlandırılmıştır. ([resmî öğrenci sayfası](https://www2.ee.unsw.edu.au/~derrick/student.html))
- **[29] Hohmann et al. (2022):** 2022 IEEE Congress on Evolutionary Computation bildirisi, DOI 10.1109/CEC55065.2022.9870265.
- **[30] Fast-Planner:** Hakemli yayın değil, HKUST Aerial Robotics Group'un yazılım deposudur.
- **[31]–[39]:** L-BFGS-B, Armijo, Nesterov, PSO, Adam, genetik algoritma, SciPy, güvenlik odaklı UAV-PSO ve rotary-wing enerji literatürünü kapsar.

**BibTeX kontrolü:** 39 kayıt ve 39 benzersiz anahtar. Sıralama, [1]–[39] numaralarıyla `Kaynaklar/check_bibliography_mapping.py` tarafından otomatik denetlenir.

**Yerel PDF sınırı:** Depoda 10 PDF vardır. Bir dosyanın depoda bulunması, kapağının/tam metninin veya rapordaki her iddianın ayrıca doğrulandığı anlamına gelmez.

## 2. Güncel kaynak numarası ve BibTeX eşleştirmesi

| No. | Kaynak | BibTeX anahtarı | Not |
|---:|---|---|---|
| 1 | Nocedal & Wright (2006) | `nocedal2006numerical` | Sayısal optimizasyon |
| 2 | Boyd & Vandenberghe (2004) | `boyd2004convex` | Konveks optimizasyon |
| 3 | Beard & McLain (2012) | `beard2012small` | Küçük İHA sistemleri |
| 4 | LaValle (2006) | `lavalle2006planning` | Planlama algoritmaları |
| 5 | Rao (2019) | `rao2019engineering` | Mühendislik optimizasyonu |
| 6 | Liu & Nocedal (1989) | `liu1989limited` | L-BFGS |
| 7 | Zucker et al. (2013) | `zucker2013chomp` | CHOMP |
| 8 | Zhou et al. (2019) | `zhou2019fast` | Quadrotor yörünge üretimi |
| 9 | Zhou et al. (2021) | `zhou2021egoplanner` | EGO-Planner |
| 10 | Ding et al. (2019) | `ding2019bspline` | B-spline replanning |
| 11 | Aksungur et al. (2024) | `aksungur2024bibliometric` | Türkiye İHA tez literatürü |
| 12 | Aydın & Altun (2021) | `aydin2021hesapsal` | Hesapsal zekâ ve rota planlama |
| 13 | Çavuş & Tuncer (2017) | `cavus2017bee` | Yapay arı kolonisi |
| 14 | Pakkan & Ermiş (2010) | `pakkan2010genetic` | Genetik algoritma |
| 15 | Ercan & Gencer (2013) | `ercan2013dynamic` | Dinamik rota planlama |
| 16 | Acar et al. (2023) | `acar2023tsp` | GA/PSO uygulaması |
| 17 | Beşkirli & Tefek (2021) | `beskirli2021gradient` | Gradyan optimize edici |
| 18 | Sun et al. (2024) | `sun2024bspline` | B-spline UAV |
| 19 | Cheng et al. (2025) | `cheng2025hybrid` | Çok amaçlı 3B planlama |
| 20 | Du et al. (2026) | `du2026fixedwing` | Sabit kanatlı İHA |
| 21 | Kennedy & Eberhart (1995) | `kennedy1995pso` | Özgün PSO |
| 22 | Mellinger & Kumar (2011) | `mellinger2011minimumsnap` | Minimum-snap |
| 23 | Ratliff et al. (2009) | `ratliff2009chomp` | CHOMP bildirisi |
| 24 | Oleynikova et al. (2016) | `oleynikova2016continuous` | Sürekli-zamanlı planlama |
| 25 | Ergezer & Leblebicioğlu (2014) | `ergezer2014multiple` | 3B çoklu UAV planlama |
| 26 | Koyuncu (2006) | `koyuncu2006uav` | İTÜ yüksek lisans tezi |
| 27 | Pullu (2023) | `pullu2023uavrouting` | Balıkesir Üniversitesi danışman profilinde başlık/yazar/tür/yıl/durum teyit edildi; tam metin PDF repoda yok |
| 28 | Xu (2026) | `xu2026trajectory` | UNSW sayfası ve PDF kapağı başlık/yazar/derece/yılı doğruladı; teslim tarihi 25 Ekim 2026 |
| 29 | Hohmann et al. (2022) | `hohmann2022multiobjective` | IEEE CEC bildirisi |
| 30 | Zhou, Gao & Shen — Fast-Planner | `zhou_fastplanner` | Yazılım deposu; hakemli yayın değil |
| 31 | Byrd et al. (1995) | `byrd1995lbfgsb` | Sınır kısıtlı optimizasyon |
| 32 | Armijo (1966) | `armijo1966` | Armijo adım araması |
| 33 | Nesterov (1983) | `nesterov1983` | Hızlandırılmış gradyan |
| 34 | Shi & Eberhart (1998) | `shi1998modified` | Değiştirilmiş PSO |
| 35 | Kingma & Ba (2015) | `kingma2015adam` | Adam |
| 36 | Holland (1992) | `holland1992` | Genetik algoritma temeli |
| 37 | Virtanen et al. (2020) | `virtanen2020scipy` | SciPy |
| 38 | Phung & Ha (2021) | `phung2021spso` | Güvenlik odaklı UAV-PSO |
| 39 | Zeng et al. (2019) | `zeng2019energy` | Rotary-wing enerji modeli |

## 3. Açık bibliyografik doğrulamalar

### [27] Pullu (2023)

Balıkesir Üniversitesi resmi akademik bilgi sistemindeki [Prof. Dr. İbrahim Küçükköç profili](https://akbis.balikesir.edu.tr/profil.php?id=kucukkoc-ibrahim), “İnsansız hava aracı rotalama problemleri için matematiksel model önerileri ve Marmara bölgesinde bir uygulama” başlıklı tezi Melike Pullu adına, Yüksek Lisans, 2023, Tamamlandı olarak listeler. Böylece yazar, başlık, tez türü, yıl ve tamamlanma durumu kurumsal profilden doğrulanmıştır. Açık arşiv öğesinin kendisi bu kontrolde açılamamış ve repoda tam metin PDF bulunamamıştır; bu nedenle eser künyesi teyit edilmiş, tam metin erişimi teyit edilmemiştir.

### [28] Xu (2026)

UNSW akademik danışmanının [resmî öğrenci/tez sayfası](https://www2.ee.unsw.edu.au/~derrick/student.html), Qianyu Xu başlığını Master thesis, 2026 olarak listeler. Depodaki 80 sayfalık PDF'nin ilk sayfası da `pdftotext` ile çıkarılmış ve 180 dpi PNG render üzerinden görsel olarak incelenmiştir. Kapak; `Qianyu Xu`, tam başlık, `Master of Engineering (Telecommunications)`, `Submitted: October 25, 2026`, `Course: ELEC9453 (Thesis Part C)` ve `Supervisor: Prof. Derrick Wing Kwan Ng` bilgilerini içerir. Kaynak yılı ve dosya adı bu nedenle 2026 olarak doğrulanmıştır.

### [29] Hohmann et al. (2022)

Nihai atıf 2022 IEEE CEC bildirisi ve DOI ile yapılmalıdır: [10.1109/CEC55065.2022.9870265](https://doi.org/10.1109/CEC55065.2022.9870265). HRI Europe PDF kaydı aynı bildirinin preprint'i olarak kullanılabilir.

## 4. Yerel PDF envanteri

GitHub ana dalında 10 PDF bulunmaktadır:

| Dosya | Kaynak | Durum |
|---|---:|---|
| `02_Boyd_Vandenberghe_2004_Convex_Optimization.pdf` | 2 | Dosya mevcut; kapak/tam metin kontrolü ayrı |
| `07_Zucker_CHOMP_2013_IJRR.pdf` | 7 | Dosya mevcut; kapak/tam metin kontrolü ayrı |
| `08_Zhou_2019_Fast_Autonomous_Flight_arXiv.pdf` | 8 | Dosya mevcut; kapak/tam metin kontrolü ayrı |
| `11_Eren_2024_IHA_Tezler_Bibliyometrik.pdf` | 11 | Dosya mevcut; kapak/tam metin kontrolü ayrı |
| `12_Aydin_Altun_2021_Hesapsal_Zeka_IHA.pdf` | 12 | Dosya mevcut; kapak/tam metin kontrolü ayrı |
| `13_Cavus_Tuncer_2017_YAB_IHA_Rota.pdf` | 13 | Dosya mevcut; kapak/tam metin kontrolü ayrı |
| `15_Ercan_Gencer_2013_IHS_Dinamik_Rota.pdf` | 15 | Dosya mevcut; kapak/tam metin kontrolü ayrı |
| `23_Ratliff_2009_CHOMP_ICRA.pdf` | 23 | Dosya mevcut; kapak/tam metin kontrolü ayrı |
| `28_Xu_2026_UAV_Trajectory_Thesis.pdf` | 28 | PDF kapak bilgileri 25 Ekim 2026 teslim tarihi ve MEng (Telecommunications) derecesiyle doğrulandı |
| `29_Hohmann_2022_MultiObjective_3D_UAV_Path.pdf` | 29 | IEEE CEC künyesiyle uyumlu; içerik kontrolü ayrı |

PDF'lerin repoda bulunmaması kaynağın hatalı olduğu anlamına gelmez. Telif/lisans incelemesi olmadan yeni tam metin kopyaları depoya eklenmemelidir.

## 5. Rapor, sunum ve deney sonuçlarıyla eşleştirme

- Kanonik kaynakça [1]–[39] aralığındadır.
- Önceki rapor metin taramasında [1]–[39] numaralarının kullanıldığı görülmüştür. Matematiksel gösterimlerdeki `[0]` veya `[48]` benzeri diziler kaynak atfı olarak kabul edilmemelidir.
- BibTeX numara/anahtar sırası artık otomatik kontrolle denetlenir; bu test akademik doğrulamanın yerine geçmez.
- Rapor/PDF/PPTX güncellemelerinden sonra sayfa ve slaytların görsel düzeni tekrar render edilmelidir.
- Arazi ve Türkiye CBS koridor sonuçları simülasyondur; gerçek uçuş veya resmî hava sahası doğrulaması değildir.

## 6. Sonraki akademik kontrol listesi

1. [27] Pullu: bibliyografik alanlar resmî Balıkesir Üniversitesi akademik profilinden doğrulandı; tam metin PDF depoda yok.
2. [28] Xu: resmî UNSW öğrenci/tez sayfası ile PDF kapağı 2026 yılını, başlığı, yazarı ve Master of Engineering (Telecommunications) derecesini doğrulamaktadır; kapakta teslim tarihi 25 Ekim 2026'dır.
3. [29] Hohmann kaynağında IEEE CEC bildirisi ve DOI atfını koru.
4. Rapor metin içi atıflarını tam yazar/başlık/DOI ile akademik son okumadan geçir.
5. Gerçek uçuş iddiasında bulunmadan, daha gerçekçi dinamik ve belirsizlik deneyleri ekle.

**Otomatik test durumu:** GitHub Actions Python 3.10, 3.11, 3.12 ve 3.13 sürümlerinde birim testlerini çalıştırır. Son doğrulanmış CI matrisi her sürümde 71/71 testin başarılı olduğunu bildirmiştir.

## 7. Bağlantılar

- [Kanonik kaynak dizini](00_KAYNAK_DIZINI.txt)
- [BibTeX](references.bib)
- [Kaynak durum tablosu](KAYNAK_DURUMU.md)
- [Rapor/sunum kaynak rehberi](02_RAPOR_VE_SUNUM_KAYNAK_KULLANIM_REHBERI.md)
- [GitHub deposu](https://github.com/halukcansarioz/Uav-Hybrid-Path-Planning)


## 8. Teknik iddialar için birincil kaynakla sınırlı içerik denetimi (18 Aralık 2026)

Bu bölüm, rapordaki bütün 39 atfın satır satır incelendiği anlamına gelmez. Aşağıdaki denetim, yöntem ve fiziksel uygulanabilirlik iddialarını etkileyen seçilmiş birincil yayınlarla sınırlıdır.

| Rapordaki konu/iddia | Kontrol edilen birincil kaynak | Kaynağın desteklediği kapsam ve rapora uygulanabilecek sınır |
|---|---|---|
| PSO'nun türev gerektirmeyen meta-sezgisel arama yöntemi olarak kullanılması | [21] Kennedy & Eberhart (1995), [IEEE Xplore](https://doi.org/10.1109/ICNN.1995.488968) | Özgün çalışma, parçacık sürüsü metoduyla sürekli doğrusal olmayan fonksiyonların optimizasyonu kavramını tanıtır. Bu kaynak PSO ailesini tanımlar; bu projedeki PSO'nun global optimum bulduğunu veya her başlangıçta güvenli rota bulacağını kanıtlamaz. |
| L-BFGS-B'nin kutu kısıtlı yerel iyileştirmede kullanılması | [6] Liu & Nocedal (1989), [31] Byrd et al. (1995), [SIAM DOI](https://doi.org/10.1137/0916069) | [6] sınırlı hafızalı BFGS yönteminin büyük ölçekli optimizasyondaki temelini, [31] ise basit sınırlar altındaki doğrusal olmayan optimizasyon için gradyan izdüşümü ve sınırlı hafızalı Hessian yaklaşımını açıklar. Bu yayınlar kodun SciPy L-BFGS-B çağrısıyla yöntemsel olarak tutarlıdır; çözümün global optimum olduğunu söylemez. |
| B-spline yörüngesi ve fiziksel dinamik uygulanabilirlik | [10] Ding et al. (2019), [18] Sun et al. (2024), [22] Mellinger & Kumar (2011) | Sun et al. B-spline tabanlı gradyan yol planlamasını yörünge zaman ayarlaması ve hız/ivme/jerk sınırlarının sağlanmasıyla birlikte ele alır ([Scientific Reports, 2024](https://doi.org/10.1038/s41598-024-65463-w)). [22] minimum-snap ve kuadrotor kontrol bağlamını sunar. Projedeki kod eğriyi $u\\in[0,1]$ parametresinde optimize eder; fiziksel zaman yasası, hız-ivme-jerk sınırları veya otopilot izleme denetimi uygulamaz. Bu yayınlar teorik bağlamı destekler, projenin dinamik uçuş uygunluğunu doğrulamaz. |
| PSO ile birleştirilmiş çok amaçlı kentsel rota planlama | [19] Cheng et al. (2025), [Taylor & Francis DOI](https://doi.org/10.1080/10106049.2025.2538099) | Cheng et al. PSO'yu Sparrow Search Algorithm ve genetik algoritmayla birleştiren çok amaçlı bir çerçeve sunar. Bu, literatürde hibrit meta-sezgisel arama örneğidir; projedeki PSO + B-spline + L-BFGS-B mimarisiyle aynı yöntem değildir ve sonuçları bu projeye taşınamaz. |
| Sabit kanatlı araçlarda gradyan tabanlı gerçek zamanlı engelden kaçınma | [20] Du et al. (2026), [Chinese Journal of Aeronautics DOI](https://doi.org/10.1016/j.cja.2026.104108) | Çalışma sabit kanatlı İHA'lar için dinamik ve engel kısıtları altında gradyan tabanlı yörünge planlaması inceler. Proje ise sabit kanat dinamiği, zamanla parametrelenmiş kontrol girdileri veya gerçek zamanlı araç çevrimini modellemez; bu yayın proje uygulamasının uçuşa hazır olduğunu göstermez. |
| Armijo geri izleme adım araması | [32] Armijo (1966), [Pacific Journal of Mathematics](https://msp.org/pjm/1966/16-1/p01.xhtml) | Kaynak, Lipschitz sürekli birinci türevlere sahip fonksiyonlar için adım boyu küçültme/azalma koşulunu verir. Armijo koşulunun kullanılması tek başına bu projenin konveks olmayan amaç fonksiyonunda global optimum veya genel yakınsama garantisi sağlamaz. |
| Konveks optimizasyonda hızlandırılmış gradyan | [33] Nesterov (1983), [MathNet / Doklady](https://mathnet.ru/eng/dan46009) | Makale, konveks programlama bağlamında $O(1/k^2)$ yakınsama hızına sahip bir yöntem sunar. Bu teorik hız, projenin konveks olmayan rota maliyetine veya L-BFGS-B uygulamasına doğrudan atfedilemez. |
| Güvenlik odaklı küresel PSO varyantı | [38] Phung & Ha (2021), [Applied Soft Computing DOI](https://doi.org/10.1016/j.asoc.2021.107376) | Çalışma, hız ve dönüş/yükselme-alçalma açıları gibi parametrelerle tanımlanan küresel PSO değişkenleri üzerinden güvenlik odaklı rota planlaması sunar. Projedeki PSO ara waypoint koordinatlarını optimize eder; farklı parametreleştirmeler ve deney koşulları nedeniyle bu yayının güvenlik iddiaları projeye kanıt olarak kullanılamaz. |
| Enerji hesabının literatürle ilişkisi | [39] Zeng et al. (2019), [IEEE Xplore](https://doi.org/10.1109/TWC.2019.2902559) | Zeng et al. döner kanatlı İHA için kapalı biçimli itki gücü modeli geliştirir ve haberleşme kısıtları altında rota, zaman tahsisi ve görev süresini birlikte optimize eder. Projedeki Kod/enerji_modeli.py ise sabit varsayımlı, ayrı çalışan bir karşılaştırma tahminidir; Zeng modelinin doğrudan uygulanması değildir ve ana rota amaç fonksiyonuna bağlı değildir. |
| Güvenlik ve 30 tohumlu performans sonuçları | Proje kodu ve Kod/results/multi_seed_trials.csv, multi_seed_summary.json | 30/30 kabul, minimum açıklık ve rota/süre istatistikleri dış literatür iddiası değildir; bu depodaki kod ve simülasyon çıktılarının sonuçlarıdır. 10.000 noktalı + adaptif kontrol, sayısal bir simülasyon kabul kapısıdır; sürekli uzay için matematiksel çarpışmasızlık ispatı, gerçek uçuş emniyeti veya mevzuat onayı değildir. |

### Düzeltilen yorumlar

- Kırıklı waypoint rotasının köşelerinde teğet süreksizdir; klasik eğrilik köşede tanımlı değildir. “Her köşede sonsuz ivme” ifadesi zaman parametrelemesi ve hız profili belirtilmeden mutlak bir fiziksel sonuç gibi yazılmamalıdır.
- Kodun B-spline V, A, J dizileri gerçek zamana göre hız/ivme/jerk değil, normalize u parametresine göre birinci/ikinci/üçüncü türevlerdir. Geometrik eğrilik bu türevlerle hesaplanabilir; fiziksel dinamik limitleri için zaman parametreleştirmesi gerekir.
- Enerji yüzdeleri, literatürdeki gerçek rotorlu İHA güç modelinin veya uçuş testinin sonucu değildir; proje içindeki basitleştirilmiş modelin tahminidir.
- [18]–[20] ve [38] ilişkili rota planlama yöntemleridir; mimari, araç tipi, dinamik model ve karar değişkenleri proje ile aynı değildir. Bunlar proje sonuçlarının doğrulaması gibi sunulmamalıdır.
- [32] Armijo ve [33] Nesterov kaynakları, ilgili adım arama/konveks optimizasyon ilkelerini açıklar; konveks olmayan rota maliyetinde global çözüm veya projeye özgü yakınsama oranı garantisi vermez.

### Kalan akademik denetim

Bu ek denetim [18]–[20], [32]–[33] ve [38] için özgün yayın/ yayıncı metaverisi ve özet kapsamını da karşılaştırır; [1]–[39] kaynaklarının tamamı için her rapor cümlesinin tam metinle satır satır eşleştirilmesi yine tamamlanmış değildir. Özellikle [11]–[17], [23]–[30] ve [34]–[37] için iddia bazında akademik okuma sürmektedir. Bu sınırlı denetim tamamlanmış akademik kaynak incelemesi olarak sunulmamalıdır.
