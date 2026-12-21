from pathlib import Path
import re
import subprocess
from docx import Document
from docx.shared import Pt, RGBColor
from docx.oxml import OxmlElement
from docx.oxml.ns import qn
from docx.opc.constants import RELATIONSHIP_TYPE as RT
from pptx import Presentation
from pptx.util import Inches, Pt as PPTPt
from pptx.dml.color import RGBColor as PPTRGB
from pptx.enum.text import PP_ALIGN, MSO_ANCHOR

ROOT = Path(__file__).resolve().parents[1]
REPORT = ROOT / "Rapor" / "IHA_Hibrit_Rota_Planlama_Raporu.docx"
REPORT_PDF = ROOT / "Rapor" / "IHA_Hibrit_Rota_Planlama_Raporu.pdf"
PRESENTATION = ROOT / "Sunum" / "Sunum_Haluk_Can_Sarioz.pptx"
LITERATURE_MD = ROOT / "Rapor" / "EK_LITERATUR_TARAMASI_2020_2026.md"
MARKER = "EK_LITERATUR_GUNCELLEMESI_2026"

def add_hyperlink(paragraph, text, url):
    part = paragraph.part
    rid = part.relate_to(url, RT.HYPERLINK, is_external=True)
    hyperlink = OxmlElement("w:hyperlink")
    hyperlink.set(qn("r:id"), rid)
    run = OxmlElement("w:r")
    rpr = OxmlElement("w:rPr")
    color = OxmlElement("w:color")
    color.set(qn("w:val"), "0563C1")
    rpr.append(color)
    underline = OxmlElement("w:u")
    underline.set(qn("w:val"), "single")
    rpr.append(underline)
    run.append(rpr)
    t = OxmlElement("w:t")
    t.text = text
    run.append(t)
    hyperlink.append(run)
    paragraph._p.append(hyperlink)

def add_markdown_line(doc, line):
    line = line.rstrip()
    if not line:
        return
    if line.startswith("# "):
        p = doc.add_paragraph(style="Heading 1")
        p.add_run(line[2:])
        return
    if line.startswith("## "):
        p = doc.add_paragraph(style="Heading 2")
        p.add_run(line[3:])
        return
    if line.startswith("### "):
        p = doc.add_paragraph(style="Heading 3")
        p.add_run(line[4:])
        return
    if line.startswith("- ") or line.startswith("* "):
        p = doc.add_paragraph(style="List Bullet")
        content = line[2:]
    else:
        p = doc.add_paragraph()
        content = line
    if content.startswith("> "):
        content = content[2:]
        p.style = "Quote"
    # Render Markdown emphasis cleanly instead of exposing literal asterisks.
    content = re.sub(r"\*\*(.+?)\*\*", r"\1", content)
    content = re.sub(r"(?<!\w)\*([^*]+?)\*(?!\w)", r"\1", content)
    pattern = re.compile(r"\[([^\]]+)\]\((https?://[^)]+)\)")
    last = 0
    for match in pattern.finditer(content):
        if match.start() > last:
            p.add_run(content[last:match.start()])
        add_hyperlink(p, match.group(1), match.group(2))
        last = match.end()
    if last < len(content):
        p.add_run(content[last:])
    for run in p.runs:
        run.font.name = "Arial"
        run.font.size = Pt(9.5)

def update_report():
    if not REPORT.exists():
        raise FileNotFoundError(REPORT)
    if not LITERATURE_MD.exists():
        raise FileNotFoundError(LITERATURE_MD)
    doc = Document(REPORT)
    existing = next((i for i, p in enumerate(doc.paragraphs) if MARKER in p.text), None)
    if existing is not None:
        # Remove the previous generated addendum (including its preceding page-break paragraph)
        # so reruns replace it instead of duplicating pages.
        start = max(0, existing - 1)
        for p in list(doc.paragraphs[start:]):
            p._element.getparent().remove(p._element)
    doc.add_page_break()
    marker = doc.add_paragraph()
    marker.add_run(MARKER).font.hidden = True
    for line in LITERATURE_MD.read_text(encoding="utf-8").splitlines():
        add_markdown_line(doc, line)
    doc.save(REPORT)
    print("Added/replaced 2020-2026 literature review and references [39]-[53].")

