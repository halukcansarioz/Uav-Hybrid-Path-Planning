from pathlib import Path
import re
from pptx import Presentation

ROOT = Path(__file__).resolve().parents[1]
PPTX = ROOT / "Sunum" / "Sunum_Haluk_Can_Sarioz.pptx"
TMP = PPTX.with_name("Sunum_Haluk_Can_Sarioz.tmp.pptx")

prs = Presentation(PPTX)
if len(prs.slides) == 18 and any(
    "İlgili Çalışmalar ve Araştırma İhtiyacı" in sh.text
    for sh in prs.slides[3].shapes if getattr(sh, "has_text_frame", False)
):
    # Keep the existing oral flow; update only stale bibliography statistics.
    literature_slide = prs.slides[3]
    for shape_index, value in ((3, "52"), (9, "43"), (18, "52")):
        if literature_slide.shapes[shape_index].has_text_frame:
            literature_slide.shapes[shape_index].text = value

    final_slide = prs.slides[17]
    for shape in final_slide.shapes:
        if getattr(shape, "has_text_frame", False):
            shape.text = shape.text.replace("53 kaynak", "52 kaynak")
            shape.text = shape.text.replace("tam kaynakça depoda 53 kayıt", "tam kaynakça depoda 52 kayıt")
    prs.save(TMP)
    TMP.replace(PPTX)
    print("Updated the existing 18-slide oral presentation; no extra slides added.")
    raise SystemExit(0)

keep_order = [1, 2, 3, 20, 4, 6, 7, 23, 5, 25, 11, 10, 28, 13, 14, 16, 17, 18]
original = list(prs.slides)
S = {n: original[n-1] for n in range(1, len(original)+1)}

def copy_font(src, dst):
    try:
        dst.font.name = src.font.name
        dst.font.size = src.font.size
        dst.font.bold = src.font.bold
        dst.font.italic = src.font.italic
        dst.font.underline = src.font.underline
        if src.font.color.type is not None and src.font.color.rgb is not None:
            dst.font.color.rgb = src.font.color.rgb
    except Exception:
        pass

def setp(slide, idx, texts):
    shape = slide.shapes[idx]
    old = list(shape.text_frame.paragraphs)
    if len(texts) > len(old):
        raise ValueError(f"Slide {slide.slide_id}, shape {idx}: too many paragraphs")
    styles = [p.runs[0] if p.runs else None for p in old]
    for i, txt in enumerate(texts):
        p = old[i]
        src = styles[i] or (styles[-1] if styles else None)
        p.clear()
        if txt:
            run = p.add_run()
            run.text = txt
            if src is not None:
                copy_font(src, run)
    for p in old[len(texts):]:
        p.clear()

def one(slide, idx, txt):
    setp(slide, idx, [txt])

# 1 — Cover
setp(S[1], 4, [
    "İnsansız Hava Araçlarında Yapay Zekâ ve Gradyan Tabanlı Hibrit Optimizasyon ile 3 Boyutlu Rota Planlama",
    "PSO ile global arama · B-spline ve L-BFGS-B ile yerel iyileştirme",
])
one(S[1], 5, "Haluk Can Sarıöz (255112046) · Danışman: Prof. Dr. Yaşar Becerikli · 21 Aralık 2026")

# 2 — Objective and agenda
setp(S[2], 1, ["Projenin Amacı ve Sunum Akışı", "Problemden yönteme, deneylerden sonuçlara"])
setp(S[2], 3, [
    "Proje amacı",
    "• 100 × 100 × 50 m ortamda, 8 engel arasında güvenli 3B rota üretmek.",
    "• PSO ile global taslak rota aramak.",
    "• B-spline + L-BFGS-B ile rotayı geometrik olarak iyileştirmek.",
])
setp(S[2], 5, [
    "Sunum akışı",
    "• Problem ve ilgili çalışmalar",
    "• Model ve hibrit algoritma",
    "• Güvenlik doğrulaması",
    "• Simülasyon sonuçları",
    "• Sınırlılıklar ve sonuç",
])
one(S[2], 7, "Temel yaklaşım: PSO global keşif yapar; L-BFGS-B analitik gradyanla B-spline kontrol noktalarını iyileştirir. Son rota bağımsız güvenlik denetiminden geçer.")

