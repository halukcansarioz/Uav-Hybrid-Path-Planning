# Sunum Konuşma Metni — Haluk Can Sarıöz (255112046)
İHA için Hibrit PSO + L-BFGS-B ile 3B Rota Planlama · BLM 599 Optimizasyon Teorisi
Bu metin, sunum dosyasındaki konuşmacı notlarının (slaytın kenarındaki not bölümü) aynısıdır; slayt sırasına göredir. Slayt 1–18 ana sunum, 19–33 yedek slaytlardır.

## Slayt 1 — Kapak

Sayın Hocam ve değerli katılımcılar, ben Haluk Can Sarıöz.
BLM 599 Optimizasyon Teorisi dersi kapsamında hazırladığım "İnsansız Hava Araçları için Meta-Sezgisel ve Gradyan Tabanlı Hibrit Optimizasyon ile 3 Boyutlu Rota Planlama: PSO ve analitik gradyan tabanlı hibrit rota planlama" başlıklı dönem projemi arz ediyorum.

Bu çalışmada, üç boyutlu engelli bir hava sahasında insansız hava aracının hem çarpışmadan güvenle ilerlemesini hem de otopilot sistemleri tarafından izlenebilecek geometrik açıdan düzgün bir yörünge üretmesini amaçladık.

## Slayt 2 — Proje Özeti ve Sunum Akışı

Sayın hocam, değerli katılımcılar. Bu sunumda dönem projemi baştan sona anlatacağım: İnsansız hava araçları için PSO ve L-BFGS-B'yi birleştiren hibrit bir 3 boyutlu rota planlama yöntemi.
Önce neyi yaptığımı söyleyeyim. 100'e 100'e 50 metrelik bir alanda 8 silindirik engel var. İHA'yı başlangıç noktasından hedefe, engellere en az 3 metre mesafe bırakarak, mümkün olduğunca kısa ve yumuşak bir rotayla götürmek istiyorum. Bunu iki aşamada yapıyorum. Birinci aşamada parçacık sürü optimizasyonu, yani PSO, engellerin etrafından dolaşan kaba bir koridor buluyor. İkinci aşamada bu koridoru kübik B-spline eğrisine çeviriyor ve L-BFGS-B ile analitik gradyan kullanarak düzgün bir yörüngeye dönüştürüyorum.
Dersle bağlantısı şu: Projenin çekirdeği gradyan tabanlı optimizasyon. KKT koşulları, quasi-Newton yöntemleri, Wolfe çizgi araması ve analitik gradyanın türetilmesi; hepsi dersin konusu ve ikinci aşamada bunları kullanıyorum.
Sunum akışı sağdaki gibi: önce problem ve literatür, sonra matematiksel model ve teori, ardından hibrit mimari ve iterasyonların sayılarla gösterimi, sonra sonuçlar ve istatistik, enerji modeli ile gerçek arazi deneyi, yazılım ve Türkiye CBS uygulaması, en sonda da donanım entegrasyonu, sınırlılıklar ve sonuç.
Altta katkılarımı özetledim: sekiz yöntemli karşılaştırma, otuz tohumlu eşleştirilmiş istatistik, basit bir enerji modeli, USGS gerçek arazi verisiyle deney, tarayıcıda çalışan Türkiye uygulaması ve kırk dört birim testi.

## Slayt 3 — Tekil Yöntemlerin Sınırlamaları

Problem tanımı incelendiğinde, tekil optimizasyon yöntemlerinin iki temel sınırlamaya sahip olduğu görülmektedir:
• Sol tarafta yer alan yerel optimizasyon yöntemi (L-BFGS-B), başlangıçtaki doğrusal hatta bağlı kaldığından engellerin arkasında yerel en küçük noktada kalmakta ve engele çarpmaktadır.
• Ortadaki küresel arama yöntemi (PSO), engelleri aşabilmesine karşın parçalı doğrusal yapısı nedeniyle 41,25°'ye ulaşan keskin dönüşler ve yüksek ani sarsıntı oluşturmaktadır.
• Önerilen iki aşamalı hibrit yaklaşımda ise birinci aşamada PSO ile güvenli bir koridor belirlenmekte, ikinci aşamada L-BFGS-B ile yörünge düzgünleştirilerek her iki sorun birlikte çözülmektedir.

## Slayt 4 — İHA Hareket Modeli ve Engel Alanı

Uçuş ve çevre modelimiz dört temel bileşenden oluşmaktadır:
1. İnsansız hava aracının hareketi üç boyutlu konum ve yönelim açısı üzerinden tanımlanmaktadır.
2. 100×100×50 metrelik test hacmindeki 8 silindirik engel için işaretli uzaklık alanı kullanılmaktadır; bu alan çoklu engel sınırlarında parçalı türevlenebilir olduğundan en yakın engel dalının alt-gradyanı hesaplanmaktadır.
3. Engel sınırlarındaki sert geçişleri yumuşatmak amacıyla yumuşatılmış ceza fonksiyonu uygulanmaktadır.
4. Yörünge, 20 kontrol noktası ve 150 örneklem noktasından oluşan kübik B-spline eğrisiyle temsil edilerek 3,0 m güvenlik payı ve 3–48 m irtifa sınırları korunmaktadır.

## Slayt 5 — Gradyan Tabanlı Optimizasyon ve KKT Çerçevesi

Matematiksel modelimizde toplam maliyet; yol uzunluğu, pürüzsüzlük, engel güvenliği ve yumuşak dönüş olmak üzere dört hedefin dengelenmesiyle tanımlanmaktadır.
Sağdaki kartta vurgulandığı üzere, dört bileşenin tamamı için türevler sayısal yaklaşımla değil, zincir kuralıyla kapalı formda hesaplanmaktadır. Çoklu engel mesafe fonksiyonu Voronoi ve silindir üst kenar sınırlarında parçalı türevlenebilir olduğu için en yakın engelin alt-gradyanı kullanılmaktadır; tüm uzayda kesintisiz C¹ süreklilik gereksinimi hâlinde yumuşak en küçük (LogSumExp) yaklaşımı uygulanabilir.
Ayrıca belirtmek gerekir ki buradaki ivme ve sarsıntı ölçütleri fiziksel zaman yerine eğri adımlarına göre hesaplanan parametrik düzgünlük göstergeleridir.

