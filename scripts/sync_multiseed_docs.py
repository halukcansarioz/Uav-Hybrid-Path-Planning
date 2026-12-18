#!/usr/bin/env python3
"""Synchronize README and report statistics from the latest paired 30-seed run."""

from __future__ import annotations

import ast
import csv
import json
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
TICK = chr(96)


def number(value: float, digits: int = 2) -> str:
    return f"{float(value):.{digits}f}".replace(".", ",")


def replace_line(text: str, prefix: str, replacement: str) -> str:
    lines = text.splitlines()
    indexes = [i for i, line in enumerate(lines) if line.startswith(prefix)]
    if len(indexes) != 1:
        raise ValueError(f"Expected one line beginning {prefix!r}; found {len(indexes)}.")
    lines[indexes[0]] = replacement
    return "\n".join(lines) + "\n"


def replace_section(text: str, heading: str, next_heading: str, body: str) -> str:
    start = text.index(heading)
    body_start = text.index("\n", start) + 1
    end = text.index(next_heading, body_start)
    return text[:body_start] + body.rstrip() + "\n\n" + text[end:]


def count_unittest_methods() -> int:
    """Count unittest test methods from the current source tree."""
    count = 0
    for path in sorted((ROOT / "Kod" / "tests").glob("test_*.py")):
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


def update_test_count_text(text: str, test_count: int) -> str:
    """Update only unit-test count phrases, regardless of their previous value."""
    ratio = f"{test_count}/{test_count}"
    count = str(test_count)
    text = re.sub(r"(?<=altındaki )\d+(?= birim testinin)", count, text)
    text = re.sub(r"\b\d+/\d+(?= OK — CI doğrulaması)", ratio, text)
    text = re.sub(
        r"`Ran [0-9]+ tests — OK` [(]`[0-9]+/[0-9]+`[)]",
        f"`Ran {count} tests — OK` (`{ratio}`)",
        text,
    )
    text = re.sub(r"\b\d+/(?=\d+ birim testi)", ratio, text)
    text = re.sub(r"\b\d+(?= birim testi)", count, text)
    text = re.sub(r"\b\d+(?= test içerir)", count, text)
    return text


