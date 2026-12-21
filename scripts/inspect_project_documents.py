#!/usr/bin/env python3
"""Read-only consistency audit for the final report and the oral slide deck."""

from __future__ import annotations

import json
import re
from pathlib import Path

from docx import Document
from pptx import Presentation

ROOT = Path(__file__).resolve().parents[1]
EXPECTED_SOURCE_NUMBERS = list(range(1, 50)) + [51, 52, 53]
DELETED_SOURCE_MARKERS = (
    "Hybrid Particle Swarm Optimisation Approach for 3D Path Planning",
    "Yi, Junkai",
    "yi2023hybridpso3d",
)


def load_source_inventory():
    bib_path = ROOT / "Kaynaklar/references.bib"
    bib = bib_path.read_text(encoding="utf-8")
    keys = re.findall(r"^\s*@\w+\s*\{\s*([^,\s]+)", bib, flags=re.MULTILINE)
    if len(keys) != 52 or len(set(keys)) != 52:
        raise RuntimeError(f"Expected 52 unique BibTeX entries; found {len(keys)}.")

    pdfs = sorted(
        p for p in (ROOT / "Kaynaklar").glob("*.pdf")
        if re.match(r"^(\d+)[_-]", p.name)
    )
    numbers = [int(re.match(r"^(\d+)[_-]", p.name).group(1)) for p in pdfs]
    if len(pdfs) != 52 or sorted(numbers) != EXPECTED_SOURCE_NUMBERS:
        raise RuntimeError(
            f"PDF inventory mismatch: {len(pdfs)} files, numbers={sorted(numbers)}."
        )
    if any(marker.casefold() in bib.casefold() for marker in DELETED_SOURCE_MARKERS):
        raise RuntimeError("Deleted source 50 is still present in references.bib.")
    print("SOURCE INVENTORY: 52 unique BibTeX records ↔ 52 numbered PDFs; source 50 absent.")
    for number, pdf in zip(EXPECTED_SOURCE_NUMBERS, sorted(pdfs, key=lambda p: int(re.match(r"^(\d+)[_-]", p.name).group(1)))):
        print(f"SOURCE [{number:02d}]: {pdf.name}")


def docx_text(document):
    parts = [p.text for p in document.paragraphs]
    for table in document.tables:
        for row in table.rows:
            parts.extend(cell.text for cell in row.cells)
    for section in document.sections:
        parts.extend(p.text for p in section.header.paragraphs)
        parts.extend(p.text for p in section.footer.paragraphs)
    return "\n".join(parts)


def validate_report(path):
    doc = Document(path)
    text = docx_text(doc)
    if any(marker.casefold() in text.casefold() for marker in DELETED_SOURCE_MARKERS):
        raise RuntimeError("DOCX report still contains the deleted source 50.")
    if re.search(r"\[\s*50\s*\]", text):
        raise RuntimeError("DOCX report still cites source [50].")
    if re.search(r"\b(?:53 kaynak|53 akademik kaynak|44 dergi makalesi|42 PDF dosyası)\b", text, re.I):
        raise RuntimeError("DOCX report contains superseded bibliography totals.")
    if re.search(r"\b\d+/\d+\s+birim testi\b", text, re.I):
        raise RuntimeError("DOCX report still claims an obsolete unit-test total.")
    print(f"DOCX REPORT: {len(doc.paragraphs)} body paragraphs, {len(doc.tables)} tables.")
    for paragraph in doc.paragraphs:
        if any(word in paragraph.text.casefold() for word in ("kaynakça", "references")):
            print("DOCX BIBLIOGRAPHY HEADING:", paragraph.text.strip())
    for i, paragraph in enumerate(doc.paragraphs, 1):
        if any(marker.casefold() in paragraph.text.casefold() for marker in ("Yöntem", "sonuç", "sınırlılık", "kaynakça")):
            print(f"DOCX P{i:03d}: {' '.join(paragraph.text.split())[:600]}")


def validate_presentation(path):
    prs = Presentation(path)
    if len(prs.slides) != 18:
        raise RuntimeError(f"The presentation must contain 18 oral slides only; found {len(prs.slides)}.")
    text_parts = []
    notes_missing = []
    print("PPTX SLIDE COUNT:", len(prs.slides))
    for number, slide in enumerate(prs.slides, 1):
        visible = []
        for shape in slide.shapes:
            if getattr(shape, "has_text_frame", False):
                visible.append(shape.text_frame.text)
            if getattr(shape, "has_table", False):
                visible.extend(cell.text for row in shape.table.rows for cell in row.cells)
        slide_text = "\n".join(visible)
        notes = slide.notes_slide.notes_text_frame.text if slide.has_notes_slide else ""
        if not notes.strip():
            notes_missing.append(number)
        text_parts.extend([slide_text, notes])
        print(f"SLIDE {number:02d}: {' | '.join(slide_text.split())[:900]}")
        print(f"SLIDE {number:02d} SPEAKER NOTES: {' '.join(notes.split())[:1600]}")
    whole = "\n".join(text_parts)
    if any(marker.casefold() in whole.casefold() for marker in DELETED_SOURCE_MARKERS):
        raise RuntimeError("PPTX still contains the deleted source 50.")
    if re.search(r"\[\s*50\s*\]", whole):
        raise RuntimeError("PPTX still cites source [50].")
    if any(token in whole for token in ("74/74", "71/71 birim testi", "53 kaynak", "42 PDF dosyası")):
        raise RuntimeError("PPTX contains stale source or test-count wording.")
    if notes_missing:
        raise RuntimeError(f"Speaker notes are missing from slides: {notes_missing}.")
    print("PPTX CHECK: 18 talk slides; every slide has speaker notes; source 50 absent.")


def main():
    load_source_inventory()
    report = ROOT / "Rapor/IHA_Hibrit_Rota_Planlama_Raporu.docx"
    pdf = ROOT / "Rapor/IHA_Hibrit_Rota_Planlama_Raporu.pdf"
    presentation = ROOT / "Sunum/Sunum_Haluk_Can_Sarioz.pptx"
    if not report.is_file() or not pdf.is_file() or not presentation.is_file():
        raise FileNotFoundError("DOCX report, PDF report or PPTX presentation is missing.")
    validate_report(report)
    validate_presentation(presentation)
    stats = json.loads((ROOT / "Kod/results/paired_stats_summary.json").read_text(encoding="utf-8"))
    difference = stats["paired_differences"]["total_pipeline_time_s"]["mean_difference"]
    print(f"STATISTICS SOURCE OF TRUTH: n={stats['analysis']['n_pairs']}, paired runtime difference={difference:.4f} s.")
    print("DOCUMENT AUDIT: passed.")


if __name__ == "__main__":
    main()