## Slayt 6 — İki Aşamalı Hibrit Rota Planlama Akışı

Önerilen hibrit mimari dört ardışık aşamada çalışmaktadır:
1. İlk aşamada saha boyutları, 8 silindirik engel, 3,0 m güvenlik payı ve 3–48 m irtifa sınırları tanımlanmaktadır.
2. İkinci aşamada PSO, 60 parçacık ve 120 adım ile engelleri aşan taslak koridoru 2,513 saniyede belirlemektedir.
3. Üçüncü aşamada L-BFGS-B çözücüsü, 20 kontrol noktalı B-spline eğrisi üzerinde kesin türevlerle eğriliği ve sarsıntıyı 1,102 saniyede en aza indirmektedir. Ana akışta SciPy kütüphanesinin L-BFGS-B çözücüsü kullanılmakta olup, sıfırdan yazılan sürüm yalnızca doğrulama amaçlıdır.
4. Son aşamada yörünge 10.000 noktada denetlenerek 3,3276 m açıklık ve 1,04° dönüş açısı doğrulanmaktadır.

Terim Açıklamaları: Buradaki her bir parçacık, 6 ara yol noktasının koordinatlarından oluşan tam bir aday rotayı temsil etmektedir. 60 parçacık 120 adım boyunca güncellenerek toplam 7.200 aday rota değerlendirilir. İkinci aşamada ise bu taslak, 20 kontrol noktalı B-spline eğrisine dönüştürülerek L-BFGS-B Yarı-Newton çözücüsü ile düzgünleştirilir.

## Slayt 7 — PSO: Bir İterasyonda Ne Oluyor?

İterasyon, aynı hesabın tekrar edilen bir turu demek. PSO'da 60 aday rotamız var, her birine parçacık diyoruz. Bir turda dört şey oluyor: her parçacığa yeni bir hız hesaplıyoruz, parçacığı o hız kadar kaydırıyoruz, yeni rotanın ne kadar iyi olduğunu ölçüyoruz ve daha iyiyse rekoru güncelliyoruz. Bunu 120 kez tekrar ediyoruz.
Hız formülündeki üç terim üç sorunun cevabı: az önce nereye gidiyordum, benim en iyi rotam neredeydi, sürünün en iyi rotası nerede.

## Slayt 8 — L-BFGS-B: Sayılarla Tek Bir Adım

İkinci aşamada artık rastgelelik yok. Her turda gradyanı hesaplıyoruz. Gradyan, bir kontrol noktasını hangi yöne oynatırsam maliyetin artacağını söyler. Biz maliyeti düşürmek istediğimiz için ters yöne gidiyoruz.
Örneğin ikinci kontrol noktasında gradyanın üç bileşeni de negatif. Yani x, y ve z'yi artırırsam maliyet düşer. Nitekim ilk iterasyonda üçü de artıyor ve toplam maliyet 441 binden 296 bine iniyor.
L-BFGS'in farkı, adımı atarken son 10 adımı hatırlayıp yüzeyin eğriliğini tahmin etmesi. Sondaki B de box, yani koordinatlar saha ve irtifa sınırlarının dışına çıkamaz.

## Slayt 9 — İterasyonlar İlerledikçe Rota

Bu tek adımı tekrar tekrar yapınca ne olduğunu burada görüyoruz. Başta rota 2,50 metre açıklıkta, güvenli değil. İlk on adımda maliyet 441 binden 9 bine düşüyor ama açıklık hâlâ yetersiz. Ellinci adımda 2,81, yüzüncü adımda 3,12 metre: rota artık güvenli. Sonrası ince ayar; 3,33 metrede duruyor, çünkü artık adım atmak maliyeti anlamlı biçimde düşürmüyor. Yakınsama dediğimiz şey bu.

## Slayt 10 — Hibrit Model Temel Performans Kazanımları

Temel deneysel kazanımlarımız dört ana başlıkta özetlenmektedir:
• Parçalı doğrusal PSO rotasında 41,25° kırıklar bulunurken (köşe eğriliği tanımsız), hibrit rota C² sürekli olup maksimum eğriliği 0,0209 m⁻¹ (R_min ≈ 47,8 m) düzeyindedir.
• Eşit 3,72 m güvenlik payıyla 30 tohumda hibrit rota ortalama 20,20 m (%11,6) daha kısa (153,46 m vs. 173,66 m) ve 4,2 kat daha tutarlıdır.
• 10.000 noktalı kontrolde 3,3276 m minimum açıklık 3,615 saniyede sağlanmaktadır.

## Slayt 11 — 3B Uzayda Çarpışmasız ve Düzgün Rota

Üç boyutlu yörünge grafiğinde Başlangıç (5, 5, 8) noktasından Hedef (95, 95, 32) noktasına uzanan üç farklı rota karşılaştırılmaktadır.
Kırmızı kesikli çizgi ile gösterilen Sadece Gradyan yöntemi yerel en küçük noktada kalarak −0,5757 m açıklıkla engelin içinden geçmektedir. Turuncu renkle gösterilen Sadece PSO rotası engellerden kaçınmakta, ancak keskin köşeler oluşturmaktadır. Yeşil renkle gösterilen hibrit yörünge ise 3,3276 m güvenlik açıklığını koruyarak 151,26 m uzunluğunda düzgün ve çarpışmasız bir rota çizmektedir.

## Slayt 12 — Üç Yöntemin Tam Simülasyon Metrikleri