# 3 — Problem
setp(S[3], 1, [
    "Tekil Yöntemlerin Sınırlamaları",
    "Engeller arasında kısa, güvenli ve geometrik olarak düzgün bir rota üretmek zordur.",
])
one(S[3], 7, "Yerel çözücüler başlangıç rotasına duyarlıdır; kötü bir başlangıç engellerin arkasında yerel çözüme yol açabilir.")
one(S[3], 13, "PSO geniş çözüm uzayını arar; ancak parçalı doğrusal rotalar keskin köşeler ve yüksek dönüş açıları oluşturabilir.")
one(S[3], 19, "Hibrit yaklaşım önce PSO ile koridor arar, ardından gradyan tabanlı iyileştirmeyle rotayı B-spline eğrisine dönüştürür.")

# 4 — Selected literature, not a bibliography dump
setp(S[20], 1, [
    "İlgili Çalışmalar ve Araştırma İhtiyacı",
    "Literatürde global arama, gradyan tabanlı yörünge iyileştirme ve B-spline yaklaşımları öne çıkıyor.",
])
for idx, value in [(3,"52"),(4,"kaynak"),(6,"1"),(7,"kitap"),(9,"43"),(10,"dergi makalesi"),(12,"5"),(13,"bildiri"),(15,"2"),(16,"tez"),(18,"52"),(19,"PDF dosyası")]:
    one(S[20], idx, value)
setp(S[20], 21, [
    "Literatürün ana çizgileri",
    "• Meta-sezgisel yöntemler PSO/GA ile global çözüm arar [4, 5, 12, 37, 46, 47].",
    "• Gradyan tabanlı çalışmalar başlangıç yörüngesini yerel olarak iyileştirir [9, 18, 19, 39, 44].",
    "Araştırma ihtiyacı: global arama ve düzgünleştirmeyi bağımsız güvenlik denetimiyle birlikte değerlendirmek.",
])
setp(S[20], 23, [
    "Sunumda öne çıkan yayınlar",
    "• Poudel vd. (2023): İHA rota planlamasında biyo-esinli yöntemler [4].",
    "• Hooshyar ve Huang (2023): İHA rota planlama meta-sezgiselleri [5].",
    "• EGO-Planner (2021): quadrotorlar için gradyan tabanlı yerel planlama [9].",
    "• Sun vd. (2024): B-spline ve gradyan tabanlı İHA yörüngesi [18].",
    "• Xu vd. (2023): dinamik engel ve gradyan tabanlı B-spline [44].",
    "• Lou vd. (2024), Gupta ve Verma (2023): hibrit PSO ve eğri planlama [46, 49].",
])

# 5 — Planning environment
setp(S[4], 1, [
    "3B Ortam ve Planlama Modeli",
    "Rota, statik engeller ve uçuş yüksekliği sınırları altında geometrik olarak planlanır.",
])
one(S[4], 7, "3B konum modeli")
one(S[4], 8, "Rota, P(u) = [x(u), y(u), z(u)] eğrisiyle temsil edilir.")
one(S[4], 10, "Statik engeller")
one(S[4], 11, "Deney sahasında sekiz dikey silindirik engel bulunur.")
one(S[4], 13, "Engel cezası")
one(S[4], 14, "En yakın engele uzaklık, amaç fonksiyonunda yumuşak ceza olarak kullanılır.")
one(S[4], 16, "Kısıtlar ve temsil")
one(S[4], 17, "Minimum açıklık 3,0 m; yükseklik 3–48 m; rota kübik B-spline ile temsil edilir.")
one(S[4], 5, "Güvenlik payı · 3–48 m uçuş yüksekliği")

