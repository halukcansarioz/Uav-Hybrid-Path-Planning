#!/usr/bin/env python3
"""Targeted final edits to the current DOCX report and 16-slide presentation."""

from __future__ import annotations

import json
import re
from pathlib import Path

from docx import Document
from docx.oxml import OxmlElement
from docx.text.paragraph import Paragraph
from pptx import Presentation

ROOT = Path(__file__).resolve().parents[1]
REPORT = ROOT / "Rapor/IHA_Hibrit_Rota_Planlama_Raporu.docx"
DECK = ROOT / "Sunum/Sunum_Haluk_Can_Sarioz.pptx"
STATS = ROOT / "Kod/results/paired_stats_summary.json"


def iter_cell_paragraphs(cell):
    yield from cell.paragraphs
    for table in cell.tables:
        for row in table.rows:
            for child in row.cells:
                yield from iter_cell_paragraphs(child)


def iter_doc_paragraphs(document):
    yield from document.paragraphs
    for table in document.tables:
        for row in table.rows:
            for cell in row.cells:
                yield from iter_cell_paragraphs(cell)
    for section in document.sections:
        yield from section.header.paragraphs
        yield from section.footer.paragraphs


def replace_text(paragraph, replacements):
    old = paragraph.text
    new = old
    for pattern, repl in replacements:
        new = re.sub(pattern, repl, new)
    if new == old:
        return False
    if paragraph.runs:
        paragraph.runs[0].text = new
        for run in paragraph.runs[1:]:
            run.text = ""
    else:
        paragraph.add_run(new)
    return True

def replace_phrase_across_runs(paragraph, old, new):
    """Replace text across one or more runs while retaining surrounding run formatting."""
    runs = paragraph.runs
    combined = "".join(run.text for run in runs)
    start = combined.find(old)
    if start < 0:
        return False

    end = start + len(old)
    cursor = 0
    first_index = last_index = None
    first_offset = last_offset = None
    for index, run in enumerate(runs):
        run_start = cursor
        run_end = cursor + len(run.text)
        if first_index is None and run_start <= start < run_end:
            first_index = index
            first_offset = start - run_start
        if run_start < end <= run_end:
            last_index = index
            last_offset = end - run_start
            break
        cursor = run_end

    if first_index is None or last_index is None:
        raise RuntimeError(f"Could not map target text to Word runs: {old}")

    prefix = runs[first_index].text[:first_offset]
    suffix = runs[last_index].text[last_offset:]
    if first_index == last_index:
        runs[first_index].text = prefix + new + suffix
    else:
        runs[first_index].text = prefix + new
        for run in runs[first_index + 1:last_index]:
            run.text = ""
        runs[last_index].text = suffix
    return True


# Keep the prose bibliography synchronized with the verified local thesis cover.
def update_xu_bibliography(document):
    marker = "Trajectory and Resource Scheduling Optimization for UAV-Enabled Communication Systems"
    matches = [p for p in iter_doc_paragraphs(document) if marker in p.text]
    if len(matches) != 1:
        raise RuntimeError(
            f"Expected one Xu bibliography paragraph in the DOCX; found {len(matches)}."
        )

    paragraph = matches[0]
    current = paragraph.text
    if "Master of Engineering (Telecommunications)" not in current:
        if not replace_phrase_across_runs(
            paragraph,
            "Master Thesis",
            "Master of Engineering (Telecommunications) Thesis",
        ):
            raise RuntimeError("Could not update the Xu thesis degree in the DOCX bibliography.")

    if "October 25, 2026" not in paragraph.text:
        if not replace_phrase_across_runs(
            paragraph,
            "Sydney.",
            "Sydney. Submitted October 25, 2026.",
        ):
            raise RuntimeError("Could not add the verified Xu thesis submission date to the DOCX bibliography.")

    if (
        "Master of Engineering (Telecommunications)" not in paragraph.text
        or "October 25, 2026" not in paragraph.text
    ):
        raise RuntimeError("Xu DOCX bibliography entry did not reach the verified cover metadata.")
    print("DOCX: Xu bibliography updated to Master of Engineering (Telecommunications), submitted October 25, 2026.")



