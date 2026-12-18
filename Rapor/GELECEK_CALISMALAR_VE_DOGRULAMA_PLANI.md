# Sınırlılıklar ve Gelecek Çalışmalar

**Proje:** 3B İHA Hibrit Rota Planlama  
**Durum:** Simülasyon kapsamı, doğrulama sınırları ve önerilen yol haritası

## Mevcut coğrafi çalışmalar

- USGS Jacksboro (Tennessee) DEM gerçek topoğrafik yükseklik verisi sağlar; bu veri üzerinde rota üretimi, arazi açıklığı kontrolü ve 30 seed karşılaştırması bilgisayar simülasyonudur.
- Türkiye CBS demosundaki Kocaeli–Ankara, İstanbul–Bursa, Ankara–Konya, İzmir–Antalya ve Erzurum–Trabzon koridorları sanal/temsili senaryolardır.
- 6 km güvenlik tamponları ve engel geometrileri resmî NOTAM, güncel yasaklı hava sahası veya onaylı operasyonel koridor olarak doğrulanmış değildir.
- Çalışma gerçek uçuş, izin veya uçuş emniyeti sertifikasyonu iddiasında bulunmaz.

## Sayısal sonuçların kapsamı
Aynı 30 seed üzerinden PSO + güvenlik kurtarması ile Hibrit (PSO + L-BFGS-B + kurtarma) yöntemleri eşleştirilmiştir. Her iki yöntemin küresel PSO arama aşamasında aynı 3,72 m optimizasyon güvenlik hedefi kullanılmış; nihai kabul kapısında iki yöntem de en az 3,0 m açıklık şartına tabi tutulmuştur. Hibrit rota uzunluğu farkı (hibrit − PSO + kurtarma) **-20,11 m**; %95 eşleştirilmiş t güven aralığı **[-28,46; -11,75] m**, 30.000 tekrarlı eşleştirilmiş bootstrap %95 aralığı **[-28,54; -12,89] m** olarak hesaplanmıştır. Toplam işlem süresi farkı **1,41 s**; eşleştirilmiş t güven aralığı **[0,25; 2,56] s**, 30.000 tekrarlı bootstrap %95 aralığı **[0,25; 2,41] s** olarak hesaplanmıştır. Her iki %95 güven aralığı da sıfırın üzerindedir; bu 30 eşleştirilmiş denemede hibrit işlem hattı daha uzun sürmüştür. Hibrit minimum açıklık farkı **-0,46 m** olup bootstrap %95 aralığı **[-0,60; -0,34] m**'dir. PSO + kurtarma güvenlik başarısı 30/30, hibrit başarı 30/30; L-BFGS-B yakınsaması 28/30 olmuştur. Sonuçlar yalnızca mevcut 30 simülasyon seed'i için keşifsel karşılaştırmadır.

## Gelecek çalışma öncelikleri

1. **Kinodinamik model:** Zaman parametreleştirme, hız/ivme/jerk sınırları, minimum dönüş yarıçapı ve araç dinamiği/6-DoF kısıtları.
2. **Belirsizlik ve dayanıklılık:** Rüzgâr, GPS/sensör hatası ve dinamik engeller altında daha geniş çoklu tohumlu Monte Carlo analizleri.
3. **Hava sahası doğrulaması:** Güncel/resmî hava sahası, NOTAM, geofence ve yasaklı alan veri kaynaklarının izlenebilir şekilde eklenmesi.
4. **Enerji modeli:** Motor-pervane performans haritası, aerodinamik sürükleme, rüzgâr ve batarya modeli; mümkün olduğunda kalibre edilmiş ölçümler.
5. **Donanım doğrulaması:** Önce Software-in-the-loop, sonra Hardware-in-the-loop ve yalnızca gerekli izinlerle kontrollü saha uçuş testi.
6. **İstatistik:** Daha geniş seed ve harita kümesi; eşleştirilmiş Wilcoxon testi, bootstrap duyarlılık analizi ve etki büyüklüğü raporu.

## Bibliyografik durum

- [27] Pullu (2023): yazar, başlık, tez türü ve yıl Balıkesir Üniversitesi resmî akademik profilinden bibliyografik olarak doğrulanmıştır; tam metin PDF depoda değildir.
- [28] Xu (2026): UNSW resmî öğrenci/tez sayfası ve depodaki PDF kapağı başlık, yazar, derece ve yılı doğrulamaktadır; kapakta 25 Ekim 2026 teslim tarihi yer alır.
- [29] Hohmann ve arkadaşları (2022): IEEE CEC bildirisi DOI 10.1109/CEC55065.2022.9870265 ile kaynaklandırılmalıdır.