def add_slide(prs, title, bullets, fontsize=19):
    layout = prs.slide_layouts[1] if len(prs.slide_layouts) > 1 else prs.slide_layouts[0]
    slide = prs.slides.add_slide(layout)
    if slide.shapes.title:
        slide.shapes.title.text = title
        for p in slide.shapes.title.text_frame.paragraphs:
            for r in p.runs:
                r.font.name = "Aptos Display"
                r.font.size = PPTPt(26)
                r.font.bold = True
                r.font.color.rgb = PPTRGB(25, 55, 90)
    body = None
    for ph in slide.placeholders:
        if ph.placeholder_format.idx != 0 and hasattr(ph, "text_frame"):
            body = ph
            break
    if body is None:
        body = slide.shapes.add_textbox(Inches(0.7), Inches(1.5), Inches(11.7), Inches(5.3))
    tf = body.text_frame
    tf.clear()
    tf.word_wrap = True
    tf.margin_left = Inches(0.12)
    tf.margin_right = Inches(0.12)
    tf.margin_top = Inches(0.08)
    tf.margin_bottom = Inches(0.08)
    for i, item in enumerate(bullets):
        p = tf.paragraphs[0] if i == 0 else tf.add_paragraph()
        p.text = item
        p.level = 0
        p.space_after = PPTPt(11)
        p.font.name = "Aptos"
        p.font.size = PPTPt(fontsize)
        p.font.color.rgb = PPTRGB(45, 55, 65)
    return slide

