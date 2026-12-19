# Proje Konusu ve Özeti

## Proje başlığı

İnsansız Hava Araçları için Meta-Sezgisel ve Gradyan Tabanlı Hibrit Optimizasyon ile 3 Boyutlu Rota Planlama

## Proje konusu

Bu çalışmada, insansız hava araçlarının (İHA) engellerle dolu üç boyutlu ortamlarda güvenli ve geometrik açıdan düzgün rotalar oluşturabilmesi amacıyla meta-sezgisel ve gradyan tabanlı optimizasyon yöntemlerini birleştiren hibrit bir rota planlama modeli geliştirilmektedir.

Yalnızca gradyan tabanlı optimizasyon yöntemleri, karmaşık engel ortamlarında başlangıç çözümüne bağlı olarak yerel minimumlarda kalabilir veya istenmeyen rota çözümleri üretebilir. Diğer taraftan, yalnızca Parçacık Sürü Optimizasyonu (PSO) gibi meta-sezgisel yöntemlerle elde edilen parçalı doğrusal rotalar keskin dönüşler ve yüksek eğrilik değerleri içerebilir.

Bu sorunları azaltmak amacıyla önerilen hibrit yaklaşım iki aşamadan oluşmaktadır. İlk aşamada PSO kullanılarak başlangıç ve hedef noktaları arasında engelleri dikkate alan bir küresel arama taslağı oluşturulur. Genetik Algoritma (GA), alternatif bir meta-sezgisel yöntem olarak karşılaştırmalı değerlendirmeye dâhil edilir. İkinci aşamada PSO taslağı kübik B-spline eğrileriyle temsil edilir ve analitik gradyan hesabına dayalı L-BFGS-B algoritması kullanılarak iyileştirilir. Bu aşamada rota uzunluğu, pürüzsüzlük, engel cezası ve eğrilik bileşenleri birlikte değerlendirilir.

Optimizasyon sonunda elde edilen rota, optimizasyonun kendi sonucuna tek başına güvenilmeden ayrıca güvenlik kontrolünden geçirilir. Kontrol kapsamında yoğun örnekleme ve adaptif alt örnekleme kullanılarak engellere minimum 3 metre açıklık şartı denetlenir. Yöntemlerin performansı rota uzunluğu, minimum engel açıklığı, dönüş açısı, eğrilik, jerk ve işlem süresi gibi ölçütlerle karşılaştırılır.

Ayrıca, farklı rotaların tahmini enerji gereksinimlerini karşılaştırmak amacıyla uçuş süresi, irtifa kazanımı ve hızlanma maliyetlerini içeren basitleştirilmiş bir enerji modeli kullanılır. Bu model, enerji tüketimini ana optimizasyon fonksiyonunda doğrudan minimize etmez; rüzgâr, aerodinamik sürükleme ve gerçek batarya davranışını da modellemez. Dolayısıyla çalışma, aerodinamik açıdan global optimum veya gerçek uçuşta doğrulanmış enerji tasarrufu iddiasında bulunmaz.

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

## Web demosu ile ana deney uygulamasının farkı

Depodaki tarayıcı tabanlı CBS demo uygulaması, etkileşimli harita ve hızlı görselleştirme amacıyla geliştirilmiş ayrı bir uygulamadır. Bu uygulamanın ikinci aşamasında varsayılan olarak sınırlı bellekli L-BFGS (iki döngülü özyineleme + Armijo geri izleme) çalışır; karşılaştırma için Barzilai–Borwein (BB) adım boyu ve momentum kullanan hafif bir yerel iyileştirme seçeneği de vardır. Ana araştırma deneylerinde ve Colab defterinde ise SciPy `L-BFGS-B` kullanılır. Bu nedenle web demosundaki sonuçlar (BB ve web L-BFGS), ana Python/Colab uygulamasındaki L-BFGS-B deneyleriyle aynı algoritmanın sonuçları olarak raporlanmamalıdır.

## Çalışmanın amacı

Çalışmanın temel amacı, meta-sezgisel küresel arama ile analitik gradyan tabanlı yerel iyileştirmeyi bir araya getirerek güvenlik koşullarını sağlayan, geometrik açıdan daha düzgün üç boyutlu İHA rotaları üretmek ve bu yaklaşımın performansını alternatif optimizasyon yöntemleriyle karşılaştırmalı olarak incelemektir.

## Yöntem özeti

1. **Küresel arama:** PSO ile engelleri dikkate alan başlangıç rota taslağı oluşturulur.
2. **Eğri temsili:** Taslak rota kübik B-spline kontrol noktalarıyla temsil edilir.
3. **Yerel iyileştirme:** Analitik gradyan ve L-BFGS-B ile rota uzunluğu, pürüzsüzlük, engel cezası ve eğrilik birlikte iyileştirilir.
4. **Güvenlik doğrulaması:** Yoğun ve adaptif örnekleme ile minimum 3 metre engel açıklığı şartı ayrıca denetlenir.
5. **Karşılaştırmalı değerlendirme:** PSO, GA, farklı gradyan çözücüleri ve hibrit yöntemler; geometrik metrikler, işlem süresi ve tahmini enerji modeli üzerinden kıyaslanır.

