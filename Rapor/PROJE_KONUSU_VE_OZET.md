# Proje Konusu ve Özeti

## Proje başlığı

İnsansız Hava Araçları için Meta-Sezgisel ve Gradyan Tabanlı Hibrit Optimizasyon ile 3 Boyutlu Rota Planlama

## Proje konusu

Bu çalışmada, insansız hava araçlarının (İHA) engellerle dolu üç boyutlu ortamlarda güvenli ve geometrik açıdan düzgün rotalar oluşturabilmesi amacıyla meta-sezgisel ve gradyan tabanlı optimizasyon yöntemlerini birleştiren hibrit bir rota planlama modeli geliştirilmektedir.

Yalnızca gradyan tabanlı optimizasyon yöntemleri, karmaşık engel ortamlarında başlangıç çözümüne bağlı olarak yerel minimumlarda kalabilir veya istenmeyen rota çözümleri üretebilir. Diğer taraftan, yalnızca Parçacık Sürü Optimizasyonu (PSO) gibi meta-sezgisel yöntemlerle elde edilen parçalı doğrusal rotalar keskin dönüşler ve yüksek eğrilik değerleri içerebilir.

Bu sorunları azaltmak amacıyla önerilen hibrit yaklaşım iki aşamadan oluşmaktadır. İlk aşamada PSO kullanılarak başlangıç ve hedef noktaları arasında engelleri dikkate alan bir küresel arama taslağı oluşturulur. Genetik Algoritma (GA), alternatif bir meta-sezgisel yöntem olarak karşılaştırmalı değerlendirmeye dâhil edilir. İkinci aşamada PSO taslağı kübik B-spline eğrileriyle temsil edilir ve analitik gradyan hesabına dayalı L-BFGS-B algoritması kullanılarak iyileştirilir. Bu aşamada rota uzunluğu, pürüzsüzlük, engel cezası ve eğrilik bileşenleri birlikte değerlendirilir.

Optimizasyon sonunda elde edilen rota, optimizasyonun kendi sonucuna tek başına güvenilmeden ayrıca güvenlik kontrolünden geçirilir. Kontrol kapsamında yoğun örnekleme ve adaptif alt örnekleme kullanılarak engellere minimum 3 metre açıklık şartı denetlenir. Yöntemlerin performansı rota uzunluğu, minimum engel açıklığı, dönüş açısı, eğrilik, jerk ve işlem süresi gibi ölçütlerle karşılaştırılır.

Ayrıca, farklı rotaların tahmini enerji gereksinimlerini karşılaştırmak amacıyla uçuş süresi, irtifa kazanımı ve hızlanma maliyetlerini içeren basitleştirilmiş bir enerji modeli kullanılır. Bu model, enerji tüketimini ana optimizasyon fonksiyonunda doğrudan minimize etmez; rüzgâr, aerodinamik sürükleme ve gerçek batarya davranışını da modellemez. Dolayısıyla çalışma, aerodinamik açıdan global optimum veya gerçek uçuşta doğrulanmış enerji tasarrufu iddiasında bulunmaz.

## Web demosu ile ana deney uygulamasının farkı

Depodaki tarayıcı tabanlı CBS demo uygulaması, etkileşimli harita ve hızlı görselleştirme amacıyla geliştirilmiş ayrı bir uygulamadır. Bu uygulamanın ikinci aşamasında Barzilai–Borwein (BB) adım boyu ve momentum kullanan hafif bir yerel iyileştirme yaklaşımı çalışır. Ana araştırma deneylerinde ve Colab defterinde ise SciPy `L-BFGS-B` kullanılır. Bu nedenle web demosundaki BB sonuçları, ana Python/Colab uygulamasındaki L-BFGS-B deneyleriyle aynı algoritmanın sonuçları olarak raporlanmamalıdır.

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
- Çalışmadaki sonuçlar bilgisayar simülasyonuna aittir. Gerçek uçuş, rüzgâr, sensör/GPS gürültüsü, dinamik engeller ve aerodinamik doğrulama kapsam dışındadır.