Üst tabloda sekiz çözücünün tekil senaryo sonuçları, alt kutuda ise eşit 3,72 m optimizasyon payıyla yürütülen 30 tohumlu Monte Carlo sağlamlık testi yer almaktadır.
Her iki yöntem de 4 denemelik kurtarma ile 30/30 (%100,00) güvenlik başarısına ulaşmaktadır (ilk denemede PSO 15/30 = %50,00, Hibrit 17/30 = %56,67; L-BFGS-B yakınsama 27/30 = %90,00).
Dolayısıyla hibrit yaklaşımın temel üstünlüğü başarı oranı değil, ortalama 20,20 m (%11,6) daha kısa (153,46 ± 5,13 m vs. 173,66 ± 21,58 m), 4,2 kat daha tutarlı ve C² sürekli pürüzsüz rota üretmesidir.
Yeni eşleştirilmiş sonuç: hibrit işlem hattı ortalama 1,06 s daha uzundur; eşleştirilmiş t %95 aralığı [0,21; 1,91] s, bootstrap %95 aralığı [0,21; 1,79] s'dir; her iki aralık da sıfırın üzerindedir.

## Slayt 13 — Basitleştirilmiş Modelde Tahmini Enerji Farkı: %23,5

Hibrit rotanın enerji etkisini basit bir modelle hesapladım. Üç kalem var: havada kaldığı süre, tırmanış ve virajda yavaşlayıp tekrar hızlanma. Basitleştirilmiş modelde hibrit rotanın tahmini enerji değeri ortalama yüzde 23,5 daha düşüktür. Bu gerçek uçuşta ölçülmüş tüketim değildir; model aerodinamik sürükleme, rüzgâr ve batarya davranışını içermez. Aynı PSO taslağını sadece yumuşattığımızda fark yüzde 2,3; yani kazancın büyük kısmı daha kısa rotadan geliyor. Aerodinamik model yok, o gelecek çalışma.

## Slayt 14 — USGS DEM Üzerinde Arazi Simülasyonu

Yöntemi gerçek bir arazide de denedim. Veri USGS’in Tennessee yükselti haritası. İHA 900 metrenin üstüne çıkamıyor, bu yüzden dağların arasından geçmek zorunda. Sadece gradyan düz gittiği için dağa çarpıyor. PSO 30 denemenin 22’sinde güvenli rota buluyor ama çok dolanıyor. Hibrit 30’unda da güvenli ve ortalama 25 kilometre.
Kapsam notu: USGS Jacksboro (Tennessee) DEM gerçek topoğrafik yükseklik verisidir; rota üretimi ve 30 seed sonuçları bilgisayar simülasyonudur. Bu slayt gerçek İHA uçuşu, saha testi veya uçuş emniyeti sertifikasyonu göstermez. 900 m tavan ve 50 m arazi açıklığı simülasyon parametreleridir.

## Slayt 15 — Türkiye Koridorlarında CBS Simülasyon Senaryoları

Bu tabloda beş Türkiye uçuş koridoru ile üç sınır senaryosunun sonuçları sunulmaktadır.
Kocaeli–Ankara, İstanbul–Bursa, Ankara–Konya, İzmir–Antalya ve Erzurum–Trabzon dâhil engel içeren yedi senaryonun tamamında 6 km güvenlik şartı sağlanmış ve 0,09°–1,28° aralığında düşük tırmanış eğimleri elde edilmiştir. 180° tarih çizgisi senaryosunda ise engel bulunmadığından açıklık metriği hesaplanmamıştır.
Kapsam notu: Türkiye CBS koridorları ve 6 km tampon/engel geometrileri sanal ve temsili senaryolardır. Gerçek zamanlı NOTAM, resmî yasaklı hava sahası veya onaylı operasyonel uçuş koridoru olarak doğrulanmış değildir; gerçek uçuş testi yapılmamıştır.

## Slayt 16 — Kapsam, Sınırlılıklar ve Dürüst Okuma

Sunumun sonuna doğru sınırlılıkları açıkça söylemek istiyorum, çünkü sonuçların doğru yorumlanması buna bağlı.
Soldaki kutuda modelin kapsamadıkları var. Gerçek uçuş yok. Altı serbestlik dereceli dinamik, aerodinamik sürükleme, türbülans ve zamana göre değişen gerçek rüzgâr bozuntusu, GPS ve sensör belirsizliği modele dahil değil. Ayrı bir deneyde yalnızca sabit veya irtifaya bağlı segment rüzgârı kullanan basit uçuş-süresi prototipi var. Engeller statik. Zaman parametrizasyonu yok; yani hız profili ve sert hız, ivme, jerk sınırları yok. İvme ve jerk terimleri yalnızca geometrik düzgünlük göstergeleri. Enerji de amaç fonksiyonunun parçası değil, ayrı bir basit modelle sonradan hesaplanıyor. Türkiye haritasındaki radar, yasak saha ve havalimanı engelleri resmi veri değil, temsili.
Sağdaki kutu sonuçların nasıl okunacağını söylüyor. PSO global optimumu garanti etmez; hibrit yaklaşım yerel bir iyileştirme. Otuz tohum bu ortam için keşifsel bir analiz; genelleme iddiam yok. Hibrit yöntem sadece PSO'dan ortalama 1,1 saniye yavaş ve ortalama 0,46 metre daha az açıklık bırakıyor. Web uygulamasındaki L-BFGS ile SciPy'ın L-BFGS-B'si aynı değil. Enerji farkı varsayımlara bağlı: hız, ivme ve köşe kesme payını değiştirince yüzde 15,6 ile 29,2 arasında değişiyor, ama hibrit hepsinde daha az enerji harcıyor.
Bu sınırlılıklar gelecek çalışmaları da belirliyor: kinodinamik kısıtlar, rüzgâr ve sensör belirsizliğiyle Monte Carlo, doğrulanmış hava sahası verisi, yazılım ve donanım döngülü test, ardından izinle kontrollü saha uçuşu.

## Slayt 17 — Özet ve Sonraki Adımlar

