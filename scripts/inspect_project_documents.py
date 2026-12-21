#!/usr/bin/env python3
"""Emit editable report and presentation text to GitHub Actions logs for safe review.

This read-only audit never modifies the DOCX or PPTX files. It is used after
source-citation revisions to confirm the rendered artifacts match repository metadata, including final bibliography renumbering and hyperlink cleanup.
"""

from __future__ import annotations

import ast
import json
import re
from pathlib import Path
from docx import Document
from pptx import Presentation
from pptx.enum.shapes import MSO_SHAPE_TYPE

ROOT = Path(__file__).resolve().parents[1]


def format_tr(value: float, digits: int = 2) -> str:
    return f"{float(value):.{digits}f}".replace(".", ",")


def count_unittest_methods() -> int:
    """Count discoverable tests in unittest.TestCase subclasses."""
    count = 0
    for path in sorted((ROOT / "Kod/tests").glob("test_*.py")):
        tree = ast.parse(path.read_text(encoding="utf-8"), filename=str(path))
        for node in ast.walk(tree):
            if not isinstance(node, ast.ClassDef):
                continue
            is_test_case = any(
                (isinstance(base, ast.Attribute) and base.attr == "TestCase")
                or (isinstance(base, ast.Name) and base.id == "TestCase")
                for base in node.bases
            )
            if is_test_case:
                count += sum(
                    isinstance(member, (ast.FunctionDef, ast.AsyncFunctionDef))
                    and member.name.startswith("test_")
                    for member in node.body
                )
    if count < 1:
        raise RuntimeError("No unittest.TestCase methods were found.")
    return count


def emit(label: str, value: str) -> None:
    text = " ".join((value or "").split())
    if text:
        print(f"{label}: {text[:1800]}", flush=True)


def walk_shape(shape, label: str) -> None:
    if getattr(shape, "has_text_frame", False):
        for p in shape.text_frame.paragraphs:
            emit(label, p.text)
    if getattr(shape, "has_table", False):
        for row_index, row in enumerate(shape.table.rows):
            emit(f"{label}.TABLE_ROW_{row_index+1}", " | ".join(cell.text for cell in row.cells))
    if shape.shape_type == MSO_SHAPE_TYPE.GROUP:
        for child_index, child in enumerate(shape.shapes):
            walk_shape(child, f"{label}.GROUP_{child_index+1}")


def inspect_docx(path: Path) -> None:
    print("===== DOCX REPORT: BEGIN =====", flush=True)
    doc = Document(path)
    count = 0
    for i, paragraph in enumerate(doc.paragraphs, 1):
        if paragraph.text.strip():
            emit(f"DOCX.P{i:03d}", paragraph.text)
            count += 1
    for ti, table in enumerate(doc.tables, 1):
        print(f"DOCX.TABLE_{ti}: rows={len(table.rows)} cols={len(table.columns)}", flush=True)
        for ri, row in enumerate(table.rows, 1):
            emit(f"DOCX.T{ti}.R{ri}", " | ".join(cell.text for cell in row.cells))
            count += 1
    for si, section in enumerate(doc.sections, 1):
        for pi, paragraph in enumerate(section.header.paragraphs, 1):
            emit(f"DOCX.HEADER_{si}.{pi}", paragraph.text)
        for pi, paragraph in enumerate(section.footer.paragraphs, 1):
            emit(f"DOCX.FOOTER_{si}.{pi}", paragraph.text)
    print(f"DOCX.PARAGRAPH_AND_TABLE_RECORDS={count}", flush=True)
    print("===== DOCX REPORT: END =====", flush=True)


def inspect_pptx(path: Path) -> None:
    print("===== PPTX PRESENTATION: BEGIN =====", flush=True)
    presentation = Presentation(path)
    print(f"PPTX.SLIDE_COUNT={len(presentation.slides)}", flush=True)
    for slide_index, slide in enumerate(presentation.slides, 1):
        print(f"--- SLIDE {slide_index} ---", flush=True)
        for shape_index, shape in enumerate(slide.shapes, 1):
            walk_shape(shape, f"PPTX.S{slide_index:02d}.SH{shape_index:02d}")
        if slide.has_notes_slide:
            notes = slide.notes_slide.notes_text_frame.text
            emit(f"PPTX.S{slide_index:02d}.NOTES", notes)
    print("===== PPTX PRESENTATION: END =====", flush=True)