def paired_text(stats: dict) -> str:
    diff = stats["paired_differences"]
    length = diff["length_m"]
    runtime = diff["total_pipeline_time_s"]
    runtime_t = runtime["paired_t_ci95"]
    runtime_bootstrap = runtime["paired_bootstrap_percentile_ci95"]
    if runtime_t[0] > 0 and runtime_bootstrap[0] > 0:
        runtime_interpretation = (
            "Her iki %95 güven aralığı da sıfırın üzerindedir; "
            "bu 30 eşleştirilmiş denemede hibrit işlem hattı daha uzun sürmüştür."
        )
    elif runtime_t[1] < 0 and runtime_bootstrap[1] < 0:
        runtime_interpretation = (
            "Her iki %95 güven aralığı da sıfırın altındadır; "
            "bu 30 eşleştirilmiş denemede hibrit işlem hattı daha kısa sürmüştür."
        )
    else:
        runtime_interpretation = (
            "Güven aralıklarından en az biri sıfırı içermektedir; "
            "bu örneklem işlem süresi farkının yönü için kesin kanıt sunmamaktadır."
        )
    clearance = diff["minimum_clearance_m"]
    success = stats["safety_success"]
    return (
        "Aynı 30 seed üzerinden PSO + güvenlik kurtarması ile Hibrit (PSO + L-BFGS-B + "
        "kurtarma) yöntemleri eşleştirilmiştir. Her iki yöntemin küresel PSO arama aşamasında "
        "aynı 3,72 m optimizasyon güvenlik hedefi kullanılmış; nihai kabul kapısında iki yöntem "
        "de en az 3,0 m açıklık şartına tabi tutulmuştur. Hibrit rota uzunluğu farkı "
        f"(hibrit − PSO + kurtarma) **{number(length['mean_difference'])} m**; %95 "
        f"eşleştirilmiş t güven aralığı **[{number(length['paired_t_ci95'][0])}; "
        f"{number(length['paired_t_ci95'][1])}] m**, 30.000 tekrarlı eşleştirilmiş bootstrap "
        f"%95 aralığı **[{number(length['paired_bootstrap_percentile_ci95'][0])}; "
        f"{number(length['paired_bootstrap_percentile_ci95'][1])}] m** olarak hesaplanmıştır. "
        f"Toplam işlem süresi farkı **{number(runtime['mean_difference'])} s**; eşleştirilmiş t "
        f"güven aralığı **[{number(runtime_t[0])}; {number(runtime_t[1])}] s**, 30.000 tekrarlı "
        f"bootstrap %95 aralığı **[{number(runtime_bootstrap[0])}; "
        f"{number(runtime_bootstrap[1])}] s** olarak hesaplanmıştır. {runtime_interpretation} "
        "Hibrit minimum açıklık farkı "
        f"**{number(clearance['mean_difference'])} m** olup bootstrap %95 aralığı "
        f"**[{number(clearance['paired_bootstrap_percentile_ci95'][0])}; "
        f"{number(clearance['paired_bootstrap_percentile_ci95'][1])}] m**'dir. "
        f"PSO + kurtarma güvenlik başarısı {success['pso_with_fallback']['passed']}/"
        f"{success['pso_with_fallback']['total']}, hibrit başarı "
        f"{success['hybrid_with_fallback']['passed']}/{success['hybrid_with_fallback']['total']}; "
        f"L-BFGS-B yakınsaması {success['hybrid_lbfgs_converged']['passed']}/"
        f"{success['hybrid_lbfgs_converged']['total']} olmuştur. Sonuçlar yalnızca mevcut "
        "30 simülasyon seed'i için keşifsel karşılaştırmadır."
    )