# 6 — Hybrid flow
setp(S[6], 1, [
    "İki Aşamalı Hibrit Rota Planlama Akışı",
    "Global taslaktan bağımsız güvenlik doğrulamasına dört adım",
])
one(S[6], 6, "Ortam ve kısıtları tanımla")
one(S[6], 7, "100 × 100 × 50 m ortam, 8 engel, en az 3,0 m açıklık ve 3–48 m yükseklik sınırı.")
one(S[6], 11, "PSO ile global arama")
one(S[6], 12, "60 parçacık ve 120 iterasyonla engelleri dikkate alan taslak koridor aranır.")
one(S[6], 16, "B-spline + L-BFGS-B")
one(S[6], 17, "Taslak 20 kontrol noktalı kübik B-spline ile temsil edilir; analitik gradyanla yerel iyileştirilir.")
one(S[6], 21, "Güvenlik doğrulaması")
one(S[6], 22, "10.000 nokta ve adaptif aralık denetimiyle minimum 3,0 m açıklık şartı kontrol edilir.")
one(S[6], 24, "PSO: global keşif · B-spline: düzgün eğri temsili · L-BFGS-B: analitik gradyanlı yerel iyileştirme")

# 7 — PSO
one(S[7], 0, "GLOBAL ARAMA")
setp(S[7], 1, [
    "PSO ile Global Taslak Rota",
    "Her parçacık, başlangıç ve hedef arasındaki bir aday rotayı temsil eder.",
])
setp(S[7], 4, [
    "1. Hız güncellenir: mevcut yön, kişisel en iyi ve sürünün en iyi çözümü birlikte kullanılır.",
    "2. Konum güncellenir: aday rota yeni bir konuma taşınır.",
    "3. Amaç fonksiyonu değerlendirilir: rota uzunluğu, engel cezası ve düzgünlük.",
    "4. Kişisel ve global en iyi adaylar saklanır; işlem iterasyonlar boyunca tekrarlanır.",
])
setp(S[7], 5, [
    "Kişisel en iyi: p_best − x",
    "Sürü en iyisi: g_best − x",
    "Amaç: engelleri aşan bir global başlangıç koridoru bulmak.",
])

# 8 — B-spline
one(S[23], 0, "EĞRİ TEMSİLİ")
setp(S[23], 1, [
    "Kübik B-Spline ile Düzgün Rota Temsili",
    "Waypoints yerine kontrol noktaları optimize edilir.",
])
setp(S[23], 3, [
    "Eğri tanımı",
    "p(u) = Σ Nⱼ,₃(u) Qⱼ,   u ∈ [0, 1]",
    "• Kübik B-spline ve 20 kontrol noktası kullanılır.",
    "• Başlangıç ve hedef sabittir; 18 iç nokta, 54 karar değişkeni oluşturur.",
    "• PSO taslağı, kontrol noktalarına örneklenerek aktarılır.",
])
setp(S[23], 5, [
    "Neden B-spline?",
    "• C² geometrik süreklilik: keskin köşeler yerine sürekli eğri.",
    "• Kontrol noktalarıyla rota şeklini düzenlemek kolaydır.",
    "• Analitik türevler gradyan hesabına uygundur.",
    "Not: u-türevleri fiziksel zamana bağlı hız/ivme sınırları değildir.",
])

# 9 — Objective and L-BFGS-B
setp(S[5], 1, [
    "Bileşik Amaç Fonksiyonu ve L-BFGS-B",
    "Yol, düzgünlük, engel ve eğrilik terimleri birlikte en küçüklenir.",
])
one(S[5], 2, "Amaç fonksiyonu")
setp(S[5], 3, [
    "J(Q) = L(Q) + λₛS(Q) + λₒO(Q) + λκK(Q)",
    "• L: rota uzunluğu",
    "• S: normalize u parametresine göre düzgünlük terimleri",
    "• O: engel yakınlığı cezası",
    "• K: geometrik eğrilik cezası",
])
one(S[5], 5, "Gradyan tabanlı iyileştirme")
setp(S[5], 6, [
    "• L-BFGS-B, sınırlı bellekli Quasi-Newton çözücüsüdür.",
    "• Analitik gradyan ve kontrol noktalarının kutu sınırları kullanılır.",
    "• Yerel iyileştirme yapar; global optimum garantisi vermez.",
])