Sonuç olarak, bu çalışmada PSO ile oluşturulan taslak rota L-BFGS-B ile iyileştirilmiş ve incelenen simülasyon senaryosunda 3,3276 m minimum açıklık ile C² sürekli geometrik yörünge elde edilmiştir. Eşit 3,72 m payla 30 tohumda her iki yaklaşım da dört denemelik kurtarma ile %100 simülasyon başarısına ulaşırken hibrit rotalar ortalama 20,20 m (%11,6) daha kısa ve 4,2 kat daha tutarlıdır. Bu bulgular gerçek uçuş veya global optimum garantisi değildir; 71/71 birim testi yazılım doğrulamasını, fiziksel uçuş doğrulamasını değil, ifade eder.
Güncel Kod/tests paketi 71 test içerir. GitHub Actions matrisi Python 3.10, 3.11, 3.12 ve 3.13 sürümlerini kapsar. 30 seed ifadesi ayrı simülasyon örneklem boyutudur; birim test sayısıyla karıştırılmamalıdır.
Yeni eşleştirilmiş sonuç: hibrit işlem hattı ortalama 1,06 s daha uzundur; eşleştirilmiş t %95 aralığı [0,21; 1,91] s, bootstrap %95 aralığı [0,21; 1,79] s'dir; her iki aralık da sıfırın üzerindedir.

## Slayt 18 — Seçilmiş Kaynaklar ve Proje Deposu

Kaynakçanın en önemli kalemlerini bu slaytta topladım; tamamı raporun sonunda 39 kaynak olarak numaralı yer alıyor ve depoda Kaynaklar klasöründe kaynak durumu tablosuyla birlikte duruyor. Açık erişimli olanların PDF'lerini depoya ekledim; telif nedeniyle kitaplar ve ücretli dergi makalelerini ekleyemedim, onlar için bağlantı ve künye bilgisi var.
Dayandığım ana kaynaklar: Nocedal ve Wright'ın Numerical Optimization kitabı; KKT koşulları, Wolfe çizgi araması ve quasi-Newton yöntemlerinin kaynağı. Liu ve Nocedal'ın 1989 tarihli sınırlı bellekli BFGS makalesi. Kennedy ve Eberhart'ın PSO makalesi. Mellinger ve Kumar'ın kuadrotorlar için minimum snap yörünge üretimi çalışması, diferansiyel düzlük argümanım buna dayanıyor. CHOMP ve Zhou ve arkadaşlarının hızlı otonom uçuş için yörünge üretimi makalesi, gradyan tabanlı yörünge optimizasyonunun örnekleri. Çözücü için SciPy 1.0 makalesi.
Projenin tüm kodu, Colab defteri, CBS uygulaması, raporu ve bu sunumun kendisi GitHub deposunda herkese açık. Dinlediğiniz için teşekkür ederim, sorularınızı alabilirim.

## Slayt 19 — Yedek Slaytlar (Sorular İçin)

Ana sunum burada bitti. Bundan sonraki slaytlar yedek: soru gelirse ilgili slayda geçeceğim. İçinde literatür tablosu, bütün formüllerin değişkenleriyle açıklaması, B-spline ve hiperparametreler, güvenlik kapısı ve kurtarma mekanizması, PSO'nun sayılarla bir adımı, sekiz yöntemin karşılaştırması, otuz tohumlu istatistik, rüzgâr deneyi, yazılım mimarisi, Türkiye uygulaması ve donanım önerisi var. Önce sorularınızı alabilirim.

## Slayt 20 — Literatür Taraması ve Kaynak Yapısı

Literatür tarafında toplam 39 kaynak kullandım: 6 kitap, 22 dergi makalesi, 7 konferans bildirisi, 3 tez ve yalnızca 1 internet adresi. Yani internet adreslerinin oranı yüzde 2,6; dersin istediği yüzde yirminin çok altında. Kaynakların tamamını tek tek doğruladım ve rapordaki sıralama kaynakçayla aynı.
Literatür iki ekole ayrılıyor. Birincisi gradyan tabanlı yöntemler: CHOMP, Zhou ve arkadaşlarının hızlı uçuş için yörünge üretimi, Nocedal ve Wright'ın kitabındaki L-BFGS ve Wolfe teorisi. Bunlar hızlı ve düzgün sonuç veriyor ama başlangıç tahminine bağımlı. Rota doğrudan bir engelin içinden ya da yanlış tarafından başlarsa, gradyan sizi engel arkasındaki yerel minimuma hapsediyor.
İkinci ekol meta-sezgisel yöntemler: PSO, genetik algoritma ve benzerleri. Bunlar türev istemeden global arama yapıyor ama çıktıları köşeleri birleştiren doğru parçaları. Köşelerde teğet süreksiz, yani eğrilik teorik olarak sonsuz.
Önerdiğim hibrit mimari bu boşluğa oturuyor: önce PSO ile doğru tarafı seçiyorum, sonra gradyan yöntemiyle eğriyi düzeltiyorum. Çözücü olarak SciPy'ın L-BFGS-B'sini kullandım; bu da Virtanen ve arkadaşlarının 2020 tarihli makalesine dayanıyor. Kaynakçanın tamamı raporun sonunda ve sunumun son slaytında özet olarak var.

## Slayt 21 — Kinematik Büyüklükler ve Engel Mesafe Alanı

