# Sınırlılıklar ve Gelecek Çalışmalar

**Proje:** 3B İHA Hibrit Rota Planlama  
**Durum:** Simülasyon kapsamı, doğrulama sınırları ve önerilen yol haritası

## Mevcut coğrafi çalışmalar

- USGS Jacksboro (Tennessee) DEM gerçek topoğrafik yükseklik verisi sağlar; bu veri üzerinde rota üretimi, arazi açıklığı kontrolü ve 30 seed karşılaştırması bilgisayar simülasyonudur.
- Türkiye CBS demosundaki Kocaeli–Ankara, İstanbul–Bursa, Ankara–Konya, İzmir–Antalya ve Erzurum–Trabzon koridorları sanal/temsili senaryolardır.
- 6 km güvenlik tamponları ve engel geometrileri resmî NOTAM, güncel yasaklı hava sahası veya onaylı operasyonel koridor olarak doğrulanmış değildir.
- Çalışma gerçek uçuş, izin veya uçuş emniyeti sertifikasyonu iddiasında bulunmaz.

## Sayısal sonuçların kapsamı
Aynı 30 seed üzerinden PSO + güvenlik kurtarması ile Hibrit (PSO + L-BFGS-B + kurtarma) yöntemleri eşleştirilmiştir. Her iki yöntemin küresel PSO arama aşamasında aynı 3,72 m optimizasyon güvenlik hedefi kullanılmış; nihai kabul kapısında iki yöntem de en az 3,0 m açıklık şartına tabi tutulmuştur. Hibrit rota uzunluğu farkı (hibrit − PSO + kurtarma) **-20,20 m**; %95 eşleştirilmiş t güven aralığı **[-28,54; -11,86] m**, 30.000 tekrarlı eşleştirilmiş bootstrap %95 aralığı **[-28,64; -12,99] m** olarak hesaplanmıştır. Toplam işlem süresi farkı **0,82 s**; eşleştirilmiş t güven aralığı **[0,23; 1,40] s**, 30.000 tekrarlı bootstrap %95 aralığı **[0,23; 1,33] s** olarak hesaplanmıştır. Her iki %95 güven aralığı da sıfırın üzerindedir; bu 30 eşleştirilmiş denemede hibrit işlem hattı daha uzun sürmüştür. Hibrit minimum açıklık farkı **-0,46 m** olup bootstrap %95 aralığı **[-0,60; -0,34] m**'dir. PSO + kurtarma güvenlik başarısı 30/30, hibrit başarı 30/30; L-BFGS-B yakınsaması 27/30 olmuştur. Sonuçlar yalnızca mevcut 30 simülasyon seed'i için keşifsel karşılaştırmadır.

## Gelecek çalışma öncelikleri

1. **Kinematik ve sürekli geometri güvenliğinin gerçek araç/ortamla genişletilmesi:** `Kod/zaman_parametreleme.py` örneklenmiş translasyonel hız, dikey hız, ivme, jerk ve yanal ivme limitlerini denetler. `Kod/surekli_guvenlik.py` ise mevcut dikey silindir modelinde B-spline düğüm aralıkları ve poligon segmentleri için 1-Lipschitz alt sınırla sürekli açıklığı sertifikalandırır. Belirsizlik için kullanıcı tarafından verilen toplam konum + harita geometri üst sınırı artık kabul kapısına uygulanabilir; ancak sensör verisinden otomatik kestirim yapılmaz. Sonraki adım; doğrulamayı gerçek bina/terrain mesh'lerine ve hareketli engellere genişletmek, konum belirsizliği modelini gerçek sensörlerle kalibre etmek, kinematiği gerçek araç parametreleriyle doğrulamak ve 6-DoF uçuş dinamiğini eklemektir. Mevcut iki katman uçuş denetleyicisi veya operasyonel emniyet sertifikası değildir.
2. **Belirsizlik ve dayanıklılık:** Sürekli güvenlik denetimi artık kullanıcı tarafından verilen toplam konum + harita geometri belirsizliği üst sınırını `belirsizlik_payi_m` / `uncertainty_margin_m` ile nominal açıklıktan düşebilir (varsayılan 0 m). Bu değer otomatik GPS tahmini değildir. Sonraki adım; sensör belirsizliğini kalibre etmek, olasılıksal/Monte Carlo analizleri ve hareketli engel doğrulamasını eklemektir.
3. **Hava sahası doğrulaması:** Güncel/resmî hava sahası, NOTAM, geofence ve yasaklı alan veri kaynaklarının izlenebilir şekilde eklenmesi.
4. **Enerji modeli:** Motor-pervane performans haritası, aerodinamik sürükleme, rüzgâr ve batarya modeli; mümkün olduğunda kalibre edilmiş ölçümler.
5. **Donanım doğrulaması:** Önce Software-in-the-loop, sonra Hardware-in-the-loop ve yalnızca gerekli izinlerle kontrollü saha uçuş testi.
6. **İstatistik:** Daha geniş seed ve harita kümesi; eşleştirilmiş Wilcoxon testi, bootstrap duyarlılık analizi ve etki büyüklüğü raporu.

## Bibliyografik durum

- [27] Pullu (2023): yazar, başlık, tez türü ve yıl Balıkesir Üniversitesi resmî akademik profilinden bibliyografik olarak doğrulanmıştır; tam metin PDF depoda değildir.
- [28] Xu (2026): UNSW resmî öğrenci/tez sayfası ve depodaki PDF kapağı başlık, yazar, derece ve yılı doğrulamaktadır; kapakta 25 Ekim 2026 teslim tarihi yer alır.
- [29] Hohmann ve arkadaşları (2022): IEEE CEC bildirisi DOI 10.1109/CEC55065.2022.9870265 ile kaynaklandırılmalıdır.
