#!/usr/bin/env python3
"""Check consistency of the repository's project title, scope and UI labels."""

from __future__ import annotations

import ast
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


def count_unittest_methods() -> int:
    """Count discoverable test methods defined on unittest.TestCase subclasses."""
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
    return count


def main() -> int:
    errors: list[str] = []

    readme = read("README.md")
    test_count = count_unittest_methods()
    expected_ci_line = f"`Ran {test_count} tests — OK` (`{test_count}/{test_count}`)"
    if f"altındaki {test_count} birim testinin" not in readme:
        errors.append("README.md unit-test total does not match unittest.TestCase discovery.")
    if f"{test_count}/{test_count} OK — CI doğrulaması" not in readme:
        errors.append("README.md unit-test heading does not match unittest.TestCase discovery.")
    if expected_ci_line not in readme:
        errors.append("README.md latest CI test summary does not match unittest.TestCase discovery.")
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

    if (ROOT / "Kaynaklar/00_KAYNAK_DIZINI.txt").exists() and TITLE_ASCII not in read("Kaynaklar/00_KAYNAK_DIZINI.txt"):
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
        if f"{test_count}/{test_count} Birim Test Paketi" not in all_source:
            errors.append("The Colab notebook test-count label does not match the current test suite.")
        stale_output_cells = [
            index for index, cell in enumerate(cells)
            if cell.get("cell_type") == "code"
            and (cell.get("outputs") or cell.get("execution_count") is not None)
        ]
        if stale_output_cells:
            errors.append(
                "The Colab notebook contains cached outputs; clear them before publishing "
                f"(cells: {stale_output_cells})."
            )
        if "zlib.decompress" in all_source:
            errors.append("The Colab notebook still contains the stale compressed HTML fallback.")
    except (json.JSONDecodeError, OSError) as exc:
        errors.append(f"The Colab notebook is not valid readable JSON: {exc}")

    if errors:
        for error in errors:
            print(f"ERROR: {error}")
        return 1

    print(f"OK: Project title, scope, {test_count}/{test_count} unit tests, Colab and CBS terminology are consistent.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