Şimdi matematiksel modele geçiyorum. Genel uçuş kinematiğinde konum p(t)'nin zamana göre birinci, ikinci ve üçüncü türevleri sırasıyla hız, ivme ve jerk'tür; eğrilik ise uzaydaki geometrik dönüş miktarını verir. Ancak bu projedeki B-spline optimizasyonu gerçek zaman t üzerinden değil, normalize eğri parametresi u∈[0,1] üzerinden yapılır. Kodda kullanılan V, A ve J terimleri bu parametreye göre türev tabanlı düzgünlük göstergeleridir; fiziksel hız/ivme/jerk veya sert uçuş limitleri değildir. Fiziksel dinamik yorum için ayrıca zaman-parametrizasyonu gerekir. Seed 42 sonuçlarında maksimum eğrilik 0,0209 m⁻¹, dönüş yarıçapı yaklaşık 47,8 metredir.
Neden ivme ve jerk önemli? Kuadrotorlar diferansiyel düz sistemler. Yani yalnızca konumu ve yönü zamanın pürüzsüz bir fonksiyonu olarak planlarsak, itki yönü ivmeden, açısal hız jerkten, motor momentleri de dördüncü türevden, yani snap'ten hesaplanabiliyor. Bu yüzden yörüngenin en az ikinci türeve kadar sürekli olması gerekiyor. Ancak şunu açıkça söyleyeyim: bu çalışmada ivme ve jerk, eğri parametresine bağlı düzgünlük göstergeleridir; gerçek zamanlı uçuş dinamiği doğrulanmış değildir.
Engel modeli: her engel merkezi, yarıçapı ve yüksekliği olan bir silindir. Bir noktanın silindire işaretli mesafesi, yatay düzlemdeki uzaklıktan yarıçapı çıkararak bulunuyor. Silindirin üstündeyse yükseklik farkı da hesaba katılıyor. Birden çok engel için en küçük mesafeyi alıyoruz. Bu fonksiyon min operatörü yüzünden her yerde türevlenebilir değil, parçalı türevlenebilir; kodda en yakın engelin aktif dalının alt gradyanını kullanıyorum.
Soft-plus cezası: mesafe güvenlik eşiğinin altına düştükçe ceza düzgün biçimde büyüyor, böylece L-BFGS-B'ye bir itme gradyanı veriyor. Eşik olarak 3,0 metreye 0,72 metre ekleyip 3,72 metre kullanıyorum, çünkü kübik B-spline kontrol noktaları arasında köşeleri biraz kesiyor. Bu payla sürekli eğri üzerinde 10 bin noktada 3 metre şartı sağlanıyor. Sağdaki kutuda her değişkenin anlamı var.

## Slayt 22 — Amaç Fonksiyonunun Dört Terimi ve Analitik Gradyan

Optimize ettiğimiz amaç fonksiyonu dört terimin toplamı. Karar değişkeni Q, yani 20 kontrol noktasının x, y, z koordinatları. İlk ve son nokta başlangıç ve hedefe sabit olduğu için gerçekte 18 nokta, yani 54 değişken optimize ediliyor.
Birinci terim uzunluk: eğri üzerindeki 150 örnek nokta arasındaki Öklid mesafelerinin toplamı. Rotayı kısaltır.
İkinci terim pürüzsüzlük: ivmenin ve jerkin kareleri, küçük ağırlıklarla, alfa a 0,015 ve alfa j 0,00022. Ani hızlanmaları ve sarsıntıyı azaltır.
Üçüncü terim engel cezası: soft-plus fonksiyonunun karesi, ağırlığı 28, keskinlik katsayısı 3,5. Rota güvenlik eşiğine yaklaştıkça ceza hızla artar.
Dördüncü terim eğrilik: kappa karesinin toplamı, ağırlığı 55. Keskin dönüşleri bastırır.
Asıl önemli kısım gradyan. Sonlu farklarla gradyan hesaplasaydık her adımda 54 değişken için 108 ek amaç değerlendirmesi gerekirdi. Bunun yerine kapalı formda yazdım. B-spline'ın baz matrisleri sabit olduğu için konum, hız, ivme ve jerk birer matris çarpımı. Uzunluk ve engel terimlerinin gradyanı örnek noktalarda hesaplanıp B matrisinin devriğiyle kontrol noktalarına geri taşınıyor. Pürüzsüzlük terimi ikinci ve üçüncü türev matrislerinin kuadratik formu. Eğrilik terimi için de çapraz çarpımın hız ve ivmeye göre türevleri çıkarılıyor.
Bu gradyanı test paketinde sonlu farklarla karşılaştırarak doğruladım; yani kodladığım türev, sayısal türevle uyuşuyor. L-BFGS-B'nin süper doğrusal yakınsaması ancak doğru gradyanla mümkün olduğu için bu doğrulama kritikti.

## Slayt 23 — Kübik B-Spline Parametrizasyonu

Gradyan optimizasyonunu doğrudan 150 örnek noktaya uygulamak yerine, rotayı kübik B-spline olarak temsil ediyorum. Bunun üç sebebi var.
Birincisi süreklilik. Kübik B-spline ikinci türeve kadar sürekli, yani C iki. PSO'nun köşeli çokgeninde eğrilik ve ivme köşelerde tanımsızdı; B-spline'da böyle bir sorun yok.
İkincisi değişken sayısı. Eğriyi 20 kontrol noktasıyla tanımlıyorum; ilk ve son nokta sabit olduğu için 54 serbest değişkenim var. Bu, L-BFGS-B için küçük ve rahat bir problem.
Üçüncüsü doğrusal yapı. Sabit düğüm vektörü için bütün örnek noktalardaki konum, hız, ivme ve jerk, kontrol noktaları matrisi Q ile önceden hesaplanmış B matrislerinin çarpımıyla bulunuyor. Bu yüzden analitik gradyan da temiz bir geri yayılıma dönüşüyor.
Ayrıca dışbükey zarf özelliği var: eğrinin herhangi bir parçası, ilgili dört kontrol noktasının oluşturduğu zarfın içinde kalıyor.
PSO'dan B-spline'a geçişte PSO'nun altı ara noktalı çokgenini eşit yay uzunluğuyla 20 noktaya örnekliyorum; bu başlangıç Q sıfır oluyor. Kutu kısıtları da kontrol noktalarına doğrudan konuyor: yatayda iki ile 98 metre, irtifada üç ile 48 metre. L-BFGS-B bu kutu kısıtlarını Cauchy noktası ve alt uzay minimizasyonuyla yerinde ele alıyor.

## Slayt 24 — Benzetim Senaryosu ve Hiperparametreler

