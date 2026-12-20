# Sunum Provası: Olası Hoca Soruları ve Cevaplar

Haluk Can Sarıöz (255112046) · BLM 599 Optimizasyon Teorisi · Danışman: Prof. Dr. Yaşar Becerikli

Rakamlar repodaki sonuç dosyalarından alınmıştır (seed 42 tekil senaryo, 30 tohumlu eşleştirilmiş analiz). Cevapları kendi cümlelerinle söylemen yeterli; sayıları ezberlemek şart değil, ilgili yedek slayt numarası yanında yazıyor.

## A. Yöntem ve teori

**1. Neden iki aşamalı (hibrit) yapı? Tek başına L-BFGS-B yetmez mi?**
Amaç fonksiyonu engel cezası yüzünden konveks değil; çok sayıda yerel minimum var. Gradyan yöntemi başlangıç noktasının bulunduğu çukura iner ve engelin yanlış tarafında kalabilir. PSO türev gerektirmeden farklı koridorları arayıp iyi bir başlangıç verir. Sonra L-BFGS-B bu taslağı yerel olarak iyileştirir. Seed 42 karşılaştırmasında (8 yöntem) tek başına L-BFGS-B 151,68 m'lik kısa bir rota buldu ama minimum açıklığı −0,57 m'dir, yani engelin içinden geçiyor; güvenli değil.

**2. Neden L-BFGS-B? Neden Newton ya da basit gradyan inişi değil?**
Değişken sayısı 54 (18 serbest kontrol noktası × 3 koordinat), Hessian'ı tam hesaplamak ve saklamak gereksiz. L-BFGS son m=10 adımın konum ve gradyan farklarıyla ters Hessian'ı yaklaşıklar. "B" kısmı saha ve irtifa sınırlarını (kutu kısıtları) doğrudan işler. PSO ile birleştirilmiş Armijo gradyan inişi, Nesterov ve Adam ile de karşılaştırdım. Seed 42'de PSO + Armijo (2,22 m) ve PSO + Nesterov (2,45 m) 3 m hedefini sağlayamadı; PSO + Adam sağladı. Seçimimi tek bir tohuma değil, analitik gradyanla uyumu ve sınırları doğrudan işlemesine dayandırıyorum.

**3. KKT koşulları burada ne anlama geliyor?**
Kutu kısıtlı problemde optimumda sınırda olmayan değişkenler için gradyan sıfır olmalı; sınırda olanlar için gradyanın işareti sınırın dışına itmeyecek yönde olmalı. L-BFGS-B'nin durdurma ölçütü (`gtol = 1e-5`) bu projelenmiş gradyanın normuna bakar. Hocaya şunu da söyleyebilirsin: engel kısıtını sert kısıt yerine softplus ceza terimiyle amaç fonksiyonuna kattım, bu yüzden KKT yalnızca kutu kısıtları için yazılıyor.

**4. Gradyanı nasıl hesapladınız? Sayısal mı analitik mi?**
Analitik. Rota kübik B-spline olduğu için konum, hız, ivme ve jerk kontrol noktalarının doğrusal fonksiyonu; bu yüzden uzunluk, pürüzsüzlük ve eğrilik terimlerinin gradyanı kapalı formda. Engel terimi için mesafe fonksiyonunun gradyanı kullanılıyor. Sonlu farklarla karşılaştırıp doğruladım; bu doğrulama birim testlerinde de var (Kod/tests, 73 test).

**5. Amaç fonksiyonundaki ağırlıkları nasıl seçtiniz?**
Elle ve deneme-yanılmayla (αa = 0,015, αj = 0,00022, w_obs = 28, w_κ = 55). Bunlar ayarlanmış hiperparametreler, "doğru" değerler değil. Güvenlik kapısı ağırlığın kötü seçilmesine karşı emniyet: kapıyı geçemezse engel ağırlığını 28 → 56 → 112 → 224 diye artırıp yeniden dener. Ağırlıklara duyarlılık analizi yapılmadı; bunu sınırlılık olarak söylüyorum.

**6. Güvenlik payı 3,72 m nereden geliyor?**
3,0 m gerekli asgari açıklık artı 0,72 m planlama marjı. Marj, çözücünün hedeflediği değer ile bağımsız son kabul kapısındaki 10.000 örnekli kontrol arasındaki farkı kapatmak için. Kapı 3,0 m'yi doğrular.