def insert_before(anchor, text, style):
    element = OxmlElement("w:p")
    anchor._p.addprevious(element)
    paragraph = Paragraph(element, anchor._parent)
    paragraph.style = style
    paragraph.add_run(text)
    return paragraph


def fnum(x):
    return f"{x:.2f}".replace(".", ",")


def add_report_sections(document, stats):
    if any("Eşleştirilmiş İstatistiksel Ek Değerlendirme" in p.text for p in document.paragraphs):
        return

    ref_heading = None
    for p in document.paragraphs:
        if p.style.name.lower().startswith("heading") and any(
            word in p.text.casefold() for word in ("kaynakça", "kaynaklar", "references")
        ):
            ref_heading = p
            break
    if ref_heading is None:
        raise RuntimeError("Could not identify the bibliography heading in the DOCX report.")

    length = stats["paired_differences"]["length_m"]
    runtime = stats["paired_differences"]["total_pipeline_time_s"]
    clearance = stats["paired_differences"]["minimum_clearance_m"]
    success = stats["safety_success"]

    insert_before(ref_heading, "Eşleştirilmiş İstatistiksel Ek Değerlendirme (n = 30)", "Heading 1")
    insert_before(
        ref_heading,
        (
            "Aynı 30 seed için PSO + güvenlik kurtarması ile Hibrit (PSO + L-BFGS-B + kurtarma) "
            "sonuçları eşleştirilmiştir. Hibrit eksi PSO + kurtarma rota uzunluğu farkı "
            f"{fnum(length['mean_difference'])} m; %95 eşleştirilmiş t aralığı "
            f"[{fnum(length['paired_t_ci95'][0])}; {fnum(length['paired_t_ci95'][1])}] m ve "
            f"30.000 tekrarlı bootstrap %95 aralığı "
            f"[{fnum(length['paired_bootstrap_percentile_ci95'][0])}; "
            f"{fnum(length['paired_bootstrap_percentile_ci95'][1])}] m'dir."
        ),
        "Normal",
    )
    insert_before(
        ref_heading,
        (
            f"Toplam işlem süresi farkı {fnum(runtime['mean_difference'])} s olup bootstrap %95 aralığı "
            f"[{fnum(runtime['paired_bootstrap_percentile_ci95'][0])}; "
            f"{fnum(runtime['paired_bootstrap_percentile_ci95'][1])}] s sıfırı içerir; bu nedenle "
            "işlem süresinde net bir üstünlük gösterilmemektedir. Minimum açıklık farkı "
            f"{fnum(clearance['mean_difference'])} m (bootstrap %95 aralığı "
            f"[{fnum(clearance['paired_bootstrap_percentile_ci95'][0])}; "
            f"{fnum(clearance['paired_bootstrap_percentile_ci95'][1])}] m) olduğundan hibrit "
            "yöntemin ortalama açıklık payı daha dardır."
        ),
        "Normal",
    )
    insert_before(
        ref_heading,
        (
            f"Her iki yöntem de bu örneklemde {success['pso_with_fallback']['passed']}/30 ve "
            f"{success['hybrid_with_fallback']['passed']}/30 güvenli kabul almıştır. Hibrit "
            f"L-BFGS-B yakınsaması {success['hybrid_lbfgs_converged']['passed']}/30 "
            "(%93,33) olmuştur. Bu keşifsel analiz yalnızca mevcut 30 simülasyon seed'ini kapsar; "
            "gerçek uçuş başarısı, evrensel performans veya daha geniş senaryolara genelleme "
            "olarak yorumlanmamalıdır."
        ),
        "Normal",
    )

    insert_before(ref_heading, "Sınırlılıklar ve Gelecek Çalışmalar", "Heading 1")
    insert_before(
        ref_heading,
        (
            "USGS Jacksboro (Tennessee) DEM gerçek topoğrafik yükseklik verisi sağlasa da bu veri "
            "üzerindeki rota üretimi ve güvenlik analizi bilgisayar simülasyonudur. Türkiye CBS "
            "koridorları ile 6 km tampon/engel geometrileri sanal ve temsili senaryolardır; güncel "
            "NOTAM, resmî yasaklı hava sahası veya onaylı operasyonel uçuş koridoru olarak "
            "doğrulanmış değildir. Çalışma gerçek İHA uçuşu, uçuş izni veya emniyet sertifikasyonu "
            "iddiasında bulunmaz. Mevcut model gerçek araç dinamiği/6-DoF uçuş kontrolü, "
            "aerodinamik sürükleme, rüzgâr bozuntusu, GPS/sensör belirsizliği, dinamik engeller "
            "ve donanım uçuşunu kapsamamaktadır."
        ),
        "Normal",
    )
    insert_before(
        ref_heading,
        (
            "Gelecek çalışmalarda zaman parametreleştirme ile hız, ivme, jerk ve minimum dönüş "
            "yarıçapı kısıtlarını içeren kinodinamik model; rüzgâr, sensör/GPS belirsizliği ve "
            "dinamik engeller altında daha geniş Monte Carlo deneyleri; doğrulanmış resmî hava "
            "sahası verileri; Software-in-the-loop ve Hardware-in-the-loop doğrulaması; ardından "
            "yalnızca gerekli izinlerle kontrollü saha uçuşları ele alınmalıdır. Enerji tahmini ise "
            "motor-pervane performans haritası, aerodinamik sürükleme, rüzgâr ve batarya dinamikleri "
            "ile kalibre edilmelidir."
        ),
        "Normal",
    )