Bu tabloda benzetimde kullandığım bütün ayarlar var; böylece sonuçlar tekrarlanabilir.
Ortam 100'e 100'e 50 metre, içinde yarıçapları 8 ile 11, yükseklikleri 35 ile 48 metre olan sekiz silindir. İHA beş, beş, sekiz noktasından başlıyor, 95, 95, 32 noktasına gidiyor. Güvenlik payı 3 metre; optimizasyon sırasında B-spline köşe kesme telafisiyle 3,72 metre hedefliyorum. İrtifa 3 ile 48 metre arasında.
PSO tarafında 60 parçacık, 120 iterasyon ve altı ara yol noktası var; yani her parçacık 18 boyutlu bir vektör. Toplam 7.200 amaç değerlendirmesi yapılıyor. Atalet ağırlığı 0,9'dan 0,4'e doğrusal azalıyor, bilişsel ve sosyal katsayılar 1,7. Başta geniş keşif, sonda ince arama yapsın diye.
B-spline tarafında kübik eğri, 20 kontrol noktası ve 150 örnek nokta; güvenlik doğrulamasında ise 10 bin noktaya çıkıyorum.
L-BFGS-B için en fazla 2000 iterasyon, fonksiyon değişimi toleransı 10 üzeri eksi 9, gradyan toleransı 10 üzeri eksi 5 ve bellek boyutu 10. Yani algoritma son 10 adımın bilgisini saklıyor.
Amaç ağırlıkları: engel 28, eğrilik 55, soft-plus keskinliği 3,5. Ayrıca güvenlik kapısı başarısız olursa devreye giren dört denemelik kurtarma mekanizması var; onu birazdan anlatacağım. Dikkat edilmesi gereken nokta: PSO global optimumu garanti etmez; burada sadece güvenli bir taslak koridor üretmek için kullanılıyor.

## Slayt 25 — Güvenlik Kabul Kapısı ve Otomatik Kurtarma

Optimizasyonun bitmesi rotanın güvenli olduğu anlamına gelmez; bu yüzden en sonda bir güvenlik kabul kapısı koydum.
Çalışma şöyle: Hibrit rota üretiliyor, sonra sürekli B-spline eğrisi 10 bin noktada örnekleniyor ve her noktanın en yakın engele uzaklığı hesaplanıyor. En küçük açıklık 3 metrenin altındaysa rota reddediliyor. Dikkat: optimizasyon sırasında 3,72 metre hedefliyorum ama kapı telafi payını içermeyen ham 3 metre şartını denetliyor; yani kapı kasıtlı olarak daha katı.
Reddedilirse otomatik kurtarma devreye giriyor. Her yeni denemede rastgele tohum 17 artıyor, parçacık sayısı 20 artıyor, yani 60, 80, 100, 120; engel ağırlığı da 28'den 56'ya, 112'ye, 224'e yükseliyor. En fazla dört deneme yapılıyor. Dört denemede de başarısız olursa, varsayılan ayarda program hata fırlatıyor; sessizce güvensiz rota vermiyor.
Otuz tohumlu deneyde bunun etkisi net: ilk denemede hibrit yöntem 17 tohumda, yani yüzde 56,67'sinde güvenli rota veriyor; sadece PSO 15 tohumda, yüzde 50. Kurtarma mekanizmasıyla ikisi de 30'da 30 başarıya ulaşıyor. Hibritte L-BFGS-B'nin tam yakınsama bildirdiği koşu sayısı 28; yani yüzde 90,00. Yani eşit güvenlik payı altında hibritin asıl üstünlüğü başarı oranı değil, rota kalitesi, bunu sonuç slaytlarında göstereceğim.

## Slayt 26 — PSO: Sayılarla Tek Bir Adım

Formülü gerçek sayılarla yapalım. Bu parçacığın bir noktası şu an y = 37,55 metrede, hızı eksi 0,45. Sürünün en iyi rotasında aynı nokta 26,35'te.
Atalet terimi 0,9 çarpı eksi 0,45, yani eksi 0,40. İlk turda parçacığın kendi rekoru bulunduğu yer olduğu için bilişsel terim sıfır. Sosyal terim eksi 5,31: sürünün en iyisi aşağıda olduğu için parçacığı aşağı çekiyor.
Üçünü topluyoruz, yeni hız eksi 5,71. Nokta 37,55'ten 31,84'e iniyor, yani en iyi rotaya yaklaşmış oluyor.

## Slayt 27 — Tüm Optimizasyon Yöntemleri (seed = 42)

Burada sekiz yöntemi aynı sahada, aynı amaç fonksiyonu ve aynı güvenlik kapısıyla karşılaştırıyorum. Bunların hepsi kodda mevcut; ikisi meta-sezgisel, biri tek başına gradyan, beşi hibrit.
İlk satır, yalnızca gradyan tabanlı L-BFGS-B. Düz çizgiden başladığı için engelin içine giriyor: minimum açıklık eksi 0,576 metre. Yani çarpışma.
İkinci ve üçüncü satır PSO ve genetik algoritma. İkisi de güvenli, 3,02 ve 3,09 metre. Ama çıktıları parçalı doğrusal olduğundan en keskin dönüşleri 41 ve 22 derece.
Sonra PSO'yu farklı gradyan çözücüleriyle birleştirdiğim hibritler. Armijo geri izlemeli gradyan inişi ve Nesterov hızlandırmalı gradyan, rotayı düzgün yapıyor, dönüş yaklaşık bir derece, ama güvenlik payı 2,2 ve 2,4 metrede kalıyor; 3 metre şartını sağlayamıyor. Adam 3,03 ile sınırda geçiyor. Bu çözücüler az iterasyonla, birinci mertebe bilgiyle çalıştığı için engel cezasının dik vadisinde yeterince ilerleyemiyor.
PSO artı L-BFGS-B hibriti ise 151,26 metre uzunluk, 3,33 metre açıklık, 1,04 derece maksimum dönüş ve 0,021 eğrilikle hem güvenli hem düzgün. Yani yarı-Newton eğrilik bilgisi burada gerçekten fark yaratıyor; ders konusuyla doğrudan bağlantı da bu. Genetik algoritma artı L-BFGS-B de aynı sonuca ulaşıyor; başlangıç koridoru için PSO'nun seçimi zorunlu değil, ama iki aşamalı yapı şart.

## Slayt 28 — 30 Tohumda Eşleştirilmiş Karşılaştırma