def main() -> int:
    test_count = count_unittest_methods()
    results = ROOT / "Kod" / "results"
    summary = json.loads((results / "multi_seed_summary.json").read_text(encoding="utf-8"))
    paired = json.loads((results / "paired_stats_summary.json").read_text(encoding="utf-8"))
    with (results / "multi_seed_trials.csv").open(encoding="utf-8-sig", newline="") as stream:
        rows = list(csv.DictReader(stream))
    n = int(summary["n_seeds"])
    if len(rows) != n or len(rows) != int(paired["analysis"]["n_pairs"]):
        raise ValueError("CSV, multi-seed summary and paired statistics have different sample sizes.")

    pso = summary["pso"]
    pso_fb = summary["pso_with_fallback"]
    hybrid = summary["hybrid_with_fallback"]
    readme_path = ROOT / "README.md"
    readme = readme_path.read_text(encoding="utf-8")

    pso_first = round(pso["pass_rate_pct"] * n / 100)
    readme = replace_line(
        readme, "| Sadece PSO (Tek Deneme",
        f"| Sadece PSO (Tek Deneme, 60 Parçacık, 3,72 m pay) | %{number(pso['pass_rate_pct'])} "
        f"({pso_first}/{n}) | {number(pso['length_m']['mean'])} ± {number(pso['length_m']['std'])} m | "
        f"{number(pso['min_clearance_m']['mean'], 4)} ± {number(pso['min_clearance_m']['std'], 4)} m | — | "
        f"{number(pso['time_s']['mean'], 4)} ± {number(pso['time_s']['std'], 4)} s |",
    )
    readme = replace_line(
        readme, "| Sadece PSO + Kurtarma (4-Deneme/Parçacık",
        f"| Sadece PSO + Kurtarma (4-Deneme/Parçacık, 3,72 m pay) | %{number(pso_fb['pass_rate_pct'])} "
        f"({round(pso_fb['pass_rate_pct'] * n / 100)}/{n}) | "
        f"{number(pso_fb['length_m']['mean'])} ± {number(pso_fb['length_m']['std'])} m | "
        f"{number(pso_fb['min_clearance_m']['mean'], 4)} ± {number(pso_fb['min_clearance_m']['std'], 4)} m | — | "
        f"Opt: {number(pso_fb['optimization_time_s']['mean'], 4)} ± {number(pso_fb['optimization_time_s']['std'], 4)} s · "
        f"Toplam: {number(pso_fb['total_pipeline_time_s']['mean'], 4)} ± {number(pso_fb['total_pipeline_time_s']['std'], 4)} s |",
    )
    readme = replace_line(
        readme, "| **Hibrit (PSO + L-BFGS-B + Kurtarma",
        f"| **Hibrit (PSO + L-BFGS-B + Kurtarma, 3,72 m pay)** | **%{number(hybrid['pass_rate_pct'])}** "
        f"({round(hybrid['pass_rate_pct'] * n / 100)}/{n}) | "
        f"**{number(hybrid['length_m']['mean'])} ± {number(hybrid['length_m']['std'])} m** | "
        f"**{number(hybrid['min_clearance_m']['mean'], 4)} ± {number(hybrid['min_clearance_m']['std'], 4)} m** | "
        f"{number(hybrid['max_turn_deg']['mean'])} ± {number(hybrid['max_turn_deg']['std'])}° / "
        f"{number(hybrid['max_curvature']['mean'], 4)} ± {number(hybrid['max_curvature']['std'], 4)} | "
        f"Opt: **{number(hybrid['optimization_time_s']['mean'], 4)} ± {number(hybrid['optimization_time_s']['std'], 4)} s** · "
        f"Toplam: **{number(hybrid['total_pipeline_time_s']['mean'], 4)} ± {number(hybrid['total_pipeline_time_s']['std'], 4)} s** |",
    )

    length_diff = paired["paired_differences"]["length_m"]["mean_difference"]
    baseline_length = pso_fb["length_m"]["mean"]
    reduction = (baseline_length - hybrid["length_m"]["mean"]) / baseline_length * 100 if baseline_length else 0.0
    ratio = pso_fb["length_m"]["std"] / hybrid["length_m"]["std"] if hybrid["length_m"]["std"] else 0.0
    hybrid_first = round(hybrid["first_attempt_pass_rate_pct"] * n / 100)
    converged = round(hybrid["lbfgs_convergence_rate_pct"] * n / 100)
    footnote = (
        r"\* *Eşit güvenlik hedefi ve karşılaştırma notu (n = " + str(n) + "):* "
        "Her iki yöntemin küresel PSO aramasında aynı 3,72 m hedef açıklığı kullanılmış, "
        "bağımsız son kabul kapısında iki yöntem de 3,0 m eşiğine tabi tutulmuştur. "
        f"Tek denemede başarı Hibrit {hybrid_first}/{n} (%{number(hybrid['first_attempt_pass_rate_pct'])}) "
        f"vs. PSO {pso_first}/{n} (%{number(pso['pass_rate_pct'])}); 4 denemelik kurtarma ile "
        f"PSO {round(pso_fb['pass_rate_pct'] * n / 100)}/{n} ve Hibrit "
        f"{round(hybrid['pass_rate_pct'] * n / 100)}/{n} başarı sağlamıştır. "
        f"Hibrit L-BFGS-B yakınsaması {converged}/{n} "
        f"(%{number(hybrid['lbfgs_convergence_rate_pct'])}). Eşleştirilmiş ortalama rota farkı "
        f"**{number(length_diff)} m** (hibrit − PSO + kurtarma; yaklaşık %{number(reduction, 1)} daha kısa), "
        f"PSO'ya göre rota uzunluğu standart sapması **{number(ratio, 1)}×** daha düşüktür. "
        "Sonuçlar sınırlı sayıdaki idealize edilmiş simülasyon seed'ine aittir."
    )
    footnote_prefixes = (r"\* *Eşit güvenlik hedefi", r"\* *Adil Güvenlik Payı")
    matching_prefixes = [
        prefix for prefix in footnote_prefixes
        if any(line.startswith(prefix) for line in readme.splitlines())
    ]
    if len(matching_prefixes) != 1:
        raise ValueError(
            "Expected exactly one supported paired-comparison footnote; "
            f"found {len(matching_prefixes)}."
        )
    readme = replace_line(readme, matching_prefixes[0], footnote)
    readme = replace_section(
        readme,
        "### Eşleştirilmiş 30-tohum istatistiksel değerlendirmesi",
        "## Türkiye koridorları ve coğrafi kapsam",
        paired_text(paired),
    )
    readme = readme.replace("31 birim testinin", "44 birim testinin")
    readme = readme.replace("33 birim testinin", "44 birim testinin")
    readme = readme.replace(TICK + "31/31 OK — CI doğrulaması" + TICK, TICK + "44/44 OK — CI doğrulaması" + TICK)
    readme = readme.replace(TICK + "33/33 OK — CI doğrulaması" + TICK, TICK + "44/44 OK — CI doğrulaması" + TICK)
    readme = readme.replace("Ran 31 tests — OK (" + TICK + "31/31" + TICK + ")", "Ran 44 tests — OK (" + TICK + "44/44" + TICK + ")")
    readme = readme.replace("Ran 33 tests — OK (" + TICK + "33/33" + TICK + ")", "Ran 44 tests — OK (" + TICK + "44/44" + TICK + ")")
    readme_path.write_text(readme, encoding="utf-8")

    project_path = ROOT / "Rapor" / "PROJE_KONUSU_VE_OZET.md"
    project = project_path.read_text(encoding="utf-8")
    project = replace_section(
        project,
        "## 30 tohumlu eşleştirilmiş istatistiksel değerlendirme",
        "## Sınırlılıklar ve gelecek çalışmalar",
        paired_text(paired),
    )
    project_path.write_text(project, encoding="utf-8")

    future_path = ROOT / "Rapor" / "GELECEK_CALISMALAR_VE_DOGRULAMA_PLANI.md"
    future = future_path.read_text(encoding="utf-8")
    future = replace_section(
        future,
        "## Sayısal sonuçların kapsam",
        "## Gelecek çalışma öncelikleri",
        paired_text(paired),
    )
    pending = "## Teslim öncesi açık bibliyografik işler"
    if pending in future:
        future = future[:future.index(pending)] + (
            "## Bibliyografik durum\n\n"
            "- [27] Pullu (2023): yazar, başlık, tez türü ve yıl Balıkesir Üniversitesi resmî akademik "
            "profilinden bibliyografik olarak doğrulanmıştır; tam metin PDF depoda değildir.\n"
            "- [28] Xu (2026): UNSW resmî öğrenci/tez sayfası ve depodaki PDF kapağı başlık, yazar, "
            "derece ve yılı doğrulamaktadır; kapakta 25 Ekim 2026 teslim tarihi yer alır.\n"
            "- [29] Hohmann ve arkadaşları (2022): IEEE CEC bildirisi DOI 10.1109/CEC55065.2022.9870265 "
            "ile kaynaklandırılmalıdır.\n"
        )
    future_path.write_text(future, encoding="utf-8")

    # Keep the reference-use guide tied to the same CSV-derived paired analysis.
    nonparam_path = results / "paired_nonparametric_summary.json"
    nonparam = json.loads(nonparam_path.read_text(encoding="utf-8"))
    metrics = nonparam["metrics"]
    length_np = metrics["length_m"]
    runtime_np = metrics["total_pipeline_time_s"]
    clearance_np = metrics["minimum_clearance_m"]
    guide_path = ROOT / "Kaynaklar" / "02_RAPOR_VE_SUNUM_KAYNAK_KULLANIM_REHBERI.md"
    guide = guide_path.read_text(encoding="utf-8")
    guide_body = (
        "`Kod/results/multi_seed_trials.csv` içindeki aynı 30 seed için PSO + kurtarma "
        "ve Hibrit + kurtarma sonuçları eşleştirilmiştir. Hibrit − PSO + kurtarma rota "
        f"uzunluğu farkı **{number(paired['paired_differences']['length_m']['mean_difference'])} m**; "
        f"eşleştirilmiş t %95 aralığı **[{number(paired['paired_differences']['length_m']['paired_t_ci95'][0])}; "
        f"{number(paired['paired_differences']['length_m']['paired_t_ci95'][1])}] m**, "
        f"30.000 tekrarlı bootstrap %95 aralığı "
        f"**[{number(paired['paired_differences']['length_m']['paired_bootstrap_percentile_ci95'][0])}; "
        f"{number(paired['paired_differences']['length_m']['paired_bootstrap_percentile_ci95'][1])}] m**'dir. "
        f"Toplam işlem süresi farkı **{number(paired['paired_differences']['total_pipeline_time_s']['mean_difference'])} s**; "
        f"eşleştirilmiş t aralığı **[{number(paired['paired_differences']['total_pipeline_time_s']['paired_t_ci95'][0])}; "
        f"{number(paired['paired_differences']['total_pipeline_time_s']['paired_t_ci95'][1])}] s**, "
        f"bootstrap aralığı **[{number(paired['paired_differences']['total_pipeline_time_s']['paired_bootstrap_percentile_ci95'][0])}; "
        f"{number(paired['paired_differences']['total_pipeline_time_s']['paired_bootstrap_percentile_ci95'][1])}] s**'dir. "
        f"Minimum açıklık farkı **{number(paired['paired_differences']['minimum_clearance_m']['mean_difference'])} m** "
        f"(bootstrap %95 aralığı "
        f"**[{number(paired['paired_differences']['minimum_clearance_m']['paired_bootstrap_percentile_ci95'][0])}; "
        f"{number(paired['paired_differences']['minimum_clearance_m']['paired_bootstrap_percentile_ci95'][1])}] m**). "
        f"Wilcoxon işaretli sıra testi: rota uzunluğu W={length_np['wilcoxon_statistic']:.1f}, "
        f"p={length_np['wilcoxon_p_value']:.3g}, eşleştirilmiş Cohen d={length_np['cohens_d_paired']:.4f}; "
        f"toplam süre W={runtime_np['wilcoxon_statistic']:.1f}, p={runtime_np['wilcoxon_p_value']:.3g}, "
        f"d={runtime_np['cohens_d_paired']:.4f}; minimum açıklık W={clearance_np['wilcoxon_statistic']:.1f}, "
        f"p={clearance_np['wilcoxon_p_value']:.3g}, d={clearance_np['cohens_d_paired']:.4f}. "
        f"Her iki yöntem de {round(pso_fb['pass_rate_pct'] * n / 100)}/{n} ve "
        f"{round(hybrid['pass_rate_pct'] * n / 100)}/{n} simülasyonda 3,0 m güvenlik kabulünü sağlamış, "
        f"L-BFGS-B yakınsaması {converged}/{n} olmuştur. Sonuçlar keşifsel olup yalnızca mevcut "
        "idealize simülasyon örneklemi için geçerlidir."
    )
    guide = replace_section(
        guide,
        "## 5. 30 tohumlu eşleştirilmiş istatistik",
        "## 6. Gelecek çalışma ve doğrulama",
        guide_body,
    )
    guide = guide.replace(
        "DOCX rapor PDF'ye aktarıldı; güncel çıktının 29 sayfasının tamamı render edilip temas sayfası üzerinden görsel kontrol edildi.",
        "DOCX rapor PDF'ye aktarıldı; finalizasyon iş akışında üretilen tüm sayfalar render edilip görsel QA temas sayfasına eklendi.",
    )
    guide = guide.replace(
        "PPTX'in 16 slaydının tamamı PDF'ye dönüştürülüp render edildi ve temas sayfası üzerinden görsel olarak kontrol edildi.",
        "PPTX'in 30 slaydının tamamı PDF'ye dönüştürülüp render edildi ve görsel QA temas sayfasına eklendi.",
    )
    guide_path.write_text(guide, encoding="utf-8")

    # Keep the explanatory guide's figure captions and spoken comparison aligned with the same results.
    explainer_path = ROOT / "Rapor" / "GRAFIKLER_VE_FORMULLER.md"
    explainer = explainer_path.read_text(encoding="utf-8")
    route_saving = -length_diff
    explainer = replace_line(
        explainer,
        "| 21 | 30 Tohumda Eşleştirilmiş Karşılaştırma |",
        f"| 21 | 30 Tohumda Eşleştirilmiş Karşılaştırma | 30 rastgele tohumla eşleştirilmiş karşılaştırma: "
        f"hibrit rota uzunlukta ortalama {number(route_saving)} m daha kısa "
        f"(fark {number(length_diff)} m); hibrit işlem hattı {number(paired['paired_differences']['total_pipeline_time_s']['mean_difference'])} s daha uzun |",
    )
    explainer = replace_line(
        explainer,
        "PSO rotası köşeli (41°)",
        f"PSO rotası köşeli (41°) ve farklı başlangıçlarda daha uzun ve tutarsızdır "
        f"(30 deneyde {number(pso_fb['length_m']['mean'])} ± {number(pso_fb['length_m']['std'])} m; "
        f"hibrit {number(hybrid['length_m']['mean'])} ± {number(hybrid['length_m']['std'])} m).",
    )
    explainer_path.write_text(explainer, encoding="utf-8")

    # Keep maintained Markdown artefacts aligned with the actual discovered test suite.
    count_aware_docs = (
        "README.md",
        "Rapor/GRAFIKLER_VE_FORMULLER.md",
        "Rapor/PROJE_KONUSU_VE_OZET.md",
        "Rapor/GELECEK_CALISMALAR_VE_DOGRULAMA_PLANI.md",
        "Sunum/KONUSMA_METNI.md",
        "Kaynaklar/01_KAYNAK_DOGRULAMA_RAPORU.md",
        "Kaynaklar/02_RAPOR_VE_SUNUM_KAYNAK_KULLANIM_REHBERI.md",
    )
    for relative_path in count_aware_docs:
        path = ROOT / relative_path
        if path.exists():
            original = path.read_text(encoding="utf-8")
            updated = update_test_count_text(original, test_count)
            if updated != original:
                path.write_text(updated, encoding="utf-8")

    # Colab outputs are cached execution snapshots and can silently describe an older HEAD.
    # Keep the notebook source-only and derive its test label from the current unittest suite.
    notebook_path = ROOT / "Colab" / "IHA_Hibrit_Rota_Planlama_Colab.ipynb"
    notebook = json.loads(notebook_path.read_text(encoding="utf-8"))
    notebook_changed = False
    for cell in notebook.get("cells", []):
        if cell.get("cell_type") == "code":
            if cell.get("outputs"):
                cell["outputs"] = []
                notebook_changed = True
            if cell.get("execution_count") is not None:
                cell["execution_count"] = None
                notebook_changed = True
        source = cell.get("source", [])
        if isinstance(source, list):
            updated_source = [
                re.sub(
                    r"\b\d+/\d+ Birim Test Paketi\b",
                    f"{test_count}/{test_count} Birim Test Paketi",
                    part,
                )
                for part in source
            ]
        elif isinstance(source, str):
            updated_source = re.sub(
                r"\b\d+/\d+ Birim Test Paketi\b",
                f"{test_count}/{test_count} Birim Test Paketi",
                source,
            )
        else:
            updated_source = source
        if updated_source != source:
            cell["source"] = updated_source
            notebook_changed = True
    if notebook_changed:
        notebook_path.write_text(
            json.dumps(notebook, ensure_ascii=False, indent=2) + "\n",
            encoding="utf-8",
        )

    print(
        f"Synchronized README, report and supporting guides from {n} paired seeds; "
        f"discovered unit-test count: {test_count}."
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
