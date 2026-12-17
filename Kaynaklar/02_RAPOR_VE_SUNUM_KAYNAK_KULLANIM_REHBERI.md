# Rapor ve sunum için kaynak kullanım rehberi

**Depo:** `Uav-Hybrid-Path-Planning`  
**Hazırlanma tarihi:** 17 Aralık 2026  
**Bağlı ana kayıt:** [`00_KAYNAK_DIZINI.txt`](00_KAYNAK_DIZINI.txt)  
**Makine-okunabilir kayıt:** [`references.bib`](references.bib)  
**Denetim sonucu:** [`01_KAYNAK_DOGRULAMA_RAPORU.md`](01_KAYNAK_DOGRULAMA_RAPORU.md)

## 1. Bu dosyanın amacı ve sınırı

Bu rehber, proje konusu ve depodaki kaynak envanterine göre rapor ve sunum hazırlanırken kullanılabilecek tematik kaynak eşleştirmesini verir. Kaynak numaraları `00_KAYNAK_DIZINI.txt` içindeki numaralarla aynıdır.

**Bu belge, DOCX/PDF raporundaki veya PPTX sunumundaki tüm atıfların doğrulandığı anlamına gelmez.** Dosyaların metinleri ve sayfa/slayt içerikleri incelendi; başlık, özet, yöntem sınıflandırması ve enerji modeli sınırlarına ilişkin metinler güncellendi. Bununla birlikte tablo, mevcut atıfların eksiksiz dökümü değil; her konuyu desteklemek için kullanılabilecek tematik kaynak rehberidir. Nihai teslimden önce tüm metin içi atıflar, kaynakça maddeleri ve slayt kaynakları gerçek DOI/yayıncı kayıtlarıyla satır satır eşleştirilmelidir.

## 2. Tematik kaynak eşleştirmesi

| Rapor/sunum konusu | İlgili kaynaklar | Kullanım amacı |
|---|---|---|
| Optimizasyonun matematiksel temeli | [1], [2], [5] | Kısıtlı optimizasyon, konveks optimizasyon, amaç fonksiyonu ve optimizasyon problemlerinin genel çerçevesi. |
| L-BFGS / gradyan tabanlı optimizasyon | [1], [6], [17] | L-BFGS ailesinin teorik altyapısı, sınırlı bellek yaklaşımı ve gradyan tabanlı yöntemlerin parametreleri. |
| İHA modeli ve hareket/rota planlama arka planı | [3], [4], [15], [26] | İHA sistemleri, planlama algoritmaları ve dinamik rota planlama literatürü. |
| PSO ve genetik algoritma | [12], [13], [14], [16], [21] | PSO'nun özgün tanımı ve İHA rota/hedef planlamasında meta-sezgisel yöntem örnekleri. |
| Çoklu İHA ve bilgi toplama odaklı planlama | [25], [32] | 3B rota planlama ve maksimum bilgi toplama yaklaşımı. [25] 2014 dergi makalesi, [32] ise 2013 konferans bildirisidir; birbirine karıştırılmamalıdır. |
| Gradyan tabanlı hareket planlama ve CHOMP | [7], [23], [24] | CHOMP yaklaşımı, gradyan tabanlı hareket planlama ve sürekli zamanlı yörünge optimizasyonu. |
| Quadrotor yörünge üretimi, B-spline ve düzgünlük | [8], [9], [10], [18], [22] | Hızlı uçuş için yörünge üretimi, yerel planlama, B-spline tabanlı yeniden planlama, engelden kaçınma ve minimum-snap ilkeleri. |
| Kentsel 3B İHA rotası ve çok amaçlı planlama | [19], [29], [33] | Karmaşık/kentsel ortamlarda çok amaçlı 3B rota planlama. [29] ve [33] aynı araştırma çizgisindeki farklı yayınlardır. |
| Türkiye'de İHA rotalama ve matematiksel modelleme | [27] | Balıkesir Üniversitesi akademik profilinde kayıtlı 2023 yüksek lisans tezi; açık arşiv/kapak doğrulaması tamamlanmadığı için kısmen doğrulanmış kaynaktır. |
| İHA destekli iletişimde yörünge ve kaynak çizelgelemesi | [28] | UNSW akademik profilinde 2026 Master tezi olarak listelenen çalışma; yerel PDF dosya adındaki yıl farkı kapak üzerinden kontrol edilmelidir. |
| Çok amaçlı 3B şehirsel rota ve enerji/gürültü modellemesi | [29] | Hohmann ve arkadaşlarının 2022 IEEE CEC bildirisi; HRI Europe resmi preprint sayfası aynı kabul edilmiş bildiriyi tanımlar. |
| Sabit kanatlı İHA'larda engelden kaçınma | [20] | Sabit kanatlı İHA'lar için gerçek zamanlı yörünge planlama bağlamı. |
| Yazılım uygulaması / karşılaştırma sistemi | [31] | Fast-Planner yazılım deposu. Hakemli makale olarak değil, yazılım kaynağı olarak gösterilmelidir. |
| Türkiye'deki İHA literatürünün genel görünümü | [11], [12], [13], [14], [15], [16] | Türkiye'deki tez, dergi ve uygulama çalışmalarına ilişkin literatür bağlamı. |