Tek bir tohumun sonucuna güvenmek yanıltıcı olabilir. Bu yüzden aynı ortamda 30 farklı rastgele tohumla hem hibrit yöntemi hem de sadece PSO'yu çalıştırdım ve sonuçları tohum tohum eşleştirerek karşılaştırdım.
Rota uzunluğunda ortalama fark eksi 20,20 metre: sadece PSO ortalaması 173,66, hibrit 153,46 metre; yani yaklaşık yüzde 11,6 kısalma. Eşleştirilmiş t-testine göre yüzde 95 güven aralığı eksi 28,54 ile eksi 11,86 arasında; 30 bin yeniden örneklemeli bootstrap da eksi 28,64 ile eksi 12,99 aralığını veriyor. İki aralık da sıfırı içermiyor.
Maliyeti de dürüstçe söyleyeyim: Hibrit toplam sürede ortalama 1,06 saniye daha yavaş; çünkü ikinci aşama ek iş. Ayrıca minimum açıklıkta hibrit ortalama 0,46 metre daha az pay bırakıyor, yani PSO daha temkinli geçiyor; ama her iki yöntemde de bütün rotalar 3 metre şartını sağlıyor.
Burada kapsam sınırını vurgulamak istiyorum: 30 tohum yalnızca bu benzetim ortamı için bir keşifsel analiz. Gerçek uçuşta aynı sonucun çıkacağını göstermez. Analiz betiği depoda var, çalıştırılınca aynı sayıları birebir üretiyor; bunu CI'da otomatik denetliyorum.

## Slayt 29 — Rüzgârı Amaç Fonksiyonuna Katmak

Bu yedek slayt, hocanın sorabileceği bir soruya cevap: rüzgârı sadece sonradan değerlendirmek yerine optimizasyonun içine katarsak ne olur?
Yaptığım şey şu: amaç fonksiyonundaki uzunluk terimini, rüzgârlı uçuş süresiyle değiştirdim. Hava hızı 10 m/s sabit, rüzgâr her rota parçasında sabit kabul ediliyor; istersek büyüklüğünü irtifaya göre değiştirebiliyoruz. q, rüzgâr ile parça yer değiştirmesinin iç çarpımı; K ise (hava hızı eksi rüzgâr hızı) çarpı (hava hızı artı rüzgâr hızı). S de q'nun karesi ile K çarpı parça uzunluğunun karesinin toplamının karekökü. Süreyi hesaplarken q'nun işaretine göre iki cebirsel olarak eşdeğer formdan seçiyorum: q pozitif veya sıfırken parça uzunluğunun karesini S artı q'ya bölüyorum; q negatifken S eksi q'yu K'ya bölüyorum. Bu seçim, hem kuyruk hem karşı rüzgârında birbirine çok yakın sayıların çıkarılmasından kaynaklanan sayısal hassasiyet kaybını önlüyor. Rüzgâr sıfırsa süre, parça uzunluğunun hava hızına bölünmesine indirgeniyor; hava hızıyla çarpıldığında amaç fonksiyonundaki eski uzunluk terimi elde ediliyor. Gradyanı kapalı formda türettim ve sonlu farklarla doğruladım; bu doğrulama birim testlerinde de var.
Deneyde aynı PSO taslağından iki hibrit rota ürettim: rüzgârsız olan A ve rüzgârı bilen B. İkisini de aynı rüzgârda değerlendirdim. Altı rüzgâr koşulu ve 30 tohum var. Sonuç dürüst bir şekilde sönük: B'nin kazancı sabit rüzgârda binde birler düzeyinde, yükseklikle artan karşı rüzgârda ise en fazla yüzde 0,22. Sebebi basit: başlangıç ve hedef sabit olduğu için düzgün bir rüzgârda en hızlı rota zaten düz çizgiye çok yakın, engelleri hangi yandan geçeceğimizi de rüzgâr değil engel yerleşimi belirliyor.
Yani bunu bir üstünlük olarak sunmuyorum; yöntemin rüzgârı amaç fonksiyonuna katabildiğini ve güvenliği bozmadığını gösteren bir genişletme olarak sunuyorum. Gerçek meteorolojik rüzgâr verisi, türbülans ve zamanla değişen rüzgâr modelde yok; kullanılan şey kontrollü, basitleştirilmiş bir segment modeli.

## Slayt 30 — L-BFGS-B İterasyon Bütçesi

Bu yedek slayt, hibritin neden PSO'dan yaklaşık bir buçuk saniye uzun sürdüğü sorusuna cevap veriyor.
Akla ilk gelen çözüm L-BFGS-B'nin iterasyon sayısını kısmak. Bunu denedim: aynı PSO taslağını beş, on, yirmi, kırk, seksen ve iki bin iterasyon sınırıyla rafine ettim, otuz tohum üzerinde.
Sonuç: PSO taslağı ortalama 2,40 saniye sürüyor, L-BFGS-B ise tam bütçeyle bile yalnızca 0,86 saniye. İterasyonu kısınca süre sadece saniyenin onda birleri kadar azalıyor, ama rota belirgin biçimde uzuyor: seksen iterasyonda ortalama 167,50 metre, tam bütçede 152,87 metre. Güvenlik payı da bozuluyor; kısa bütçelerde rota hâlâ taslağa yakın ve engel cezası tam çalışmamış oluyor.
Dolayısıyla ek sürenin kaynağı L-BFGS-B değil. Asıl neden, ilk denemede güvenlik kapısını geçemeyen tohumlarda çalışan PSO yeniden deneme yani kurtarma döngüsü; her yeniden denemede yeni bir PSO koşuyor. Bu yüzden varsayılan ayarları değiştirmedim ve bunu olumsuz bir sonuç olarak raporluyorum.

## Slayt 31 — Yazılım Yapısı, Testler ve Tekrarlanabilirlik

