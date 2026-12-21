#!/usr/bin/env python3
"""Rapor, sunum ve README'deki sayıları sonuç dosyalarıyla karşılaştırır.

Çalıştırma: python scripts/check_numeric_consistency.py
Bir sayı kayıtlı sonuç dosyasından farklıysa hata verir ve çıkış kodu 1 olur.
Gerekli paketler: python-docx, python-pptx.
"""
import csv
import json
import re
import sys
from pathlib import Path

from docx import Document
from pptx import Presentation

ROOT = Path(__file__).resolve().parents[1]
RES = ROOT / "Kod/results"


def jl(name):
    return json.loads((RES / name).read_text(encoding="utf-8"))


def tr(x, nd=2):
    return f"{x:.{nd}f}".replace(".", ",")


def norm(s):
    return s.replace("\u2212", "-").replace("\u00a0", " ")


def docx_text(path):
    d = Document(path)
    out = [p.text for p in d.paragraphs]
    for t in d.tables:
        for r in t.rows:
            out.extend(c.text for c in r.cells)
    return norm("\n".join(out))


def pptx_text(path):
    out = []

    def walk(shapes):
        for sh in shapes:
            if getattr(sh, "has_text_frame", False):
                out.append(sh.text_frame.text)
            if getattr(sh, "has_table", False) and sh.has_table:
                for r in sh.table.rows:
                    out.extend(c.text for c in r.cells)
            if getattr(sh, "shape_type", None) == 6:
                walk(sh.shapes)

    for s in Presentation(path).slides:
        walk(s.shapes)
        if s.has_notes_slide:
            out.append(s.notes_slide.notes_text_frame.text)
    return norm("\n".join(out))