# 10 — Independent safety check
setp(S[25], 1, [
    "Bağımsız Güvenlik Doğrulaması",
    "Optimizasyon çıktısı, güvenlik eşiğini geçmeden kabul edilmez.",
])
one(S[25], 4, "Rota üret")
one(S[25], 5, "PSO taslağı, B-spline ve L-BFGS-B ile iyileştirilir.")
one(S[25], 8, "Yoğun örnekle")
one(S[25], 9, "Rota 10.000 noktada ve adaptif aralıklarda denetlenir.")
one(S[25], 12, "Kabul şartı")
one(S[25], 13, "Minimum sürekli açıklık en az 3,0 m olmalıdır.")
one(S[25], 16, "Gerekirse yeniden dene")
one(S[25], 17, "Şart sağlanmazsa farklı PSO ayarlarıyla arama tekrarlanır.")
setp(S[25], 19, [
    "Doğrulama yaklaşımı",
    "• Örnek noktalar ve aradaki eğri aralıkları denetlenir.",
    "• Sertifika üretilemeyen aralık güvenli sayılmaz.",
    "• Güvenlik kontrolü optimizasyondan bağımsızdır.",
])
setp(S[25], 21, [
    "30 tohumda sonuç",
    "• İlk denemede başarı: PSO 15/30; hibrit 17/30.",
    "• En fazla dört denemelik kurtarma sonrası her iki yöntem 30/30 kabul aldı.",
    "• Bulgular bu simülasyon ortamına özgüdür.",
])

# 11 — 3D route outcome
setp(S[11], 2, [
    "3B Uzayda Çarpışmasız ve Düzgün Rota",
    "Başlangıç (5, 5, 8) → hedef (95, 95, 32)",
])
setp(S[11], 3, [
    "• Sadece gradyan: minimum açıklık −0,5757 m; güvenlik şartı başarısız.",
    "• Sadece PSO: 3,016 m açıklık; parçalı doğrusal ve keskin dönüşlü rota.",
    "• Hibrit: 3,3276 m açıklık ve C² sürekli B-spline rota.",
])

# 12 — Key metric cards
setp(S[10], 1, [
    "Hibrit Yaklaşımın Öne Çıkan Sonuçları",
    "Seed = 42 geometrik sonuçları ve 30 eşleştirilmiş koşunun ortalaması",
])
one(S[10], 4, "C² sürekli")
one(S[10], 5, "Maksimum eğrilik")
one(S[10], 6, "0,0209 m⁻¹ · R ≈ 47,8 m")
one(S[10], 9, "−20,11 m")
one(S[10], 10, "30-tohum ortalama farkı")
one(S[10], 11, "173,66 → 153,55 m (−%11,6)")
one(S[10], 14, "3,33 m")
one(S[10], 15, "Seed 42 minimum açıklık")
one(S[10], 16, "3,0 m güvenlik şartının üzerinde")
one(S[10], 19, "+1,91 s")
one(S[10], 20, "Ortalama ek işlem süresi")
one(S[10], 21, "30 eşleştirilmiş koşuda; kalite–süre ödünleşimi")
one(S[10], 22, "Tekil senaryoda PSO rotasındaki 41,25° keskin kırıklar yerine hibrit B-spline rota yaklaşık 1,04° maksimum dönüş açısı üretmiştir.")

# 13 — Paired statistics
setp(S[28], 1, [
    "30 Tohumda Eşleştirilmiş Karşılaştırma",
    "Hibrit − PSO farkları · aynı tohumlar · %95 güven aralıkları",
])
tbl = S[28].shapes[2].table
data = [
    ["METRİK (Hibrit − PSO)", "ORT. FARK", "t-TESTİ %95 GA", "BOOTSTRAP %95 GA"],
    ["Rota uzunluğu (m)", "−20,11", "[−28,46; −11,75]", "[−28,54; −12,89]"],
    ["Toplam süre (s)", "+1,91", "[+0,54; +3,28]", "[+0,55; +3,11]"],
    ["Min. açıklık (m)", "−0,46", "[−0,59; −0,32]", "[−0,60; −0,34]"],
]
for r, row in enumerate(data):
    for c, value in enumerate(row):
        tbl.cell(r,c).text = value