def update_presentation():
    if not PRESENTATION.exists():
        raise FileNotFoundError(PRESENTATION)
    prs = Presentation(PRESENTATION)
    # The sources slide [39]-[46] is denser than the other slides; reduce its
    # font and paragraph spacing on reruns to prevent the final DOI line clipping.
    dense_source_slide = next((s for s in prs.slides
                               if s.shapes.title and s.shapes.title.text.strip() == "YENİ KAYNAKLAR | [39]–[46]"), None)
    if dense_source_slide is not None:
        for shape in dense_source_slide.placeholders:
            if shape.placeholder_format.idx != 0 and hasattr(shape, "text_frame"):
                for paragraph in shape.text_frame.paragraphs:
                    paragraph.space_after = PPTPt(5)
                    for run in paragraph.runs:
                        run.font.size = PPTPt(12)
        prs.save(PRESENTATION)
        print("Adjusted dense bibliography slide [39]-[46] for fit.")
        return
    if any(s.shapes.title and MARKER in s.shapes.title.text for s in prs.slides):
        print("Presentation already contains literature addendum; skipping append.")
        return
    add_slide(prs, "EK LİTERATÜR TARAMASI | 2020–2026", [
        "Mevcut kaynakçaya 15 yeni akademik çalışma eklendi: kaynak sayısı 38'den 53'e çıktı.",
        "Yeni yayınlar; hibrit PSO, 3B rota planlama, B-spline, gradyan tabanlı yerel iyileştirme, hareketli engeller ve enerji hedeflerini kapsıyor.",
        "En yakın çalışmalar: [18], [39], [43], [44], [46] ve [49].",
        "Araştırma konumlandırması, yeni çalışmaların sonuçlarını tekrar etmek yerine ortak deney ve güvenlik doğrulama çerçevesini açıklamalıdır."
    ], 20)
    add_slide(prs, "GLOBAL ARAMA: PSO VE HİBRİT META-SEZGİSEL YÖNTEMLER", [
        "[47] PSO ve GA fikirlerini birleştirerek doğrudan 3B İHA rota planlama problemi üzerinde çalışır.",
        "[46] HHPSO, parçacık değişkeni olarak kübik B-spline kontrol noktalarını kullanır.",
        "[49] Coyote–PSO hibriti, 3B kısıtlı İHA rotasını kübik B-spline ile yumuşatır.",
        "[48] SOS ve sinüs-kosinüs/PSO bileşenlerini birleştirir; [50] PSO'yu bakteriyel arama ve GA operatörleriyle destekler.",
        "[40], [41] ve [53] meta-sezgisel algoritmaların faydalarını ve yakınsama/yerel optimum sınırlamalarını derler."
    ], 18)
    add_slide(prs, "GRADYAN VE B-SPLINE: YÖRÜNGEYİ İYİLEŞTİRME", [
        "[18] Mesafe gradyanı ve L-BFGS tabanlı yerel planlama ile B-spline İHA rotalarını iyileştirir.",
        "[44] Görsel algı ve hareketli engelleri gradyan tabanlı B-spline yörünge optimizasyonuna bağlar (ICRA 2023).",
        "[39] Sabit kanatlı İHA için hareketli engel tahminini gradyan tabanlı çevrim içi yeniden planlamaya dahil eder.",
        "[43] Üç boyutlu engel modeli, geliştirilmiş potansiyel alan ve B-spline sınır eğrisini birleştirir.",
        "[19] (mevcut kaynakça) sabit kanatlı İHA için B-spline ve gradyan tabanlı çok aşamalı rota planlamayı ele alır."
    ], 18)
    add_slide(prs, "3B PLANLAMA, ÇOK AMAÇLI HEDEFLER VE ENERJİ", [
        "[45] Karmaşık ortamlarda sabit kanatlı İHA için enerji verimli 3B yol planlama yaklaşımını inceler.",
        "[42] Rota uzunluğu, güvenlik, görev ve diğer birbiriyle çatışabilen hedeflerin çok amaçlı yapısını tartışır.",
        "[52] 3B İHA planlamada geliştirilmiş yapay potansiyel alan ile çift yönlü RRT* kullanır.",
        "[51] Genetik algoritma ile geometrik engel kaçınma yaklaşımını görev rotası probleminde birleştirir.",
        "Bu yayınlar, enerji ve güvenliği tek bir basitleştirilmiş metrikle temsil etmemek gerektiğini gösterir."
    ], 18)
    add_slide(prs, "LİTERATÜRÜN GÖSTERDİĞİ ARAŞTIRMA BOŞLUKLARI", [
        "Global arama: PSO ve diğer meta-sezgisel yöntemlerde yerel optimum, yakınsama hızı ve hesaplama maliyeti.",
        "Yörünge uygulanabilirliği: geometrik düzgünlüğün gerçek zamanlı hız, ivme, jerk ve uçuş dinamiği sınırlarıyla karıştırılmaması.",
        "Dinamik ortam: hareketli engeller, algılama gecikmesi ve çevrim içi yeniden planlama.",
        "Güvenlik: yalnızca yoğun örnekleme değil, örnekler arasındaki eğri parçalarının da denetlenmesi.",
        "Enerji: rota uzunluğu tek başına enerji değildir; araç tipi, rüzgâr, hız, tırmanış ve itki modeli önemlidir."
    ], 18)
    add_slide(prs, "BU PROJENİN LİTERATÜRE GÖRE KONUMLANDIRILMASI", [
        "Global taslak: PSO ile engel farkındalıklı başlangıç rotası üretimi.",
        "Eğri temsili: kübik B-spline kontrol noktaları.",
        "Yerel iyileştirme: analitik gradyan kullanan L-BFGS-B.",
        "Bağımsız güvenlik kapısı: sürekli engel açıklığı sertifikasyonu ve kabul eşiği.",
        "Değerlendirme: eşleştirilmiş çoklu tohum deneyleri; rota uzunluğu, açıklık, düzgünlük ve işlem süresi.",
        "Sınır: sonuçlar simülasyon ve basitleştirilmiş enerji tahminidir; gerçek uçuş/aerodinamik optimum iddiası değildir."
    ], 18)
    add_slide(prs, "YENİ KAYNAKLAR | [39]–[46]", [
        "[39] Fu et al. (2024), Gradient-Based Online Replanning — doi.org/10.3390/app14188339",
        "[40] Jiang et al. (2024), Evolutionary Computation Survey — doi.org/10.1007/s10462-024-10913-0",
        "[41] Agrawal et al. (2024), Metaheuristic UAV Path Planning Review — doi.org/10.1139/dsa-2023-0093",
        "[42] Quadt et al. (2024), Multi-Objective UAV Path Planning Review — doi.org/10.3390/drones8120769",
        "[43] Liu et al. (2024), 3D Potential Field + B-Spline — doi.org/10.1016/j.ast.2023.108763",
        "[44] Xu et al. (2023), Vision-Aided Gradient B-Spline — doi.org/10.1109/ICRA48891.2023.10160638",
        "[45] Aiello et al. (2022), Energy-Efficient 3D UAV Planning — doi.org/10.1007/s10846-022-01608-1",
        "[46] Lou et al. (2024), HHPSO for Quadcopters — doi.org/10.3390/drones8060221"
    ], 14)
    add_slide(prs, "YENİ KAYNAKLAR | [47]–[53]", [
        "[47] Deng et al. (2023), Improved PSO for 3D UAV Planning — doi.org/10.3390/math11091987",
        "[48] Xiong et al. (2023), Hybrid SOS + Sine-Cosine PSO — doi.org/10.3390/drones7100633",
        "[49] Gupta & Verma (2023), Hybrid Coyote–PSO + B-Spline — doi.org/10.1016/j.asoc.2023.110776",
        "[50] Yi et al. (2023), Hybrid PSO for 3D UAV Planning — doi.org/10.1504/IJBIC.2023.136105",
        "[51] Debnath et al. (2024), GA + Geometric Obstacle Avoidance — doi.org/10.3390/drones8070302",
        "[52] Huang et al. (2024), 3D APF + Bidirectional RRT* — doi.org/10.3390/drones8120760",
        "[53] Meng et al. (2025), Comprehensive UAV Path Planning Review — doi.org/10.3390/drones9050376"
    ], 14)
    prs.save(PRESENTATION)
    print(f"Added 8 literature slides. New slide count: {len(prs.slides)}")