def main():
    rep = docx_text(ROOT / "Rapor/IHA_Hibrit_Rota_Planlama_Raporu.docx")
    sld = pptx_text(ROOT / "Sunum/Sunum_Haluk_Can_Sarioz.pptx")
    rdm = norm((ROOT / "README.md").read_text(encoding="utf-8"))
    docs = {"rapor": rep, "sunum": sld, "README": rdm}
    speech_path = ROOT / "Sunum/KONUSMA_METNI.md"
    if speech_path.exists():
        docs["speech"] = norm(speech_path.read_text(encoding="utf-8"))
    errors = []

    def need(token, where, why):
        for w in where:
            if token not in docs[w]:
                errors.append(f"[{w}] '{token}' bulunamadı ({why})")

    # Tekil senaryo (seed = 42)
    sim = jl("sim_results.json")
    h, p, g = sim["hybrid_pso_grad"], sim["pure_pso"], sim["pure_gradient"]
    need(tr(h["length_m"]), ["rapor", "sunum", "README"], "hibrit rota uzunluğu")
    need(tr(h["max_curvature"], 4), ["rapor", "sunum", "README"], "hibrit maks. eğrilik")
    need(tr(p["max_turn_deg"]), ["rapor", "sunum", "README"], "PSO maks. dönüş")
    need(tr(g["length_m"]), ["rapor", "README"], "gradyan rota uzunluğu")
    need(tr(p["length_m"]), ["rapor", "README"], "PSO rota uzunluğu")
    need(str(h["lbfgs_meta"]["nit"]), ["rapor", "README"], "kayıtlı koşunun iterasyon sayısı")
    need(tr(h["time_s"], 3), ["rapor", "sunum"], "toplam süre")

    allopt = jl("all_optimizers_summary.json")
    need(tr(allopt["Sadece Gradyan (L-BFGS-B)"]["min_aciklik_10k_m"], 4), ["rapor", "sunum", "README"], "gradyan 10k açıklık")
    hyb_name = next(k for k in allopt if k.startswith("Hibrit (PSO + L-BFGS-B"))
    need(tr(allopt[hyb_name]["min_aciklik_10k_m"], 4), ["rapor", "sunum", "README"], "hibrit 10k açıklık")

    # 30 tohum
    ms = jl("multi_seed_summary.json")
    pf, hf = ms["pso_with_fallback"], ms["hybrid_with_fallback"]
    fark = pf["length_m"]["mean"] - hf["length_m"]["mean"]
    need(tr(pf["length_m"]["mean"]), ["rapor", "sunum", "README"], "PSO 30 tohum ort. uzunluk")
    need(tr(hf["length_m"]["mean"]), ["rapor", "sunum", "README"], "hibrit 30 tohum ort. uzunluk")
    need(tr(fark), ["rapor", "sunum", "README"], "30 tohum uzunluk farkı")
    need(tr(100 * fark / pf["length_m"]["mean"], 1), ["rapor", "sunum", "README"], "30 tohum yüzde fark")
    need(tr(hf["length_m"]["std"]), ["rapor", "README"], "hibrit SS")
    need(tr(pf["length_m"]["std"]), ["rapor", "README"], "PSO SS")
    need(tr(hf["max_curvature"]["mean"], 4), ["rapor", "README"], "30 tohum ort. eğrilik")
    need(tr(hf["first_attempt_pass_rate_pct"]), ["rapor", "sunum", "README"], "hibrit ilk deneme başarı")

    # Enerji
    en = jl("enerji_summary.json")
    c = en["cok_seed"]
    need(tr(c["pso_kJ_ort"]), ["rapor", "sunum", "README"], "PSO enerji")
    need(tr(c["hibrit_kJ_ort"]), ["rapor", "sunum", "README"], "hibrit enerji")
    need(tr(c["tasarruf_yuzde"], 1), ["rapor", "sunum", "README"], "enerji farkı %")
    tas = [d["tasarruf_yuzde"] for d in en["duyarlilik"]]
    need(tr(min(tas), 1), ["rapor"], "duyarlılık alt sınır")
    need(tr(max(tas), 1), ["rapor"], "duyarlılık üst sınır")
    s42 = en["seed_42"]
    need(tr(100 * (1 - s42["hibrit"]["enerji_J"] / s42["pso"]["enerji_J"]), 1), ["rapor", "sunum", "README"], "seed 42 enerji farkı")

    # Gerçek arazi
    ga = jl("gercek_arazi_summary.json")
    pso_terrain_passed = int(ga["pso"]["basarili"])
    terrain_trials = int(ga["pso"]["n"])
    need(f"{pso_terrain_passed}/{terrain_trials}", ["rapor", "README"], "arazi PSO başarı")
    if not any(token in docs["sunum"] for token in (
        f"{pso_terrain_passed}/{terrain_trials}",
        f"{terrain_trials} tohumun {pso_terrain_passed}'sinde",
        f"{terrain_trials} denemenin {pso_terrain_passed}'sinde",
        f"{pso_terrain_passed} güvenli rota",
    )):
        errors.append("[sunum] arazi PSO başarı oranı anlatım notlarında bulunamadı")
    need(f"{ga['hibrit']['basarili']}/{ga['hibrit']['n']}", ["rapor", "sunum", "README"], "arazi hibrit başarı")
    need(tr(ga["pso"]["uzunluk_km_ort"]), ["rapor", "README"], "arazi PSO uzunluk")
    need(tr(ga["hibrit"]["uzunluk_km_ort"]), ["rapor", "README"], "arazi hibrit uzunluk")

    # Rüzgâr farkındalıklı deney
    rz = jl("ruzgar_summary.json")["kosullar"]
    for k, v in rz.items():
        need(tr(v["A_sure_s_ort"]), ["rapor", "README"], f"rüzgâr {k} A süre")
        need(tr(v["B_sure_s_ort"]), ["rapor", "README"], f"rüzgâr {k} B süre")
        need(tr(abs(v["sure_farki_yuzde"])), ["rapor", "README"], f"rüzgâr {k} yüzde fark")
        if v["B_guvenli"] != 30:
            errors.append(f"rüzgâr {k}: B rotaları 30/30 güvenli değil")

    # L-BFGS-B iterasyon bütçesi deneyi
    ib = jl("iterasyon_butcesi_summary.json")
    for b, v in ib["butceler"].items():
        need(tr(v["uzunluk_m_ort"]), ["rapor", "README"], f"iterasyon bütçesi {b} uzunluk")
        need(tr(v["min_aciklik_m_ort"], 3), ["rapor", "README"], f"iterasyon bütçesi {b} açıklık")
    # The iteration-budget appendix is discussed in the report; it is not part of the 18-slide oral deck.
    need(tr(ib["pso_s_ort"]), ["rapor", "README"], "iterasyon bütçesi PSO süresi")

    # Eşleştirilmiş istatistik
    ps = jl("paired_stats_summary.json")["paired_differences"]
    need(tr(ps["length_m"]["mean_difference"]), ["rapor", "README"], "eşleştirilmiş rota farkı")
    need(tr(ps["minimum_clearance_m"]["mean_difference"]).lstrip("-"), ["rapor", "README"], "açıklık farkı")

    # Türkiye koridorları (BB ile kayıtlı sonuçlar): rapor tablosu
    cb = json.loads((ROOT / "CBS/cbs_corridor_results.json").read_text(encoding="utf-8"))
    csv_rows = list(csv.DictReader((ROOT / "CBS/cbs_corridor_results.csv").open(encoding="utf-8")))
    if len(csv_rows) != len(cb):
        errors.append("CBS JSON ve CSV satır sayısı farklı")
    for r, rc in zip(cb, csv_rows):
        if abs(float(rc["hybrid_length_km"]) - r["hybrid_length_km"]) > 1e-9:
            errors.append(f"CBS JSON/CSV uyuşmuyor: {r['scenario']}")
    lb = json.loads((ROOT / "CBS/cbs_corridor_results_lbfgs.json").read_text(encoding="utf-8"))
    mins = [r["min_clearance_km"] for r in lb]
    for r in lb:
        need(tr(r["hybrid_length_km"], 1) + " km", ["rapor"], f"Tablo 5 {r['scenario']} uzunluk")
        need(tr(r["max_curvature"], 4), ["rapor", "sunum"], f"Tablo 5 {r['scenario']} eğrilik")
        need(tr(r["hybrid_length_km"]) + " km", ["sunum"], f"slayt 15 {r['scenario']} uzunluk")
        need(tr(r["min_clearance_km"]) + " km (6 km", ["rapor"], f"Tablo 5 {r['scenario']} açıklık")
    # The browser-only L-BFGS demonstration is outside the talk-only slide sequence.
    if not all(r["safety_6km_met"] for r in lb):
        errors.append("web L-BFGS sonuçlarında 6 km şartı sağlanmayan koridor var")

    # Sayfa sayısı ifadeleri ve eski/çelişkili ifadeler
    for w, txt in docs.items():
        for bad in ("Salt Yapay Zeka", "Tablo 7"):
            if bad in txt:
                errors.append(f"[{w}] eski/hatalı ifade: {bad}")
    if re.search(r"30 tohumda[^.]{0,80}0,0209", rep):
        errors.append("[rapor] 0,0209 eğrilik 30 tohum sonucu gibi yazılmış (tekil seed 42 değeridir)")

    if errors:
        print("TUTARSIZLIK BULUNDU:")
        for e in errors:
            print(" -", e)
        sys.exit(1)
    print("OK: rapor, sunum ve README sayıları sonuç dosyalarıyla tutarlı.")


if __name__ == "__main__":
    main()