def update_docx(stats):
    doc = Document(REPORT)
    changed = 0
    for p in iter_doc_paragraphs(doc):
        # Narrow pattern: only the test-count phrase; do not change the 30-seed results.
        if replace_text(p, [(r"30/30(?=\s*birim\s+(?:ve\s+tutarlılık\s+)?test)", "31/31")]):
            changed += 1

    test_mentions = [
        p.text for p in iter_doc_paragraphs(doc)
        if "31/31" in p.text and "birim" in p.text.casefold()
    ]
    if not test_mentions:
        raise RuntimeError("DOCX unit test count was not updated to 31/31.")
    add_report_sections(doc, stats)
    update_xu_bibliography(doc)
    doc.save(REPORT)
    print(f"DOCX: updated {changed} test-count paragraph(s), added paired statistics and limitations.")


def set_shape_text(shape, value):
    if getattr(shape, "has_text_frame", False):
        shape.text_frame.text = value
        return True
    return False


def append_note(slide, note):
    frame = slide.notes_slide.notes_text_frame
    if note in frame.text:
        return
    p = frame.add_paragraph()
    p.text = note


def replace_slide_test_count(slide):
    """Change only the unit-test count token and preserve all run formatting."""
    changed = False

    def process_frame(frame):
        nonlocal changed
        for paragraph in frame.paragraphs:
            paragraph_text = paragraph.text
            if "birim" not in paragraph_text.casefold() or "test" not in paragraph_text.casefold():
                continue
            if "30/30" not in paragraph_text:
                continue
            run_changed = False
            for run in paragraph.runs:
                if "30/30" in run.text:
                    run.text = run.text.replace("30/30", "31/31")
                    run_changed = True
                    changed = True
            if not run_changed:
                raise RuntimeError(
                    "The 30/30 unit-test token spans multiple runs; refusing to reset paragraph styling."
                )

    def walk(shapes):
        for shape in shapes:
            if getattr(shape, "has_text_frame", False):
                process_frame(shape.text_frame)
            if getattr(shape, "shape_type", None) == 6:
                walk(shape.shapes)
            if getattr(shape, "has_table", False):
                for row in shape.table.rows:
                    for cell in row.cells:
                        process_frame(cell.text_frame)

    walk(slide.shapes)
    return changed


def set_slide_title(slide, title, search_text):
    title_shape = slide.shapes.title
    if title_shape is not None:
        if title_shape.text != title:
            title_shape.text = title
        return
    # The title may already have been corrected by a previous successful pass.
    for shape in slide.shapes:
        if getattr(shape, "has_text_frame", False) and title.casefold() in shape.text.casefold():
            return
    for shape in slide.shapes:
        if getattr(shape, "has_text_frame", False) and search_text.casefold() in shape.text.casefold():
            shape.text = title
            return
    raise RuntimeError(f"Could not find slide title target containing either current title or source label: {search_text}")