setp(S[28], 4, [
    "Ana bulgular",
    "• Hibrit ortalama rotayı 20,11 m (%11,6) kısalttı.",
    "• Her iki yöntem de kurtarma sonrası 30/30 güvenli rota üretti.",
    "• Hibrit işlem hattı ortalama 1,91 s daha uzun sürdü.",
])
setp(S[28], 6, [
    "Deney düzeni",
    "• 30 eşleştirilmiş tohum (0–29).",
    "• Aynı 3,72 m arama hedefi ve 3,0 m nihai kabul şartı.",
    "• Güven aralıkları sıfırı içermiyor.",
    "• Keşifsel simülasyon analizidir; gerçek uçuş kanıtı değildir.",
])

# 14 — Energy
setp(S[13], 1, [
    "Basitleştirilmiş Modelde Tahmini Enerji",
    "30 eşleştirilmiş simülasyon koşusu · 1,5 kg araç varsayımı",
])
et = S[13].shapes[3].table
edata = [
    ["Ölçüt", "Sadece PSO", "Hibrit", "Fark"],
    ["Ortalama enerji", "5,28 kJ", "4,04 kJ", "−%23,5"],
    ["Standart sapma", "1,01 kJ", "0,11 kJ", "—"],
    ["Daha düşük model enerjisi", "—", "30 / 30 koşu", "—"],
]
for r, row in enumerate(edata):
    for c, value in enumerate(row):
        et.cell(r,c).text = value
for r in range(len(et.rows)-1, len(edata)-1, -1):
    et._tbl.remove(et.rows[r]._tr)
setp(S[13], 4, [
    "Model: seyir gücü (180 W) + tırmanış + dönüş sonrası yeniden hızlanma.",
    "Bu değerler ölçülmüş uçuş enerjisi değil, basitleştirilmiş model tahminidir. Aerodinamik sürükleme, rüzgâr ve gerçek batarya davranışı modelde yoktur. Enerji ana rota optimizasyon fonksiyonuna dahil edilmemiştir.",
])

# 15 — Terrain simulation
one(S[14], 1, "USGS DEM Üzerinde Arazi Simülasyonu — gerçek yükselti verisi, bilgisayar simülasyonu")
one(S[14], 4, "PSO: 22/30 güvenli · ortalama 32,7 km\nHibrit: 30/30 güvenli · ortalama 25,2 km (yaklaşık %23 daha kısa)\nUSGS DEM topoğrafik veridir; bu sonuçlar gerçek uçuş testi değildir.")

# 16 — Limitations
setp(S[16], 1, [
    "Sınırlılıklar ve Gelecek Çalışmalar",
    "Sonuçlar idealize edilmiş simülasyon ve basitleştirilmiş enerji modeli kapsamındadır.",
])
setp(S[16], 3, [
    "Modelin kapsamadıkları",
    "• Hareketli engeller ve çevrim içi engel algılama yoktur.",
    "• 6-DoF uçuş dinamiği, rüzgâr ve GPS/sensör belirsizliği modellenmemiştir.",
    "• u-türevleri fiziksel zamana bağlı hız, ivme ve jerk kısıtları değildir.",
    "• Enerji modeli sadeleştirilmiştir; gerçek uçuş ölçümü yapılmamıştır.",
])
setp(S[16], 5, [
    "Sonuçları yorumlarken",
    "• PSO global optimum garantisi vermez; L-BFGS-B yerel iyileştirme yapar.",
    "• 30 tohum, bu senaryo için keşifsel değerlendirmedir.",
    "• Sentetik engeller ve DEM simülasyonu uçuş izni veya emniyet sertifikası değildir.",
    "• Gelecek: dinamik engeller, gerçekçi araç modeli ve fiziksel uçuş doğrulaması.",
])

