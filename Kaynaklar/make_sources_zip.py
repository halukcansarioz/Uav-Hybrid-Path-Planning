#!/usr/bin/env python3
"""Download the five publisher-hosted open-access PDFs in the current bibliography.

Run from any directory:
    python Kaynaklar/make_sources_zip.py
Only records listed in source_download_manifest.csv are downloaded and packaged.
"""
from __future__ import annotations

import csv
import sys
import urllib.request
import zipfile
from datetime import datetime, timezone
from pathlib import Path

SOURCE_DIR = Path(__file__).resolve().parent
REPO_ROOT = SOURCE_DIR.parent
MANIFEST = SOURCE_DIR / "source_download_manifest.csv"
PDF_DIR = SOURCE_DIR / "PDF_Acik_Erisim"
PACKAGE_DIR = SOURCE_DIR / "Paketler"
PACKAGE_PATH = PACKAGE_DIR / "IHA_Proje_Kaynaklari_Acik_Erisim.zip"
STATUS_PATH = SOURCE_DIR / "INDIRME_DURUMU.txt"

PACKAGE_DOCS = [
    "README_PAKET.md",
    "00_KAYNAK_DIZINI.txt",
    "references.bib",
    "01_KAYNAK_DOGRULAMA_RAPORU.md",
    "02_RAPOR_VE_SUNUM_KAYNAK_KULLANIM_REHBERI.md",
    "source_download_manifest.csv",
]


def load_manifest() -> list[dict[str, str]]:
    if not MANIFEST.is_file():
        raise FileNotFoundError(f"Kaynak manifesti bulunamadı: {MANIFEST}")
    with MANIFEST.open("r", encoding="utf-8-sig", newline="") as handle:
        rows = list(csv.DictReader(handle))
    required = {"reference_no", "title", "year", "pdf_url", "filename"}
    if not rows or not required.issubset(rows[0]):
        raise ValueError(f"Manifest sütunları eksik. Gerekli sütunlar: {sorted(required)}")
    if len(rows) != 5:
        raise ValueError(f"Beklenen açık erişimli PDF sayısı 5; manifestte {len(rows)} kayıt var.")
    filenames = [row["filename"] for row in rows]
    if len(set(filenames)) != len(filenames):
        raise ValueError("Manifestte aynı PDF dosya adı birden fazla kez kullanılmış.")
    return rows


def download_pdf(row: dict[str, str]) -> tuple[Path, int]:
    filename = Path(row["filename"]).name
    if filename != row["filename"] or not filename.lower().endswith(".pdf"):
        raise ValueError(f"Güvenli olmayan PDF dosya adı: {row['filename']}")
    target = PDF_DIR / filename
    request = urllib.request.Request(
        row["pdf_url"],
        headers={
            "User-Agent": "Mozilla/5.0 (compatible; AcademicReferenceDownloader/1.0)",
            "Accept": "application/pdf,*/*;q=0.8",
        },
    )
    with urllib.request.urlopen(request, timeout=90) as response:
        data = response.read()
        final_url = response.geturl()
        content_type = response.headers.get("Content-Type", "bilinmiyor")
    if not data.startswith(b"%PDF-"):
        raise ValueError(
            f"Sunucu PDF yerine farklı içerik döndürdü "
            f"(Content-Type: {content_type}, URL: {final_url})"
        )
    if len(data) < 5_000:
        raise ValueError(f"PDF beklenenden küçük ({len(data)} bayt): {final_url}")
    target.write_bytes(data)
    return target, len(data)


def write_status(lines: list[str], success: bool) -> None:
    header = [
        "AÇIK ERİŞİMLİ PDF İNDİRME DURUMU",
        f"Kontrol zamanı (UTC): {datetime.now(timezone.utc).isoformat(timespec='seconds')}",
        f"Sonuç: {'BAŞARILI' if success else 'EKSİK / BAŞARISIZ'}",
        "",
    ]
    STATUS_PATH.write_text("\n".join(header + lines) + "\n", encoding="utf-8")


def create_package(rows: list[dict[str, str]]) -> None:
    PACKAGE_DIR.mkdir(parents=True, exist_ok=True)
    with zipfile.ZipFile(PACKAGE_PATH, "w", compression=zipfile.ZIP_DEFLATED) as archive:
        for row in rows:
            pdf_path = PDF_DIR / row["filename"]
            archive.write(pdf_path, f"PDF_Acik_Erisim/{pdf_path.name}")
        for name in PACKAGE_DOCS:
            file_path = SOURCE_DIR / name
            if file_path.is_file():
                archive.write(file_path, file_path.name)
            else:
                raise FileNotFoundError(f"Paket için gerekli dosya bulunamadı: {file_path}")
        status_copy = SOURCE_DIR / "INDIRME_DURUMU.txt"
        if status_copy.is_file():
            archive.write(status_copy, status_copy.name)


def main() -> int:
    rows = load_manifest()
    PDF_DIR.mkdir(parents=True, exist_ok=True)
    log: list[str] = []
    failures: list[str] = []
    downloaded: list[tuple[str, int]] = []

    for row in rows:
        label = f"[{row['reference_no']}] {row['title']} ({row['year']})"
        try:
            path, size = download_pdf(row)
            downloaded.append((path.name, size))
            log.append(f"OK | {label} | {path.name} | {size:,} bayt | {row['pdf_url']}")
            print(f"İNDİ: {path.name} ({size:,} bayt)")
        except Exception as exc:  # Continue to report every failed source.
            failures.append(label)
            log.append(f"HATA | {label} | {exc} | {row['pdf_url']}")
            print(f"İNDİRİLEMEDİ: {label} -> {exc}", file=sys.stderr)

    all_ok = len(downloaded) == len(rows) and not failures
    if all_ok:
        write_status(log + ["", f"Toplam: {len(downloaded)}/{len(rows)} PDF başarıyla indirildi."], True)
        create_package(rows)
        print(f"ZIP hazır: {PACKAGE_PATH}")
        print(f"PDF klasörü: {PDF_DIR}")
        return 0

    write_status(
        log + ["", f"Toplam: {len(downloaded)}/{len(rows)} PDF indirildi.", "Eksik kaynaklar yeniden denenmelidir."],
        False,
    )
    print(f"Tam paket oluşturulmadı. Durum dosyası: {STATUS_PATH}", file=sys.stderr)
    return 1


if __name__ == "__main__":
    raise SystemExit(main())
