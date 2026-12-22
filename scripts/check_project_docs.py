#!/usr/bin/env python3
"""Validate source numbering, the Colab notebook and report/presentation packages."""

from __future__ import annotations

import json
import re
import posixpath
import zipfile
import xml.etree.ElementTree as ET
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SOURCE_NUMBERS = list(range(1, 53))
DELETED_SOURCE_MARKERS = (
    "Hybrid Particle Swarm Optimisation Approach for 3D Path Planning",
    "Yi, Junkai",
    "yi2023hybridpso3d",
)
W_NS = "{http://schemas.openxmlformats.org/wordprocessingml/2006/main}"
A_NS = "{http://schemas.openxmlformats.org/drawingml/2006/main}"


def read(path: str) -> str:
    return (ROOT / path).read_text(encoding="utf-8")


def package_text(path: Path, members: tuple[str, ...]) -> str:
    """Read visible text directly from OOXML without optional third-party packages."""
    parts: list[str] = []
    with zipfile.ZipFile(path) as archive:
        names = set(archive.namelist())
        for member in members:
            if member not in names:
                continue
            root = ET.fromstring(archive.read(member))
            for node in root.iter():
                if node.tag in (W_NS + "t", A_NS + "t") and node.text:
                    parts.append(node.text)
    return "\n".join(parts)


def docx_paragraph_texts(path: Path) -> list[str]:
    """Return visible Word text per paragraph, joining text and hyperlink runs in order."""
    with zipfile.ZipFile(path) as archive:
        root = ET.fromstring(archive.read("word/document.xml"))
    return [
        "".join(node.text or "" for node in paragraph.iter(W_NS + "t"))
        for paragraph in root.iter(W_NS + "p")
    ]


def docx_table_rows(path: Path) -> list[list[list[str]]]:
    """Return Word table rows as cell text, preserving table/cell boundaries."""
    with zipfile.ZipFile(path) as archive:
        root = ET.fromstring(archive.read("word/document.xml"))
    tables: list[list[list[str]]] = []
    for table in root.iter(W_NS + "tbl"):
        rows: list[list[str]] = []
        for row in table.findall(W_NS + "tr"):
            cells: list[str] = []
            for cell in row.findall(W_NS + "tc"):
                cells.append("".join(node.text or "" for node in cell.iter(W_NS + "t")))
            rows.append(cells)
        tables.append(rows)
    return tables