## 3. BibTeX anahtarları ve kaynak numaraları

Aşağıdaki anahtarlar `references.bib` dosyasında tanımlıdır. LaTeX/BibTeX kullanıldığında `\\cite{...}` içinde bu anahtarlar kullanılabilir. Sayısal kaynak gösterimi kullanılan raporlarda ise ana kaynak dizinindeki [n] numaraları korunmalıdır.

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
| [29] | `hohmann2022multiobjective` |
| [31] | `zhou_fastplanner` |
| [32] | `ergezer2013uav` |
| [33] | `hohmann2023urban` |

## 4. Nihai kaynakçaya alınmadan önce dikkat edilecekler

- **[27] Pullu tezi:** Balıkesir Üniversitesi akademik sistemindeki danışman profili, yazar/başlık/yıl/tez türünü destekliyor; tez kapağı/açık arşiv kaydı ayrıca görülmediği için kısmen doğrulanmıştır.
- **[28] Xu tezi:** UNSW akademik profilinde Qianyu Xu'nun aynı başlıklı 2026 Master tezi listeleniyor. PDF dosya adındaki 2025 ibaresi kapak sayfasıyla eşleştirilmelidir.
- **[30] LaValle:** [4] ile aynı kitaptır. Mükerrer kaynak olarak kaynakçaya ikinci kez yazılmamalıdır.
- **[29] Hohmann ve arkadaşları:** IEEE DOI kaydı ve HRI Europe resmi preprint sayfası aynı 2022 IEEE CEC bildirisini doğruluyor; rapor atfı tam yazar ve konferans künyesine çevrildi.
- Kaynak dizininde yer alması, bir yayının tam metninin depoda bulunduğu anlamına gelmez. PDF eklemeden önce telif/lisans koşulları kontrol edilmelidir.

## 5. Yöntem ve demo ayrımı

- **Ana araştırma uygulaması:** `Kod/iha_hibrit_rota_planlama.py` ve Colab defteri, PSO taslağını kübik B-spline ile temsil ettikten sonra SciPy `L-BFGS-B` ile iyileştirir.
- **Tarayıcı CBS demosu:** `CBS/iha_turkiye_harita_rota_planlama.html`, etkileşimli görselleştirme için Barzilai–Borwein (BB) adım boyu ve momentum kullanan hafif bir yerel iyileştirme uygular. Bu, tam L-BFGS-B algoritması değildir. Web demosunun BB sonuçları, Python/Colab L-BFGS-B sonuçlarıyla aynı algoritmanın sonuçları gibi raporlanmamalıdır.
- **Enerji karşılaştırması:** `Kod/enerji_modeli.py` ile ayrı olarak hesaplanan basitleştirilmiş tahmindir. Ana optimizasyon amaç fonksiyonuna doğrudan enerji terimi eklenmemiştir; sonuçlar gerçek uçuşta ölçülmüş tüketim veya garantili tasarruf değildir.
- **Terminoloji:** PSO ve GA, bu çalışmada meta-sezgisel optimizasyon yöntemleri olarak adlandırılmalıdır. “Yapay zekâ” genel bir üst kavram olarak geçse bile yöntemlerin teknik sınıfını bununla ikame etmemek gerekir.

## 6. Belge güncellemesi için kapanış kontrol listesi

Belge metinlerinin başlık ve kapsam düzeltmeleri tamamlandı. Aşağıdaki son kaynakça ve atıf kontrolleri ayrıca tamamlanmalıdır:

1. Rapor içindeki her kaynak atfının kaynak dizinindeki doğru kayıtla eşleştiğini kontrol et.
2. Metin içinde atıf yapılan her kaynağın kaynakçada bulunduğunu, kaynakçada bulunan her kaynağın da metinde gerçekten kullanıldığını doğrula.
3. [27] ve [28] için kalan kapak/arşiv kontrollerini tamamla; [30] numaralı mükerrer LaValle kaydını nihai rapor kaynakçasına taşıma.
4. Sunumdaki teknik iddialar, yöntem tanımları ve literatür karşılaştırmalarına uygun atıfları ekle; slayt başına gereksiz kaynak yığılmasından kaçın.
5. DOCX'ten yeniden PDF üret ve son PDF'nin sayfa taşması, tablo/şekil numarası, bağlantı ve kaynakça düzenini kontrol et.
6. PPTX'i açarak slayt yerleşimini, kaynakça okunabilirliğini ve bağlantıları gözden geçir.
7. Son düzenleme tarihini ve kullanılan kaynakça sürümünü rapor/sunumun sürüm notlarına kaydet.

**Durum:** Kaynak temaları, BibTeX eşleştirmesi ve DOCX/PDF/PPTX temel yöntem/enerji açıklamaları güncellendi. Rapor kaynakçasındaki [29] Hohmann kaydı IEEE/DOI künyesiyle hizalandı; [30] mükerrer ve [31] raporda atıfsız kaynaklar çıkarıldı. Kalan [27]/[28] kapak/açık arşiv kontrolleri ve tüm atıfların son akademik incelemesi açık iş olarak duruyor.
