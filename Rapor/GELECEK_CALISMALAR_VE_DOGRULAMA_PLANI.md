# Sınırlılıklar ve Gelecek Çalışmalar

**Proje:** 3B İHA Hibrit Rota Planlama  
**Durum:** Simülasyon kapsamı, doğrulama sınırları ve önerilen yol haritası

## Mevcut coğrafi çalışmalar

- USGS Jacksboro (Tennessee) DEM gerçek topoğrafik yükseklik verisi sağlar; bu veri üzerinde rota üretimi, arazi açıklığı kontrolü ve 30 seed karşılaştırması bilgisayar simülasyonudur.
- Türkiye CBS demosundaki Kocaeli–Ankara, İstanbul–Bursa, Ankara–Konya, İzmir–Antalya ve Erzurum–Trabzon koridorları sanal/temsili senaryolardır.
- 6 km güvenlik tamponları ve engel geometrileri resmî NOTAM, güncel yasaklı hava sahası veya onaylı operasyonel koridor olarak doğrulanmış değildir.
- Çalışma gerçek uçuş, izin veya uçuş emniyeti sertifikasyonu iddiasında bulunmaz.

## Sayısal sonuçların kapsamı

Aynı 30 seed için PSO + güvenlik kurtarması ve Hibrit (PSO + L-BFGS-B + kurtarma) sonuçları eşleştirilmiştir. Hibrit rota uzunluğu farkı ortalama −21,06 m; %95 paired-bootstrap aralığı −29,08 ile −14,30 m'dir. Toplam işlem süresi farkı +0,73 s olup %95 bootstrap aralığı −0,61 ile +1,99 s sıfırı içerir. Hibrit minimum açıklığı ortalama 0,47 m daha düşüktür; iki yöntem de 30/30 denemede 3 m eşiğini sağlamıştır. Hibrit L-BFGS-B yakınsaması 28/30 (%93,33) olmuştur. Sonuçlar keşifsel simülasyon karşılaştırmasıdır.

## Gelecek çalışma öncelikleri

1. **Kinodinamik model:** Zaman parametreleştirme, hız/ivme/jerk sınırları, minimum dönüş yarıçapı ve araç dinamiği/6-DoF kısıtları.
2. **Belirsizlik ve dayanıklılık:** Rüzgâr, GPS/sensör hatası ve dinamik engeller altında daha geniş çoklu tohumlu Monte Carlo analizleri.
3. **Hava sahası doğrulaması:** Güncel/resmî hava sahası, NOTAM, geofence ve yasaklı alan veri kaynaklarının izlenebilir şekilde eklenmesi.
4. **Enerji modeli:** Motor-pervane performans haritası, aerodinamik sürükleme, rüzgâr ve batarya modeli; mümkün olduğunda kalibre edilmiş ölçümler.
5. **Donanım doğrulaması:** Önce Software-in-the-loop, sonra Hardware-in-the-loop ve yalnızca gerekli izinlerle kontrollü saha uçuş testi.
6. **İstatistik:** Daha geniş seed ve harita kümesi; eşleştirilmiş Wilcoxon testi, bootstrap duyarlılık analizi ve etki büyüklüğü raporu.

## Teslim öncesi açık bibliyografik işler

- [27] Pullu tezinin Balıkesir Üniversitesi açık arşiv kaydı ve tez kapağı doğrudan doğrulanmalı.
- [28] Xu tezinin PDF kapak yılı, UNSW akademik profilindeki 2026 Master tezi kaydıyla eşleştirilmeli.
- [29] Hohmann ve arkadaşlarının 2022 IEEE CEC bildirisi DOI ile kullanılmalı.
