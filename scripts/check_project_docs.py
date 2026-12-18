#!/usr/bin/env python3
"""Check consistency of the repository's project title, scope and UI labels."""

from __future__ import annotations

import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
TITLE = (
    "İnsansız Hava Araçları için Meta-Sezgisel ve Gradyan Tabanlı "
    "Hibrit Optimizasyon ile 3 Boyutlu Rota Planlama"
)
TITLE_ASCII = (
    "Insansiz Hava Araclari icin Meta-Sezgisel ve Gradyan Tabanli "
    "Hibrit Optimizasyon ile 3 Boyutlu Rota Planlama"
)


def read(path: str) -> str:
    return (ROOT / path).read_text(encoding="utf-8")


def notebook_source(cell: dict) -> str:
    source = cell.get("source", "")
    return "".join(source) if isinstance(source, list) else source


def main() -> int:
    errors: list[str] = []

    readme = read("README.md")
    if not readme.startswith(f"# {TITLE}"):
        errors.append("README.md does not start with the approved project title.")
    if "PSO global optimum garantisi vermez" not in readme:
        errors.append("README.md must state that PSO does not guarantee a global optimum.")
    if "Enerji modeli ana optimizasyon amaç fonksiyonunun parçası değildir" not in readme:
        errors.append("README.md must clarify that energy is not directly optimized.")
    if "Barzilai–Borwein (BB)" not in readme or "Python/Colab" not in readme or "`L-BFGS-B`" not in readme:
        errors.append("README.md must distinguish the browser BB demo from Python/Colab L-BFGS-B.")

    brief = read("Rapor/PROJE_KONUSU_VE_OZET.md")
    if TITLE not in brief:
        errors.append("The project topic summary does not contain the approved title.")
    if "aerodinamik doğrulama kapsam dışındadır" not in brief.lower():
        errors.append("The project summary must state that aerodynamic validation is out of scope.")
    if "Barzilai–Borwein (BB)" not in brief:
        errors.append("The project summary must identify the browser demo's BB method.")

    source_index = read("Kaynaklar/00_KAYNAK_DIZINI.txt")
    if TITLE_ASCII not in source_index:
        errors.append("The bibliography directory still has an inconsistent project title.")

    landing = read("index.html")
    if "Meta-Sezgisel ve Gradyan Optimizasyonu" not in landing:
        errors.append("index.html title is not aligned with the project terminology.")

    html = read("CBS/iha_turkiye_harita_rota_planlama.html")
    if 'option value="bb"' not in html:
        errors.append("The web demo solver option must use the explicit 'bb' key.")
    if 'option value="lbfgs"' in html and "lbfgsYon" not in html:
        errors.append("The web demo's lbfgs option must be backed by the L-BFGS two-loop implementation.")
    if "C² Optimum" in html or "yapay zekâ yöntemi." in html:
        errors.append("The web demo contains outdated or overstated terminology.")
    if "C² Sürekli" not in html or "Barzilai–Borwein (BB)" not in html:
        errors.append("The web demo's C² or BB terminology is missing.")

    notebook_path = ROOT / "Colab/IHA_Hibrit_Rota_Planlama_Colab.ipynb"
    try:
        notebook = json.loads(notebook_path.read_text(encoding="utf-8"))
        cells = notebook.get("cells", [])
        sources = [notebook_source(cell) for cell in cells]
        all_source = "\n".join(sources)
        if not sources or TITLE not in sources[0]:
            errors.append("The Colab notebook opening cell does not contain the approved title.")
        if 'PINNED_COMMIT = ""' not in all_source:
            errors.append("The Colab notebook must default to the latest main HEAD.")
        if "raw.githubusercontent.com/halukcansarioz/Uav-Hybrid-Path-Planning/main/CBS/" not in all_source:
            errors.append("The Colab notebook must download the current CBS HTML as fallback.")
        if "zlib.decompress" in all_source:
            errors.append("The Colab notebook still contains the stale compressed HTML fallback.")
    except (json.JSONDecodeError, OSError) as exc:
        errors.append(f"The Colab notebook is not valid readable JSON: {exc}")

    if errors:
        for error in errors:
            print(f"ERROR: {error}")
        return 1

    print("OK: Project title, scope, Colab and CBS terminology are consistent.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