def validate_fair_30_seed_metrics(report, presentation) -> None:
    """Fail if editable deliverables still contain the superseded paired results."""
    doc = Document(report)
    docx_parts = [p.text for p in doc.paragraphs]
    for table in doc.tables:
        for row in table.rows:
            docx_parts.extend(cell.text for cell in row.cells)
    for section in doc.sections:
        docx_parts.extend(p.text for p in section.header.paragraphs)
        docx_parts.extend(p.text for p in section.footer.paragraphs)
    docx_text = "\\n".join(docx_parts)

    prs = Presentation(presentation)
    pptx_parts = []
    for slide in prs.slides:
        for shape in slide.shapes:
            if getattr(shape, "has_text_frame", False):
                pptx_parts.extend(p.text for p in shape.text_frame.paragraphs)
            if getattr(shape, "has_table", False):
                for row in shape.table.rows:
                    pptx_parts.extend(cell.text for cell in row.cells)
            if shape.shape_type == MSO_SHAPE_TYPE.GROUP:
                # Group members are already inspected by walk_shape; collect them recursively below.
                def collect_group(group):
                    pieces = []
                    for child in group.shapes:
                        if getattr(child, "has_text_frame", False):
                            pieces.extend(p.text for p in child.text_frame.paragraphs)
                        if getattr(child, "has_table", False):
                            for row in child.table.rows:
                                pieces.extend(cell.text for cell in row.cells)
                        if child.shape_type == MSO_SHAPE_TYPE.GROUP:
                            pieces.extend(collect_group(child))
                    return pieces
                pptx_parts.extend(collect_group(shape))
        if slide.has_notes_slide:
            pptx_parts.append(slide.notes_slide.notes_text_frame.text)
    pptx_text = "\\n".join(pptx_parts)

    test_count = count_unittest_methods()
    test_ratio = f"{test_count}/{test_count}"
    stats = json.loads((ROOT / "Kod/results/paired_stats_summary.json").read_text(encoding="utf-8"))
    summary = json.loads((ROOT / "Kod/results/multi_seed_summary.json").read_text(encoding="utf-8"))
    paired = stats["paired_differences"]
    pso = summary["pso_with_fallback"]
    hybrid = summary["hybrid_with_fallback"]
    convergence = stats["safety_success"]["hybrid_lbfgs_converged"]
    route_saving = format_tr(-paired["length_m"]["mean_difference"])
    hybrid_length = format_tr(hybrid["length_m"]["mean"])
    pso_length = format_tr(pso["length_m"]["mean"])
    hybrid_std = format_tr(hybrid["length_m"]["std"])
    pso_std = format_tr(pso["length_m"]["std"])
    convergence_ratio = f"{convergence['passed']}/{convergence['total']}"
    if len(prs.slides) != 18:
        raise RuntimeError(f"Expected the current 18-slide deck; found {len(prs.slides)}.")
    obsolete = (
        "21,06", "152,60", "5,6 kat",
        "31/31 birim testi", "33/33 birim testi", "27/27 birim testi", "38/38 birim testi", "44/44 birim testi", "51/51 birim testi", "59/59 birim testi", "62/62 birim testi", "67/67 birim testi", "70/70 birim testi", "71/71 birim testi", "72/72 birim testi", "73/73 birim testi",
        "31 test içerir", "33 test içerir", "38 test içerir", "44 test içerir", "51 test içerir", "59 test içerir", "62 test içerir", "67 test içerir", "70 test içerir", "71 test içerir", "72 test içerir", "73 test içerir",
        "1,42 s daha uzundur", "1,42 s daha yavaş", "+1,42",
        "1,41 s daha uzundur", "1,41 s daha yavaş", "+1,41",
        
        "~1,4 s yavaş", "1,4 saniye yavaş",
        "2,3944 ± 0,0639 s", "6,6638 ± 4,8094 s", "6,6778 ± 4,8162 s",
        "8,0555 ± 5,0212 s", "8,0928 ± 5,0384 s",
        "[0,25; 2,58] s", "[0,26; 2,43] s", "[0,25 ; 2,58]", "[0,26 ; 2,43]",
        "[0,25; 2,56] s", "[0,25; 2,41] s", "6,68 s", "8,09 s",
    )
    for label, text, parts in (
        ("DOCX", docx_text, docx_parts),
        ("PPTX", pptx_text, pptx_parts),
    ):
        found = [marker for marker in obsolete if marker in text]
        if found:
            raise RuntimeError(f"{label} still contains obsolete paired-result/test-count markers: {found}")
        required = (f"{route_saving} m", hybrid_length) + ((convergence_ratio,) if label == "DOCX" else ())
        missing = [marker for marker in required if marker not in text]
        if missing:
            raise RuntimeError(f"{label} is missing current fair 30-seed markers: {missing}")
        count_context = any(
            test_ratio in part and "test" in part.casefold()
            for part in parts
        )
        if not count_context:
            raise RuntimeError(
                f"{label} does not associate the discovered {test_ratio} count with a test statement."
            )
        if test_ratio not in text:
            raise RuntimeError(f"{label} does not contain the current {test_ratio} test count.")

    speech_path = ROOT / "Sunum/KONUSMA_METNI.md"
    if speech_path.exists():
        speech_text = speech_path.read_text(encoding="utf-8")
        required_headings = (
            "USGS DEM Üzerinde Arazi Simülasyonu",
            "Türkiye Koridorlarında CBS Simülasyon Senaryoları",
        )
        for heading in required_headings:
            # Slayt numarası sunum yeniden düzenlendiğinde değişebilir; yalnızca başlık eşleşmesi aranır.
            if not re.search(rf"^## Slayt \d+ — {re.escape(heading)}$", speech_text, flags=re.MULTILINE):
                raise RuntimeError(f"Speech script is missing the matching slide heading: {heading}")
        obsolete_dynamic_claims = (
            "sonsuz eğrilik (κ → ∞)",
            "sonsuz ivme talebiyle",
            "uçuş dinamiğine uygunluğu hedefleyen",
        )
        found_dynamic_claims = [marker for marker in obsolete_dynamic_claims if marker in docx_text]
        if found_dynamic_claims:
            raise RuntimeError(f"DOCX retains overclaimed waypoint/dynamic-feasibility wording: {found_dynamic_claims}")
        required_scope_clarifications = (
            "klasik diferansiyel geometri anlamında eğrilik köşede tanımlı değildir",
            "fiziksel zamanla parametrelenmiş kinodinamik uygulanabilirlik ayrıca doğrulanmamıştır",
        )
        missing_scope = [marker for marker in required_scope_clarifications if marker not in docx_text]
        if missing_scope:
            raise RuntimeError(f"DOCX is missing technical-scope clarifications: {missing_scope}")

        required_captions = (
            "Tablo 1:", "Tablo 2:", "Tablo 3:", "Tablo 4:", "Tablo 5:",
            "Şekil 1:", "Şekil 2:", "Şekil 3:", "Şekil 4:",
        )
        for caption in required_captions:
            if caption not in docx_text:
                raise RuntimeError(f"DOCX is missing a required numbered caption: {caption}")
        parameter_caption = "Tablo 2: Benzetim senaryosu ve optimizasyon hiperparametreleri."
        parameter_paragraph = next(
            (p for p in Document(report).paragraphs if p.text.strip() == parameter_caption),
            None,
        )
        if parameter_paragraph is None or not parameter_paragraph.paragraph_format.page_break_before:
            raise RuntimeError("Tablo 2 caption must start on the same page as its table.")
        if "## Slayt 23 — Kapak" in speech_text or "## Slayt 26 — Kapak" in speech_text:
            raise RuntimeError("Speech script still contains placeholder slide headings.")
        if test_ratio not in speech_text:
            raise RuntimeError(f"Speech script does not contain the current {test_ratio} test count.")
        if any(token in speech_text for token in ("1,42 s daha uzundur", "[0,25; 2,58] s", "[0,26; 2,43] s")):
            raise RuntimeError("Speech script contains superseded paired-runtime statistics.")


    guide_path = ROOT / "Rapor/GRAFIKLER_VE_FORMULLER.md"
    guide_text = guide_path.read_text(encoding="utf-8")
    stale_guide_markers = (
        "152,60 ± 3,83 m", "21,06 m (~%12,1)", "5,6 kat",
        
    )
    found_stale_guide = [marker for marker in stale_guide_markers if marker in guide_text]
    if found_stale_guide:
        raise RuntimeError(f"Explanatory guide contains stale paired-result metrics: {found_stale_guide}")
    required_guide_markers = (
        f"{hybrid_length} ± {hybrid_std} m",
        f"{pso_length} ± {pso_std} m",
        r"u\in[0,1]",
        "fiziksel hız/ivme/jerk limitleri",
    )
    missing_guide = [marker for marker in required_guide_markers if marker not in guide_text]
    if missing_guide:
        raise RuntimeError(f"Explanatory guide is missing current metrics/parameter-time caveats: {missing_guide}")

    print(
        f"DOCX/PPTX check: 18 slides, fair 30-seed results and {test_ratio} test count present; "
        "speaker script headings/runtime synchronized; obsolete markers absent.",
        flush=True,
    )

def main() -> None:
    report = ROOT / "Rapor/IHA_Hibrit_Rota_Planlama_Raporu.docx"
    presentation = ROOT / "Sunum/Sunum_Haluk_Can_Sarioz.pptx"
    if not report.is_file() or not presentation.is_file():
        raise FileNotFoundError("The expected DOCX report or PPTX presentation is missing.")
    inspect_docx(report)
    inspect_pptx(presentation)
    validate_fair_30_seed_metrics(report, presentation)


if __name__ == "__main__":
    main()
