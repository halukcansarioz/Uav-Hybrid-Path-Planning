#!/usr/bin/env python3
"""Emit editable report and presentation text to GitHub Actions logs for safe review.

This read-only audit never modifies the DOCX or PPTX files. It is used after
source-citation revisions to confirm the rendered artifacts match repository metadata, including final bibliography renumbering and hyperlink cleanup.
"""

from __future__ import annotations

from pathlib import Path
from docx import Document
from pptx import Presentation
from pptx.enum.shapes import MSO_SHAPE_TYPE

ROOT = Path(__file__).resolve().parents[1]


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


def main() -> None:
    report = ROOT / "Rapor/IHA_Hibrit_Rota_Planlama_Raporu.docx"
    presentation = ROOT / "Sunum/Sunum_Haluk_Can_Sarioz.pptx"
    if not report.is_file() or not presentation.is_file():
        raise FileNotFoundError("The expected DOCX report or PPTX presentation is missing.")
    inspect_docx(report)
    inspect_pptx(presentation)


if __name__ == "__main__":
    main()
