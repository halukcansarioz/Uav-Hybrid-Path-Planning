#!/usr/bin/env python3
"""Validate source numbering, the Colab notebook and current talk/report assets."""

from __future__ import annotations

import json
import re
from pathlib import Path

from docx import Document
from pptx import Presentation

ROOT = Path(__file__).resolve().parents[1]
SOURCE_NUMBERS = list(range(1, 50)) + [51, 52, 53]
DELETED_SOURCE_MARKERS = (
    "Hybrid Particle Swarm Optimisation Approach for 3D Path Planning",
    "Yi, Junkai",
    "yi2023hybridpso3d",
)


def read(path: str) -> str:
    return (ROOT / path).read_text(encoding="utf-8")


def main() -> int:
    errors: list[str] = []
    readme = read("README.md")
    bib = read("Kaynaklar/references.bib")
    keys = re.findall(r"^\s*@\w+\s*\{\s*([^,\s]+)", bib, flags=re.MULTILINE)
    pdfs = [
        p for p in (ROOT / "Kaynaklar").glob("*.pdf")
        if re.match(r"^(\d+)[_-]", p.name)
    ]
    numbers = sorted(int(re.match(r"^(\d+)[_-]", p.name).group(1)) for p in pdfs)
    if len(keys) != 52 or len(set(keys)) != 52:
        errors.append(f"BibTeX must contain 52 unique entries; found {len(keys)}.")
    if len(pdfs) != 52 or numbers != SOURCE_NUMBERS:
        errors.append(f"PDF inventory mismatch: {len(pdfs)} files; source numbers={numbers}.")
    if any(marker.casefold() in bib.casefold() for marker in DELETED_SOURCE_MARKERS):
        errors.append("The deleted source 50 remains in the BibTeX file.")
    if "52 kaynak" not in readme or "[1]–[49] ve [51]–[53]" not in readme:
        errors.append("README bibliography total or numbering is not synchronized.")
    for marker in ("53 kaynak", "44 dergi makalesi", "42 PDF dosyası", "Ran 74 tests", "74/74"):
        if marker in readme:
            errors.append(f"README contains obsolete claim: {marker!r}.")
    for source_path in (
        "Rapor/PROJE_KONUSU_VE_OZET.md",
        "Rapor/GRAFIKLER_VE_FORMULLER.md",
        "Rapor/GELECEK_CALISMALAR_VE_DOGRULAMA_PLANI.md",
    ):
        if f"]({source_path})" in readme or f"\`{source_path}\`" in readme:
            errors.append(f"README links to absent supporting document: {source_path}.")

    notebook = json.loads(read("Colab/IHA_Hibrit_Rota_Planlama_Colab.ipynb"))
    if notebook.get("nbformat") != 4 or len(notebook.get("cells", [])) < 6:
        errors.append("Colab notebook structure is incomplete.")
    notebook_text = "\n".join(
        "".join(cell.get("source", [])) if isinstance(cell.get("source", []), list)
        else str(cell.get("source", ""))
        for cell in notebook.get("cells", [])
    )
    if any(marker.casefold() in notebook_text.casefold() for marker in DELETED_SOURCE_MARKERS):
        errors.append("Colab notebook contains the deleted source 50.")
    for marker in ("74/74", "Birim Test Paketi", "Kod/tests"):
        if marker in notebook_text:
            errors.append(f"Colab notebook contains obsolete test-suite reference: {marker!r}.")
    for cell in notebook.get("cells", []):
        if cell.get("cell_type") == "code" and cell.get("execution_count") is not None:
            errors.append("Colab notebook contains a stale executed-cell count.")
            break

    docx_path = ROOT / "Rapor/IHA_Hibrit_Rota_Planlama_Raporu.docx"
    pdf_path = ROOT / "Rapor/IHA_Hibrit_Rota_Planlama_Raporu.pdf"
    pptx_path = ROOT / "Sunum/Sunum_Haluk_Can_Sarioz.pptx"
    if not docx_path.exists() or not pdf_path.exists() or not pptx_path.exists():
        errors.append("One or more final report/presentation files are missing.")
    else:
        doc = Document(docx_path)
        doc_text = "\n".join(p.text for p in doc.paragraphs)
        if any(marker.casefold() in doc_text.casefold() for marker in DELETED_SOURCE_MARKERS):
            errors.append("DOCX report retains the deleted source 50.")
        if re.search(r"\[\s*50\s*\]", doc_text):
            errors.append("DOCX report cites source [50].")
        prs = Presentation(pptx_path)
        if len(prs.slides) != 18:
            errors.append(f"Presentation must contain only 18 talk slides; found {len(prs.slides)}.")
        all_deck_text = []
        for slide in prs.slides:
            all_deck_text.extend(
                shape.text_frame.text for shape in slide.shapes
                if getattr(shape, "has_text_frame", False)
            )
            if not slide.has_notes_slide or not slide.notes_slide.notes_text_frame.text.strip():
                errors.append("Every talk slide must include speaker notes.")
                break
            all_deck_text.append(slide.notes_slide.notes_text_frame.text)
        deck_text = "\n".join(all_deck_text)
        if any(marker.casefold() in deck_text.casefold() for marker in DELETED_SOURCE_MARKERS):
            errors.append("PPTX presentation retains the deleted source 50.")
        if re.search(r"\[\s*50\s*\]", deck_text):
            errors.append("PPTX presentation cites source [50].")
        if any(marker in deck_text for marker in ("74/74", "53 kaynak", "42 PDF dosyası")):
            errors.append("PPTX presentation contains obsolete source/test counts.")

    if errors:
        print("\n".join(f"ERROR: {error}" for error in errors))
        return 1

    print("OK: 52 BibTeX entries and 52 PDFs use source numbers [1]-[49], [51]-[53].")
    print("OK: source 50 is absent; Colab notebook, DOCX report and 18-slide oral deck are synchronized.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