**7. PSO "yapay zeka" mı?**
PSO makine öğrenmesi modeli değil, popülasyon tabanlı bir meta-sezgisel optimizasyon yöntemi. Konu başlığındaki "yapay zeka" ifadesini bu anlamda kullanıyorum (README'de bu eşleştirme tablosu var). Eğitim verisi ya da öğrenilen bir model yok.

## B. Sonuçlar ve istatistik

**8. Hibritin üstünlüğü ne kadar? Tek bir senaryoya mı bağlı?**
Tek senaryo (seed 42): hibrit 151,26 m, minimum açıklık 3,3276 m, en büyük eğrilik 0,0209 m⁻¹ (R ≈ 47,8 m). Asıl kanıt 30 tohumlu karşılaştırma: PSO (4 denemeli kurtarmayla) 173,66 m, hibrit ortalama 153,55 m; fark yaklaşık −20,11 m (%11,6) ve hibrit 4,2 kat daha tutarlı. İkisi de 30/30 güvenli. Eşleştirilmiş testler ve bootstrap aralıkları yedek slaytta (30 tohum istatistik).

**9. Hibrit daha uzun sürüyor ve açıklığı daha az. Bunu neden saklamıyorsunuz?**
Çünkü doğru. Hibrit işlem hattı yaklaşık 1,06 s daha uzun, minimum açıklık ortalama yaklaşık 0,46 m daha az; ikisinin de eşleştirilmiş güven aralığı sıfırı içermiyor. Açıklık hâlâ 3,0 m'nin üzerinde. Süreyi azaltmak için L-BFGS-B iterasyonunu kısmayı denedim: süre kazandırmıyor ve rotayı bozuyor (yedek slayt "İterasyon Bütçesi"). Ek sürenin asıl kaynağı güvenlik kapısını geçemeyen tohumlarda PSO'nun yeniden çalışması.

**10. 28/30 yakınsama ne demek? İki tohum yakınsamadı mı?**
L-BFGS-B 28 tohumda kendi yakınsama ölçütünü bildirdi; kalan 2 tohumda çözücü "yakınsadı" demedi (bu tohumların nedenini ayrıca incelemedim). Bu iki tohumda da rota güvenlik kapısını geçti, yani rota kabul edildi. Yakınsama oranını sonuç tablosunda ayrı raporluyorum.

**11. 30 tohum yeterli mi? Neden bu kadar?**
Zaman/maliyet dengesi; eşleştirilmiş testle güven aralıkları dar çıktı. Genelleme iddiam yok: bu sonuç bu 3B ortam (100×100×50 m, 8 silindirik engel) için keşifsel bir analiz. Farklı bir engel düzeninde yeniden test gerekir.

**12. Baseline'larınız adil mi? PSO'ya da aynı bütçeyi verdiniz mi?**
Evet. İki yöntem de aynı 3,72 m güvenlik hedefi ve aynı dört denemeli kurtarma kuralıyla çalıştı, aynı son kabul kapısından geçti. Sekiz yöntemin hepsi aynı ortam ve aynı kapıyla değerlendirildi.

## C. Gerçeklik ve kapsam

**13. Gerçek veri kullandınız mı? Model eğittiniz mi?**
Model eğitmedim. Gerçek veri iki yerde var: USGS DEM (Jacksboro, Tennessee) gerçek arazi yüksekliği üzerinde rota deneyi, ve Türkiye CBS uygulamasında 8 senaryo; ayrıca canlı hava verisi (Open-Meteo) rüzgâr duyarlılık deneyinde kullanılabiliyor. Hepsi bilgisayar simülasyonu; gerçek uçuş yok.

**14. Enerji tasarrufu %23,5 gerçek mi?**
Hayır, bu basitleştirilmiş modelin tahmini: seyir gücü (180 W × süre) + tırmanış (m·g·Δh/η) + virajdan sonra yeniden hızlanma. Aerodinamik sürükleme, batarya davranışı ve rüzgâr yok; ana optimizasyonun parçası da değil, rotalar bulunduktan sonra değerlendiriliyor. Hız, ivme ve köşe payı değişince fark %15,5 ile %29,3 arasında kalıyor; yani yön sağlam ama rakam gerçek ölçüm değil.

**15. Rota uçuş dinamiğine uygun mu?**
Rota C² sürekli ve eğrilik düşük; ama ivme ve jerk terimleri normalize parametreye göre düzgünlük göstergesi, fiziksel zamanla parametrelenmiş limit değil. Zaman parametrelemesi örnek olarak eklendi (Kod/zaman_parametreleme.py) ama araç limitleri üretici verisiyle doğrulanmadı. Bu yüzden "geometrik olarak düzgün" diyorum, "uçuşa uygun" demiyorum.

**16. Konu başlığında "aerodinamik açıdan optimum" yazıyor. Bunu yaptınız mı?**
Hayır. Aerodinamik model yok. Başlıktaki ifadeyi basitleştirilmiş modelde şöyle okuyorum: güvenli, kısa ve geometrik olarak düzgün rota. Global optimum garantisi de vermiyorum; PSO bunu zaten garanti etmez, L-BFGS-B yerel iyileştirme yapar.

**17. Rüzgârı optimizasyona katmak mümkün mü?**
Evet, yaptım: uzunluk terimi yerine rüzgârlı uçuş süresi (gradyanı kapalı formda). 6 rüzgâr koşulu ve 30 tohumda kazanç çok küçük çıktı (sabit rüzgârda en fazla %0,02, kesmeli karşı rüzgârda %0,22). Sebebi, uçlar sabit olduğu için düzgün rüzgârda en hızlı rotanın düz çizgiye yakın olması. Bunu üstünlük olarak değil, genişletme olarak sunuyorum.

**18. Gerçek bir İHA'da çalışır mı? Gerçek zamanlı mı?**
Python prototipi tüm hattı yaklaşık 3,6 s'de çalıştırıyor; gerçek zamanlı değil. Donanım slaytındaki mimari (eşlik bilgisayarı + uçuş kontrolcüsü, kayan ufukla yeniden planlama, hedef 15–30 ms) bir tasarım önerisi; donanımda test etmedim ve hedef süreyi ölçmedim.

## D. Kaynaklar ve yazılım

**19. Kaynaklarınız doğru mu? Hepsine erişebiliyor muyuz?**
39 kaynak var; ücretli kitap ve dergiler açık erişimli muadillerle değiştirildi, hepsinin ücretsiz bir bağlantısı var (Kaynaklar/KAYNAK_DURUMU.md). 11 PDF repoda, kalanları Colab not defteri indiriyor. Yeni kaynakların bazı bölümlerini satır satır doğrulamadığımı kaynak doğrulama raporunda belirttim.

**20. Kod doğru çalışıyor mu? Nasıl test ettiniz?**
73 birim test, Python 3.10–3.13'te GitHub Actions ile her değişiklikte çalışıyor. Testler analitik gradyanı sonlu farkla, güvenlik kapısını ve kurtarma mantığını, L-BFGS-B yakınsama bilgisini, enerji modelinin uç durumlarını ve CBS çözücüsünü denetliyor. Testler yazılım doğrulamasıdır, fiziksel uçuş doğrulaması değil.

## Tuzak sorular için tek cümlelik cevaplar

- **"Global optimum buldunuz mu?"** Hayır; PSO garanti etmez, L-BFGS-B yerel çözer.
- **"Neden tek hedef-başlangıç?"** Basit ortam için; Türkiye koridorları ve USGS arazisi ek senaryo, daha fazla çeşitlilik gelecek çalışma.
- **"Hareketli engel?"** Engeller statik; dinamik engel kayan ufuklu yeniden planlamayla gelecek çalışma.
- **"Neden PSO, GA değil?"** GA'yı da uyguladım (8 yöntem arasında); seed 42'de süreleri benzer (PSO 2,51 s, GA 2,57 s). İkisi de parçalı doğrusal rota üretiyor (en büyük dönüş 41,25° ve 22,15°); asıl pürüzsüzlüğü gradyan aşaması sağlıyor, bu yüzden taslak üretici olarak PSO seçimi katı bir tercih değil.
- **"En büyük sınırlılığınız?"** Gerçek uçuş ve dinamik doğrulama yok; hiperparametreler elle ayarlandı; senaryolar simülasyon.