# 17 — Conclusion
setp(S[17], 1, [
    "Sonuç ve Sonraki Adımlar",
    "Hibrit yaklaşım, test edilen senaryolarda daha kısa ve geometrik olarak düzgün rotalar üretmiştir.",
])
one(S[17], 4, "Çalışmanın ana çıktısı")
one(S[17], 5, "PSO global arama; B-spline + L-BFGS-B yerel iyileştirme; bağımsız güvenlik doğrulaması.")
one(S[17], 8, "PSO taslağı, gradyan tabanlı iyileştirmeyle C² sürekli B-spline rotaya dönüştürüldü.")
one(S[17], 11, "30 eşleştirilmiş tohumda ortalama rota uzunluğu 20,11 m (%11,6) azaldı.")
one(S[17], 14, "Kurtarma sonrası her iki yöntem 30/30 güvenli kabul aldı; hibritin ortalama süresi 1,91 s daha uzundu.")
one(S[17], 17, "Gelecek çalışmalar: dinamik engeller, fiziksel uçuş dinamiği ve gerçek İHA üzerinde doğrulama.")
one(S[17], 18, "Kod, deney verileri ve tam kaynakça: github.com/halukcansarioz/Uav-Hybrid-Path-Planning")

# 18 — Selected references only
setp(S[18], 1, [
    "Seçili Akademik Kaynaklar",
    "Sunumda kullanılan temel çalışmalar · tam kaynakça depoda 52 kayıt",
])
setp(S[18], 3, [
    "[4] Poudel vd. (2023). Bio-Inspired Optimization-Based Path Planning Algorithms in UAVs. Sensors. doi:10.3390/s23063051",
    "[5] Hooshyar ve Huang (2023). Meta-Heuristic Algorithms in UAV Path Planning. Drones. doi:10.3390/drones7120687",
    "[9] Zhou vd. (2021). EGO-Planner: Gradient-Based Local Planning for Quadrotors. IEEE RA-L. doi:10.1109/LRA.2020.3047728",
    "[18] Sun vd. (2024). Gradient-Based B-Spline UAV Trajectory Planning. Scientific Reports. doi:10.1038/s41598-024-65463-w",
    "[44] Xu vd. (2023). Vision-Aided Gradient B-Spline Trajectory Optimization. ICRA. doi:10.1109/ICRA48891.2023.10160638",
    "[46] Lou vd. (2024). HHPSO Path Planner for Quadcopters. Drones. doi:10.3390/drones8060221",
    "[49] Gupta ve Verma (2023). Hybrid Coyote–PSO and B-Spline UAV Planning. Applied Soft Computing. doi:10.1016/j.asoc.2023.110776",
])
setp(S[18], 5, [
    "Proje deposu",
    "github.com/halukcansarioz/Uav-Hybrid-Path-Planning",
    "Kod · deney sonuçları · rapor · sunum · 52 kaynak",
    "Teşekkürler",
    "Sorular?",
])

# Reorder and discard all backup/report-like slides.
sld_id_list = prs.slides._sldIdLst
old_ids = list(sld_id_list)
id_by_slide = {id(slide): sld_id for slide, sld_id in zip(original, old_ids)}
keep_ids = [id_by_slide[id(S[n])] for n in keep_order]
for sld_id in list(sld_id_list):
    sld_id_list.remove(sld_id)
for sld_id in keep_ids:
    sld_id_list.append(sld_id)

# Update slide numbers without resetting footer font/colour.
for new_num, old_num in enumerate(keep_order, 1):
    slide = S[old_num]
    for idx, sh in enumerate(slide.shapes):
        if getattr(sh, "has_text_frame", False):
            txt = sh.text
            if "Kocaeli Üniversitesi · BLM 599 Optimizasyon Teorisi" in txt and re.search(r"·\s*\d+\s*$", txt):
                one(slide, idx, re.sub(r"·\s*\d+\s*$", f"· {new_num}", txt))

prs.save(TMP)
TMP.replace(PPTX)
print(f"Curated presentation: {PPTX} ({len(prs.slides)} slides)")