def notes_slide_member(path: Path, slide_number: int) -> str | None:
    """Resolve a slide's notes XML through its OOXML relationship."""
    rel_path = f"ppt/slides/_rels/slide{slide_number}.xml.rels"
    with zipfile.ZipFile(path) as archive:
        if rel_path not in archive.namelist():
            return None
        root = ET.fromstring(archive.read(rel_path))
    for relation in root:
        if relation.attrib.get("Type", "").endswith("/notesSlide"):
            target = relation.attrib.get("Target", "")
            if target:
                return posixpath.normpath(posixpath.join("ppt/slides", target))
    return None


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

    if len(keys) != 55 or len(set(keys)) != 55:
        errors.append(f"BibTeX must contain 55 unique entries; found {len(keys)}.")
    if len(pdfs) != 52 or numbers != SOURCE_NUMBERS:
        errors.append(f"PDF inventory mismatch: {len(pdfs)} files; source numbers={numbers}.")
    if any(marker.casefold() in bib.casefold() for marker in DELETED_SOURCE_MARKERS):
        errors.append("The deleted source 50 remains in the BibTeX file.")

    # Bibliographic details for sources 11 and 14 were checked against their publisher PDFs.
    source_11_start = bib.find("@article{eren2024bibliometric,")
    source_11_end = bib.find(chr(10) + "}", source_11_start)
    source_14_start = bib.find("@article{gezer2024hucresel,")
    source_14_end = bib.find(chr(10) + "}", source_14_start)
    source_11 = bib[source_11_start:source_11_end + 2] if source_11_start >= 0 and source_11_end >= 0 else ""
    source_14 = bib[source_14_start:source_14_end + 2] if source_14_start >= 0 and source_14_end >= 0 else ""
    if "author  = {Eren, Tamer and Aksungur, Beyza Nur and Sever, Habibe" not in source_11:
        errors.append("Source 11 author order does not match the journal PDF.")
    if "pages   = {135--154}" not in source_14 or "year    = {2024}" not in source_14:
        errors.append("Source 14 year/page range does not match the publisher PDF.")
    if not (ROOT / "Kaynaklar/14_Gezer_2024_Hucresel_Genetik_Algoritma.pdf").is_file():
        errors.append("Source 14 PDF filename does not match its verified 2024 metadata.")
    if "55 kaynak" not in readme or "[1]–[55]" not in readme or "52" not in readme:
        errors.append("README bibliography total, local PDF count or numbering is not synchronized.")

    if "27 slayt" not in readme or "18 slaytlık sunum" in readme or "25 slayttır" in readme:
        errors.append("README presentation slide count is not synchronized to the 27-slide deck.")
    if "52 yerel PDF" not in readme or "bu üç kayıt için depoda yerel PDF bulunmaz" not in readme:
        errors.append("README must distinguish 52 local PDFs from three linked book records.")
    if "toplam PDF sayısı 52 makale/bildiri/tez + 3 kitap" in readme:
        errors.append("README incorrectly counts linked books as locally stored PDFs.")
    if not (ROOT / "GITHUB_ABOUT_DESCRIPTION.md").is_file():
        errors.append("README links to missing GITHUB_ABOUT_DESCRIPTION.md.")
    if not (ROOT / "Kod/tests/test_all.py").is_file():
        errors.append("The unittest regression suite is missing.")
    for marker in ("53 kaynak", "44 dergi makalesi", "42 PDF dosyası", "Ran 74 tests", "74/74"):
        if marker in readme:
            errors.append(f"README contains obsolete claim: {marker!r}.")
    for source_path in (
        "Rapor/PROJE_KONUSU_VE_OZET.md",
        "Rapor/GRAFIKLER_VE_FORMULLER.md",
        "Rapor/GELECEK_CALISMALAR_VE_DOGRULAMA_PLANI.md",
    ):
        if f"]({source_path})" in readme or f"`{source_path}`" in readme:
            errors.append(f"README links to absent supporting document: {source_path}.")

    notebook = json.loads(read("Colab/IHA_Hibrit_Rota_Planlama_Colab.ipynb"))
    if notebook.get("nbformat") != 4 or len(notebook.get("cells", [])) < 5:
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
            errors.append("Colab notebook contains stale executed-cell metadata.")
            break

    docx_path = ROOT / "Rapor/IHA_Hibrit_Rota_Planlama_Raporu.docx"
    pdf_path = ROOT / "Rapor/IHA_Hibrit_Rota_Planlama_Raporu.pdf"
    pptx_path = ROOT / "Sunum/Sunum_Haluk_Can_Sarioz.pptx"
    if not docx_path.exists() or not pdf_path.exists() or not pptx_path.exists():
        errors.append("One or more final report/presentation files are missing.")
    else:
        doc_text = package_text(docx_path, ("word/document.xml",))
        if any(marker.casefold() in doc_text.casefold() for marker in DELETED_SOURCE_MARKERS):
            errors.append("DOCX report retains the deleted source 50.")
        for marker in ("Toplam 38 kaynak", "38 kaynaklık temel literatür", "15 akademik çalışmayı", "53 kaynak", "42 PDF dosyası"):
            if marker in doc_text:
                errors.append(f"DOCX report contains obsolete bibliography claim: {marker!r}.")
        if "İterasyon sayılarının yorumu" not in doc_text:
            errors.append("DOCX report lacks the explanation of PSO/L-BFGS-B iteration semantics.")
        if "kabul edilmiş bir çözücü adımıdır" not in doc_text:
            errors.append("DOCX report lacks the distinction between accepted L-BFGS-B iterations and function evaluations.")
        for required_value in ("7,8163 ± 5,6384 s", "9,7260 ± 6,0389 s", "4,04 ± 0,11"):
            if required_value not in doc_text:
                errors.append(f"DOCX report is missing current result value: {required_value!r}.")
        for stale_value in ("5,1685 ± 3,7283 s", "6,2248 ± 3,8361 s", "4,04 ± 0,08"):
            if stale_value in doc_text:
                errors.append(f"DOCX report retains an obsolete result value: {stale_value!r}.")
        if "23 Aralık 2026" not in doc_text:
            errors.append("DOCX report cover/metadata is missing the 23 Aralık 2026 submission date.")
        if "Kaynakça 55 benzersiz kayıt içerir" not in doc_text:
            errors.append("DOCX report does not state the 55-record / 52-local-PDF bibliography split.")
        report_paragraphs = docx_paragraph_texts(docx_path)
        bib_start = next(
            (i for i, paragraph in enumerate(report_paragraphs)
             if paragraph.strip().startswith("[1] ")),
            len(report_paragraphs),
        )
        if not any(
            "Debnath ve arkadaşları [50]" in paragraph
            for paragraph in report_paragraphs[:bib_start]
        ):
            errors.append("Source [50] is listed but lacks an in-text citation before the bibliography.")
        report_bib_numbers = [
            int(match.group(1))
            for paragraph in report_paragraphs
            if (match := re.match(r"^\[(\d+)\]\s", paragraph.strip()))
        ]
        if report_bib_numbers != list(range(1, 56)):
            errors.append(
                f"DOCX bibliography numbering must be [1]-[55]; found {report_bib_numbers}."
            )
        report_tables = docx_table_rows(docx_path)
        wind_table = next(
            (table for table in report_tables
             if table and table[0] and table[0][0].strip() == "Rüzgâr koşulu"),
            None,
        )
        if wind_table is None or len(wind_table[0]) != 4:
            errors.append("Wind table must contain only its four evidence-backed columns.")
        elif wind_table[0] != [
            "Rüzgâr koşulu", "A: rüzgârsız (s)",
            "B: rüzgâr farkındalıklı (s)", "B−A (s, %)",
        ]:
            errors.append(f"Wind table headers are not synchronized: {wind_table[0]}.")
        hardware_table = next(
            (table for table in report_tables
             if table and table[0] and table[0][0].strip() == "Alt Sistem"),
            None,
        )
        if hardware_table is None or not any(
            len(row) >= 3 and row[0].strip() == "Eşlik Bilgisayarı"
            and "C++/NLopt hedef portu" in row[2]
            and "Python/SciPy L-BFGS-B" in row[2]
            for row in hardware_table
        ):
            errors.append("Hardware table must distinguish the proposed C++ port from the Python/SciPy prototype.")
        qualitative = next(
            (table for table in report_tables
             if table and table[0] and table[0][0].strip() == "Ölçüt"),
            None,
        )
        if qualitative is None or any(
            "global havzada başlar" in " ".join(row).casefold()
            for row in qualitative
        ):
            errors.append("Qualitative comparison table still overstates global-optimum behavior.")
        source14_paragraphs = docx_paragraph_texts(docx_path)
        if not any("10.17341/gazimmfd.1156817 • Erişim Bağlantısı" in paragraph for paragraph in source14_paragraphs):
            errors.append("Source 14 DOI and access hyperlink separator is missing.")
        pptx_text = package_text(
            pptx_path,
            tuple(
                [f"ppt/slides/slide{i}.xml" for i in range(1, 28)]
                + [f"ppt/notesSlides/notesSlide{i}.xml" for i in range(1, 28)]
            ),
        )
        if any(marker.casefold() in pptx_text.casefold() for marker in DELETED_SOURCE_MARKERS):
            errors.append("PPTX presentation retains the deleted source 50.")
        if any(marker in pptx_text for marker in ("74/74", "53 kaynak", "42 PDF dosyası")):
            errors.append("PPTX presentation contains obsolete source/test counts.")
        if "d_hedef" not in pptx_text or "N_ihlal" not in pptx_text:
            errors.append("PPTX slide 7 does not contain the corrected Turkish objective notation.")
        if "d_goal" in pptx_text or "N_viol" in pptx_text:
            errors.append("PPTX slide 7 retains obsolete English objective notation.")
        slide23_notes_member = notes_slide_member(pptx_path, 23)
        slide23_text = package_text(pptx_path, ("ppt/slides/slide23.xml",))
        slide23_notes_text = (
            package_text(pptx_path, (slide23_notes_member,))
            if slide23_notes_member else ""
        )
        if (
            "[46], [49], [50]" not in slide23_text
            or "GA tabanlı geometrik engel kaçınma" not in slide23_text
            or "[50]" not in slide23_notes_text
            or "Debnath" not in slide23_notes_text
        ):
            errors.append("PPTX slide 23 and its related speaker notes must cite source [50] accurately.")

    if errors:
        print("\n".join(f"ERROR: {error}" for error in errors))
        return 1

    print("OK: 55 unique BibTeX entries; 52 numbered local PDFs [1]-[52]; three linked books [53]-[55].")
    print("OK: Colab, DOCX report and oral-slide package are synchronized.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