def update_readme_counts():
    p = ROOT / "README.md"
    if not p.exists():
        return
    s = p.read_text(encoding="utf-8")
    s = s.replace("BibTeX](Kaynaklar/references.bib) (38 kaynak", "BibTeX](Kaynaklar/references.bib) (53 kaynak")
    s = s.replace("Nihai kaynakça 38 kayıttır", "Nihai kaynakça 53 kayıttır")
    s = s.replace("(1 kitap, 30 dergi makalesi, 4 bildiri, 2 tez, 1 çevrimiçi ön baskı; internet adresi oranı %2,6 < %20)", "(1 kitap, 44 dergi makalesi, 5 bildiri, 2 tez, 1 çevrimiçi ön baskı; internet adresi oranı %1,9 < %20)")
    s = s.replace("ve ücretsiz erişilebilir olacak şekilde seçilmiştir.", "ve her biri için DOI/yayınevi veya kurumsal kayıt bağlantısı verilmiştir; açık erişimli tam metni bulunan yayınların PDF'leri Kaynaklar klasörüne eklenir.")
    p.write_text(s, encoding="utf-8")

def main():
    update_report()
    update_presentation()
    update_readme_counts()
    if REPORT_PDF.exists():
        REPORT_PDF.unlink()
    subprocess.run(["libreoffice", "--headless", "--convert-to", "pdf", "--outdir", str(REPORT_PDF.parent), str(REPORT)], check=True)
    print(f"Updated report, presentation and PDF: {REPORT_PDF}")

if __name__ == "__main__":
    main()
