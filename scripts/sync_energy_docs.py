#!/usr/bin/env python3
"""Update energy-result prose and tables from Kod/results/enerji_summary.json."""

from __future__ import annotations

import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
RESULT = ROOT / "Kod" / "results" / "enerji_summary.json"


def fmt(value: float, digits: int = 2) -> str:
    return f"{float(value):.{digits}f}".replace(".", ",")


def replace_between(text: str, start: str, end: str, body: str) -> str:
    a = text.index(start)
    b = text.index(end, a + len(start))
    return text[:a] + start + "\n\n" + body.rstrip() + "\n\n" + text[b:]


def main() -> None:
    if not RESULT.exists():
        raise FileNotFoundError(f"Energy results are missing: {RESULT}")
    data = json.loads(RESULT.read_text(encoding="utf-8"))
    base = data["cok_seed"]
    sensitivity = data["duyarlilik"]
    savings = [float(item["tasarruf_yuzde"]) for item in sensitivity]
    low, high = min(savings), max(savings)
    n = int(base["n"])
    pso_mean, pso_sd = base["pso_kJ_ort"], base["pso_kJ_ss"]
    hybrid_mean, hybrid_sd = base["hibrit_kJ_ort"], base["hibrit_kJ_ss"]
    saving = float(base["tasarruf_yuzde"])
    better = int(base["hibritin_daha_az_harcadigi"])

    section = (
        "Enerji deneyi, aynı 30 seed ve iki yöntem için eşit 3,72 m PSO güvenlik hedefi "
        "ile dört denemelik kurtarma kuralını kullanır. Her seed'de iki yöntemin nihai "
        "rotası güvenlik kabulünden geçmeden enerji hesabına alınmaz. Model; seyir süresi, "
        "tırmanış ve viraj sonrası yeniden hızlanmayı kapsayan basitleştirilmiş bir tahmindir. "
        "Enerji terimi ana rota optimizasyon amaç fonksiyonuna doğrudan eklenmemiştir.\n\n"
        "| Yöntem | Enerji (kJ, Ort ± SS) |\n"
        "|---|---:|\n"
        f"| Sadece PSO + Kurtarma | {fmt(pso_mean)} ± {fmt(pso_sd)} |\n"
        f"| **Hibrit + Kurtarma** | **{fmt(hybrid_mean)} ± {fmt(hybrid_sd)}** "
        f"(−%{fmt(saving, 1)}) |\n\n"
        f"Hibrit yöntem {n} eşleştirilmiş seed'in {better}/{n} tanesinde daha düşük model "
        f"enerjisi üretmiştir. Duyarlılık senaryolarında tahmini fark %{fmt(low, 1)}–"
        f"%{fmt(high, 1)} aralığındadır. Bu aralık gerçek uçuş tasarrufu değildir. "
        "Model aerodinamik sürükleme, rüzgâr bozuntusu, motor-pervane performans haritası "
        "ve gerçek batarya davranışını içermez; enerji sonuçları ölçüm değil model tahminidir."
    )

    readme_path = ROOT / "README.md"
    readme = readme_path.read_text(encoding="utf-8")
    readme = replace_between(
        readme,
        "### Basitleştirilmiş Model ile Tahmini Enerji Tüketimi Karşılaştırması",
        "### Rüzgâr Farkındalıklı Optimizasyon",
        section,
    )
    readme_path.write_text(readme, encoding="utf-8")

    project_path = ROOT / "Rapor" / "PROJE_KONUSU_VE_OZET.md"
    if project_path.exists():
        project = project_path.read_text(encoding="utf-8")
        old_quote = (
            "İnsansız Hava Araçları (İHA) için yapay zeka ve gradyan yöntemlerini birleştiren "
            "hibrit bir rota planlama modeli geliştirilmektedir. Gradyan algoritmaları ile "
            "engelli ortamlarda yerel minimumlara takılırken, sadece yapay zeka (PSO) kullanımı "
            "uçuş dinamiğine aykırı keskin köşeli rotalar üretmektedir. Önce yapay zeka ile "
            "engellerden kaçınan global bir taslak rota oluşturulacak, ardından gradyan "
            "optimizasyonu devreye girerek bu yörüngeyi pürüzsüzleştirecektir. Böylece ani "
            "manevralardan arındırılmış, enerji verimli ve aerodinamik açıdan optimum bir uçuş "
            "rotası elde edilecektir."
        )
        new_quote = (
            "İHA için PSO meta-sezgisel aramasıyla engellerden kaçınan bir başlangıç rota "
            "oluşturulur; ardından analitik gradyan kullanan L-BFGS-B ile B-spline kontrol "
            "noktaları iyileştirilerek daha kısa ve geometrik olarak düzgün bir yörünge aranır. "
            "Güvenlik kabulü ayrı bir doğrulama kapısıyla denetlenir. Enerji tüketimi, ana "
            "optimizasyon hedefinin parçası değil, eşit güvenlik koşullarında ayrı ve "
            "basitleştirilmiş bir modelle karşılaştırılan tahmini bir metriktir. Çalışma, "
            "aerodinamik global optimum veya gerçek uçuşta doğrulanmış enerji tasarrufu iddiası "
            "taşımaz."
        )
        if old_quote not in project:
            raise ValueError("The project-topic paragraph was not found; refusing a partial update.")
        project = project.replace(old_quote, new_quote)
        project = project.replace(
            "Ayrıca, farklı rotaların tahmini enerji gereksinimlerini karşılaştırmak amacıyla "
            "uçuş süresi, irtifa kazanımı ve hızlanma maliyetlerini içeren basitleştirilmiş bir "
            "enerji modeli kullanılır. Bu model, enerji tüketimini ana optimizasyon "
            "fonksiyonunda doğrudan minimize etmez; rüzgâr, aerodinamik sürükleme ve gerçek "
            "batarya davranışını da modellemez. Dolayısıyla çalışma, aerodinamik açıdan global "
            "optimum veya gerçek uçuşta doğrulanmış enerji tasarrufu iddiasında bulunmaz.",
            "Ayrıca, uçuş süresi, irtifa kazanımı ve hızlanma maliyetlerini içeren basitleştirilmiş "
            "enerji modeliyle eşit güvenlik hedefi altında 30 seed'lik karşılaştırma yapılır. "
            f"Son yeniden üretimde PSO ortalaması {fmt(pso_mean)} ± {fmt(pso_sd)} kJ, hibrit "
            f"ortalaması {fmt(hybrid_mean)} ± {fmt(hybrid_sd)} kJ ve model tahmini fark "
            f"%{fmt(saving, 1)} olmuştur. Bu metrik ana amaç fonksiyonunda minimize edilmez; "
            "rüzgâr, aerodinamik sürükleme ve gerçek batarya davranışı model dışıdır. "
            "Sonuçlar gerçek uçuş tasarrufu kanıtı değildir."
        )
        project_path.write_text(project, encoding="utf-8")

    speech_path = ROOT / "Sunum" / "KONUSMA_METNI.md"
    if speech_path.exists():
        speech = speech_path.read_text(encoding="utf-8")
        old_slide = (
            "Hibrit rotanın enerji etkisini basit bir modelle hesapladım. Üç kalem var: havada "
            "kaldığı süre, tırmanış ve virajda yavaşlayıp tekrar hızlanma. Basitleştirilmiş "
            "modelde hibrit rotanın tahmini enerji değeri ortalama yüzde 23,5 daha düşüktür. "
            "Bu gerçek uçuşta ölçülmüş tüketim değildir; model aerodinamik sürükleme, rüzgâr "
            "ve batarya davranışını içermez. Aynı PSO taslağını sadece yumuşattığımızda fark "
            "yüzde 2,3; yani kazancın büyük kısmı daha kısa rotadan geliyor. Aerodinamik model "
            "yok, o gelecek çalışma."
        )
        new_slide = (
            "Enerji karşılaştırmasını aynı 30 seed, eşit 3,72 metre PSO güvenlik hedefi ve "
            "dört denemelik kurtarma kuralıyla yeniden ürettim. Model PSO rotaları için "
            f"ortalama {fmt(pso_mean)} kJ, hibrit rotalar için {fmt(hybrid_mean)} kJ tahmin "
            f"ediyor; fark yüzde {fmt(saving, 1)} ve hibrit {better}/{n} seed'de daha düşük "
            "enerjiye sahip. Bu gerçek uçuşta ölçülmüş tüketim değildir. Model aerodinamik "
            "sürükleme, rüzgâr, motor-pervane haritası ve gerçek batarya davranışını içermez; "
            "enerji ana optimizasyon hedefinin parçası değildir."
        )
        if old_slide not in speech:
            raise ValueError("The old energy slide text was not found; refusing a partial update.")
        speech = speech.replace(old_slide, new_slide)
        old_sensitivity = (
            "Enerji farkı varsayımlara bağlı: hız, ivme ve köşe kesme payını değiştirince "
            "yüzde 15,6 ile 29,2 arasında değişiyor, ama hibrit hepsinde daha az enerji harcıyor."
        )
        new_sensitivity = (
            f"Enerji farkı varsayımlara bağlı: bu deneydeki hız, ivme ve köşe payı "
            f"duyarlılık senaryolarında %{fmt(low, 1)} ile %{fmt(high, 1)} arasında değişiyor. "
            "Bunlar model tahminidir; gerçek uçuş tasarrufu değildir."
        )
        if old_sensitivity in speech:
            speech = speech.replace(old_sensitivity, new_sensitivity)
        speech_path.write_text(speech, encoding="utf-8")

    formulas_path = ROOT / "Rapor" / "GRAFIKLER_VE_FORMULLER.md"
    if formulas_path.exists():
        formulas = formulas_path.read_text(encoding="utf-8")
        formulas = formulas.replace(
            "| 22 | Basitleştirilmiş Modelde Tahmini Enerji Farkı: %23,5 | Havada kalma süresi, tırmanış ve viraj yavaşlama/hızlanma hesabıyla tahmini enerji ortalama %23,5 daha düşük (ölçüm değil, tahmin) |",
            f"| 22 | Basitleştirilmiş Modelde Tahmini Enerji Farkı: %{fmt(saving, 1)} | Eşit 3,72 m PSO hedefiyle {n} seed'de model tahmini enerji farkı %{fmt(saving, 1)} (ölçüm değil, tahmin) |",
        )
        formulas_path.write_text(formulas, encoding="utf-8")


if __name__ == "__main__":
    main()