Yazılım tarafını kısaca anlatayım, çünkü sonuçların güvenilirliği buna dayanıyor.
Çekirdek tek bir Python modülü, yaklaşık 1100 satır: engel mesafe alanı ve gradyanı, PSO, genetik algoritma, B-spline matrisleri, dört terimli amaç fonksiyonu ve analitik gradyanı, L-BFGS-B, bunun yanında sıfırdan yazdığım L-BFGS, Armijo, Nesterov ve Adam çözücüleri, güvenlik kapısı ve hibrit akış. Her fonksiyonun başında görevini anlatan Türkçe açıklamalar var; Colab defterinde de aynı yorumlar bulunuyor.
Bunun yanında enerji modeli, USGS gerçek arazi deneyi ve deneylerin kendisi ayrı dosyalarda. Deneyler sonuçları JSON ve CSV olarak Kod results klasörüne yazıyor; rapor ve sunumdaki tüm sayılar bu dosyalardan geliyor. Rapordaki bir sayının sonuç dosyasından farklı olup olmadığını denetleyen otomatik bir betik de yazdım; ilk çalıştırmada üç tutarsızlık yakaladı ve düzelttim.
Kalite güvencesi için 71 birim testi var. Bunlar analitik gradyanı sonlu farklarla doğruluyor, güvenlik kapısı ve kurtarma mantığını, L-BFGS-B yakınsama bilgilerini, enerji modelinin uç durumlarını ve CBS uygulamasının çözücü ve etiketlerini denetliyor. GitHub Actions bunları Python 3.10'dan 3.13'e dört sürümde her değişiklikte çalıştırıyor.
Tekrarlanabilirlik için sabit tohum, yani 42 kullanıyorum; iterasyon_goster betiği de rapordaki iterasyon örneklerini yeniden üretiyor.

## Slayt 32 — Türkiye CBS Simülasyon Uygulaması

Teorik modeli gerçek coğrafya üzerinde denemek için tarayıcıda çalışan bir CBS uygulaması geliştirdim. Tek bir HTML dosyası; Leaflet haritası, üç boyutlu uçuş penceresi ve çözücüler tamamen istemci tarafında çalışıyor.
Uygulamada sekiz harita katmanı var, ülke sınırları geojson'dan geliyor. Engeller dört kategoride: dağ ve yüksek arazi, radar veya yasak saha, havalimanı çevresi ve kule. Toplam 184 temel engel var. Önemli bir not: Radar, yasak saha ve havalimanı engelleri gerçek NOTAM ya da resmi hava sahası verisi değil; simülasyon amaçlı temsili engeller. FIR etiketleri de ülke poligonlarına verilmiş temsili adlar.
Gerçek veri kullanan kısım arazi yüksekliği: Open-Meteo yükseklik servisinden aktif koridor boyunca 64 noktalık bir ızgara taranıyor ve 1500 metreyi aşan zirveler engel oluyor. Uygulama kullanıcıya şunları sunuyor: bir ülkeye tıklayınca o ülkenin sınırları içindeki en uzun geçerli rotayı üretiyor, sağ tıkla engel ekleniyor, iki tıkla serbest rota çiziliyor.
Çözücü olarak PSO ya da genetik algoritma ve ardından, projeyle uyumlu olması için, web için yazdığım sınırlı bellekli L-BFGS var. Bu iki döngülü özyineleme ve Armijo geri izleme kullanıyor. SciPy'ın L-BFGS-B'siyle birebir aynı değil, bunu raporda da açıkça belirttim. Karşılaştırma için Barzilai-Borwein momentum seçeneği de duruyor.
Mühendislik tarafında tekrarlanabilirlik için Mulberry32 üreteci ve sabit tohum, hız için koridor çevresinde AABB ön eleme, kararlılık için Haversine mesafe ve enlem düzeltmeli projeksiyon kullandım. Sonuçlar: beş Türkiye koridoru ve kısa, kıtalararası ve tarih değiştirme çizgisi senaryolarıyla toplam sekiz senaryoda sayısal hata yok; engelli yedi senaryonun tamamı 6 kilometre güvenlik şartını sağlıyor.

## Slayt 33 — Gerçek İHA Entegrasyon Mimarisi

Dersin istediği uygulama kısmında donanım boyutu da yer alıyor. Burada önerdiğim mimari, gerçek bir kuadrotor için standart iki katmanlı yapı: bir eşlik bilgisayarı ve bir uçuş kontrolcüsü.
Algılama için stereo derinlik kamerası ya da 3 boyutlu LiDAR, 30 ile 60 Hz'de nokta bulutu veriyor. Eşlik bilgisayarı olarak NVIDIA Jetson Orin Nano üzerinde ROS 2 düğümleri çalışıyor: nokta bulutundan yerel uzaklık alanı üretiyor ve PSO artı L-BFGS-B planlayıcısını çalıştırıyor; gerçek zamanlı için C++ ve NLopt öneriyorum. Uçuş kontrolcüsü Pixhawk 6X üzerinde PX4: durum kestirimini EKF2 yapıyor ve yüz hertzlik kaskad kontrolcüsüyle yörüngeyi takip ediyor. İkisi arasında uXRCE-DDS ya da MAVLink 2 üzerinden konum, hız ve ivme set noktaları gidiyor. İtki için fırçasız motorlar ve DShot hız kontrolcüleri var.
Planlama döngüsü iki seviyeli. Görev başında PSO ve L-BFGS-B tüm rotayı üretiyor. Uçuşta yeni bir engel çıkarsa, yalnızca önümüzdeki 10-15 metrelik kayan ufukta B-spline kontrol noktaları yeniden optimize ediliyor; hedef yeniden planlama süresi 15 ile 30 milisaniye.
Burada dürüst olmam gereken şey şu: Bu bir tasarım önerisi. Donanımda uçuş testi yapmadım ve 15-30 milisaniyelik hedefi ölçmedim. Python prototipim tüm hattı yaklaşık 3,6 saniyede çalıştırıyor; C++ ve WebAssembly ile hızlandırma gelecek çalışma olarak planlı.

---
Ana sunum (1–18) yaklaşık 1816 kelime (≈ 13 dk); yedek slaytlar yalnızca soru gelirse kullanılır.