## Kapsam ve yorumlama sınırları

- PSO bir meta-sezgisel küresel arama yöntemidir; matematiksel anlamda global optimum garantisi vermez.
- L-BFGS-B, verilen başlangıç taslağını iyileştiren gradyan tabanlı yerel bir çözücüdür; global optimum garantisi vermez.
- Enerji hesabı karşılaştırmalı ve basitleştirilmiş bir tahmindir; ana rota optimizasyon amaç fonksiyonuna doğrudan enerji terimi eklenmiş değildir.
- Çalışmadaki sonuçlar bilgisayar simülasyonuna aittir. Gerçek uçuş, gerçek meteorolojik rüzgâr ölçümleri, türbülans ve zamana göre değişen rüzgâr bozuntuları, sensör/GPS gürültüsü, dinamik engeller ve aerodinamik doğrulama kapsam dışındadır.
- Ayrı bir deneysel amaç fonksiyonu sabit veya irtifaya bağlı segment rüzgârıyla uçuş süresini hesaba katabilir; bu prototip gerçek hava tahmini, türbülans veya 6-DoF aerodinamik model değildir.


## Coğrafi senaryoların kapsamı

USGS Jacksboro (Tennessee) DEM gerçek topoğrafik yükseklik verisi sağlar; bu veri üzerinde rota üretimi, arazi açıklığı kontrolü ve 30 seed karşılaştırması bilgisayar simülasyonudur. Türkiye CBS demosundaki Kocaeli–Ankara, İstanbul–Bursa, Ankara–Konya, İzmir–Antalya ve Erzurum–Trabzon gibi koridorlar sanal/temsili senaryolardır. 6 km tamponlar ve engel geometrileri güncel NOTAM, resmî yasaklı hava sahası veya onaylı uçuş koridoru olarak doğrulanmış değildir. Çalışma gerçek İHA uçuş testi, operasyonel uçuş izni veya uçuş emniyeti sertifikasyonu iddiasında bulunmaz.

## 30 tohumlu eşleştirilmiş istatistiksel değerlendirme
Aynı 30 seed üzerinden PSO + güvenlik kurtarması ile Hibrit (PSO + L-BFGS-B + kurtarma) yöntemleri eşleştirilmiştir. Her iki yöntemin küresel PSO arama aşamasında aynı 3,72 m optimizasyon güvenlik hedefi kullanılmış; nihai kabul kapısında iki yöntem de en az 3,0 m açıklık şartına tabi tutulmuştur. Hibrit rota uzunluğu farkı (hibrit − PSO + kurtarma) **-20,20 m**; %95 eşleştirilmiş t güven aralığı **[-28,54; -11,86] m**, 30.000 tekrarlı eşleştirilmiş bootstrap %95 aralığı **[-28,64; -12,99] m** olarak hesaplanmıştır. Toplam işlem süresi farkı **0,80 s**; eşleştirilmiş t güven aralığı **[0,08; 1,51] s**, 30.000 tekrarlı bootstrap %95 aralığı **[0,09; 1,42] s** olarak hesaplanmıştır. Her iki %95 güven aralığı da sıfırın üzerindedir; bu 30 eşleştirilmiş denemede hibrit işlem hattı daha uzun sürmüştür. Hibrit minimum açıklık farkı **-0,46 m** olup bootstrap %95 aralığı **[-0,60; -0,34] m**'dir. PSO + kurtarma güvenlik başarısı 30/30, hibrit başarı 30/30; L-BFGS-B yakınsaması 27/30 olmuştur. Sonuçlar yalnızca mevcut 30 simülasyon seed'i için keşifsel karşılaştırmadır.

## Sınırlılıklar ve gelecek çalışmalar

Mevcut modelde gerçek araç dinamiği/6-DoF uçuş kontrolü, aerodinamik sürükleme, türbülans ve gerçek/zamana göre değişen rüzgâr bozuntusu, GPS/sensör belirsizliği, dinamik engeller ve donanım uçuşu yer almaz. Ayrı rüzgâr farkındalıklı süre deneyi yalnızca sabit veya irtifaya bağlı segment rüzgârını ele alan basitleştirilmiş kinematik bir prototiptir. Gelecek çalışmalar zaman parametreleştirme ve hız/ivme/jerk/minimum dönüş yarıçapı kısıtları içeren kinodinamik model, rüzgâr ve sensör belirsizliği altında Monte Carlo deneyleri, doğrulanmış resmî hava sahası verileri, SIL/HIL ve izinli saha testlerine odaklanmalıdır.