def replace_slide_label(slide, old_text, new_text):
    """Replace a short slide label without changing its existing font/style runs."""
    changed = False

    def process_frame(frame):
        nonlocal changed
        for paragraph in frame.paragraphs:
            combined = paragraph.text
            if old_text not in combined:
                continue
            if any(old_text in run.text for run in paragraph.runs):
                for run in paragraph.runs:
                    if old_text in run.text:
                        run.text = run.text.replace(old_text, new_text)
                        changed = True
            else:
                if not paragraph.runs:
                    raise RuntimeError(f"Label has no editable runs: {old_text}")
                paragraph.runs[0].text = combined.replace(old_text, new_text)
                for run in paragraph.runs[1:]:
                    run.text = ""
                changed = True

    def walk(shapes):
        for shape in shapes:
            if getattr(shape, "has_text_frame", False):
                process_frame(shape.text_frame)
            if getattr(shape, "shape_type", None) == 6:
                walk(shape.shapes)
            if getattr(shape, "has_table", False):
                for row in shape.table.rows:
                    for cell in row.cells:
                        process_frame(cell.text_frame)

    walk(slide.shapes)
    if not changed and not any(
        new_text in shape.text
        for shape in slide.shapes if getattr(shape, "has_text_frame", False)
    ):
        raise RuntimeError(f"Could not update slide label: {old_text}")


def update_pptx():
    prs = Presentation(DECK)
    if len(prs.slides) != 16:
        raise RuntimeError(f"Expected the latest 16-slide deck; found {len(prs.slides)}.")

    slide14 = prs.slides[13]
    slide15 = prs.slides[14]
    slide16 = prs.slides[15]

    set_slide_title(slide14, "USGS DEM Üzerinde Arazi Simülasyonu", "Gerçek Dağlarda Test")
    set_slide_title(slide15, "Türkiye Koridorlarında CBS Simülasyon Senaryoları", "Türkiye")
    replace_slide_label(slide14, "GERÇEK ARAZİ VERİSİ", "USGS DEM VERİSİYLE SİMÜLASYON")
    replace_slide_label(slide15, "TÜRKİYE KORİDOR DOĞRULAMASI", "TÜRKİYE CBS SENARYOLARI")

    if not replace_slide_test_count(slide16):
        if not any(
            "31/31" in shape.text and "birim" in shape.text.casefold()
            for shape in slide16.shapes if getattr(shape, "has_text_frame", False)
        ):
            raise RuntimeError("Could not update the slide 16 unit-test count to 31/31.")

    append_note(
        slide14,
        (
            "Kapsam notu: USGS Jacksboro (Tennessee) DEM gerçek topoğrafik yükseklik verisidir; "
            "rota üretimi ve 30 seed sonuçları bilgisayar simülasyonudur. Bu slayt gerçek İHA "
            "uçuşu, saha testi veya uçuş emniyeti sertifikasyonu göstermez. 900 m tavan ve "
            "50 m arazi açıklığı simülasyon parametreleridir."
        ),
    )
    append_note(
        slide15,
        (
            "Kapsam notu: Türkiye CBS koridorları ve 6 km tampon/engel geometrileri sanal ve "
            "temsili senaryolardır. Gerçek zamanlı NOTAM, resmî yasaklı hava sahası veya onaylı "
            "operasyonel uçuş koridoru olarak doğrulanmış değildir; gerçek uçuş testi yapılmamıştır."
        ),
    )
    append_note(
        slide16,
        (
            "Güncel Kod/tests paketi 31 test içerir. GitHub Actions matrisi Python 3.10, 3.11, "
            "3.12 ve 3.13 sürümlerini kapsar. 30 seed ifadesi ayrı simülasyon örneklem boyutudur; "
            "birim test sayısıyla karıştırılmamalıdır."
        ),
    )
    prs.save(DECK)
    print("PPTX: 16 slides; simulation titles and speaker notes updated; test count aligned to 31.")


def main():
    stats = json.loads(STATS.read_text(encoding="utf-8"))
    update_docx(stats)
    update_pptx()


if __name__ == "__main__":
    main()
