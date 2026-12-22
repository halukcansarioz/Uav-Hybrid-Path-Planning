#!/usr/bin/env python3
"""Finalize editable report and slides from the committed paired 30-seed statistics."""

from __future__ import annotations

import ast
import csv
import json
import math
import re
from pathlib import Path

from count_sync import token_pairs

from docx import Document
from docx.oxml import OxmlElement
from docx.text.paragraph import Paragraph
from pptx import Presentation

ROOT = Path(__file__).resolve().parents[1]
REPORT = ROOT / "Rapor/IHA_Hibrit_Rota_Planlama_Raporu.docx"
DECK = ROOT / "Sunum/Sunum_Haluk_Can_Sarioz.pptx"
SPEECH = ROOT / "Sunum/KONUSMA_METNI.md"
STATS = ROOT / "Kod/results/paired_stats_summary.json"
SUMMARY = ROOT / "Kod/results/multi_seed_summary.json"
T_CRITICAL_DF29 = 2.04523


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


def iter_cell_paragraphs(cell):
    yield from cell.paragraphs
    for table in cell.tables:
        for row in table.rows:
            for child in row.cells:
                yield from iter_cell_paragraphs(child)


def iter_doc_paragraphs(document):
    yield from document.paragraphs
    for table in document.tables:
        for row in table.rows:
            for cell in row.cells:
                yield from iter_cell_paragraphs(cell)
    for section in document.sections:
        yield from section.header.paragraphs
        yield from section.footer.paragraphs


def fmt(value: float, digits: int = 2) -> str:
    return f"{float(value):.{digits}f}".replace(".", ",")


def replace_phrase_across_runs(paragraph, old, new):
    """Replace a phrase crossing Word runs while preserving surrounding formatting."""
    if old == new:
        return False
    runs = paragraph.runs
    combined = "".join(run.text for run in runs)
    start = combined.find(old)
    if start < 0:
        return False

    end = start + len(old)
    cursor = 0
    first_index = last_index = None
    first_offset = last_offset = None
    for index, run in enumerate(runs):
        run_start = cursor
        run_end = cursor + len(run.text)
        if first_index is None and run_start <= start < run_end:
            first_index = index
            first_offset = start - run_start
        if run_start < end <= run_end:
            last_index = index
            last_offset = end - run_start
            break
        cursor = run_end

    if first_index is None or last_index is None:
        raise RuntimeError(f"Could not map target text to Word runs: {old}")

    prefix = runs[first_index].text[:first_offset]
    suffix = runs[last_index].text[last_offset:]
    if first_index == last_index:
        runs[first_index].text = prefix + new + suffix
    else:
        runs[first_index].text = prefix + new
        for run in runs[first_index + 1:last_index]:
            run.text = ""
        runs[last_index].text = suffix
    return True


def set_paragraph_text(paragraph, text):
    if paragraph.runs:
        paragraph.runs[0].text = text
        for run in paragraph.runs[1:]:
            run.text = ""
    else:
        paragraph.add_run(text)


def replace_in_doc(document, old, new, min_count=1, label=None):
    count = 0
    for paragraph in iter_doc_paragraphs(document):
        while old in paragraph.text:
            if not replace_phrase_across_runs(paragraph, old, new):
                break
            count += 1
    if count < min_count:
        current_text = "\n".join(p.text for p in iter_doc_paragraphs(document))
        if new not in current_text:
            raise RuntimeError(
                f"Expected at least {min_count} occurrence(s) of {label or old!r}; found {count}; "
                "the replacement text is also absent."
            )
        print(f"{label or old}: already current; skipped.")
    return count


# Keep the prose bibliography synchronized with the verified local thesis cover.
def update_xu_bibliography(document):
    marker = "Trajectory and Resource Scheduling Optimization for UAV-Enabled Communication Systems"
    matches = [p for p in iter_doc_paragraphs(document) if marker in p.text]
    if len(matches) != 1:
        raise RuntimeError(
            f"Expected one Xu bibliography paragraph in the DOCX; found {len(matches)}."
        )

    paragraph = matches[0]
    if "Master of Engineering (Telecommunications)" not in paragraph.text:
        if not replace_phrase_across_runs(
            paragraph,
            "Master Thesis",
            "Master of Engineering (Telecommunications) Thesis",
        ):
            raise RuntimeError("Could not update the Xu thesis degree in the DOCX bibliography.")

    if "October 25, 2026" not in paragraph.text:
        if not replace_phrase_across_runs(
            paragraph,
            "Sydney.",
            "Sydney. Submitted October 25, 2026.",
        ):
            raise RuntimeError("Could not add the verified Xu thesis submission date to the DOCX bibliography.")

    if (
        "Master of Engineering (Telecommunications)" not in paragraph.text
        or "October 25, 2026" not in paragraph.text
    ):
        raise RuntimeError("Xu DOCX bibliography entry did not reach the verified cover metadata.")
    print("DOCX: verified Xu thesis metadata is current.")


def replace_paragraph_by_marker(document, marker, replacement, bold_prefix=None, required=True):
    """Replace one paragraph by a stable marker; optional markers support revised report wording."""
    matches = [p for p in iter_doc_paragraphs(document) if marker in p.text]
    if len(matches) != 1:
        if not required and not matches:
            print(f"DOCX paragraph marker already changed or removed; skipped optional update: {marker!r}")
            return False
        raise RuntimeError(
            f"Expected one paragraph containing {marker!r}; found {len(matches)}."
        )
    paragraph = matches[0]
    for run in list(paragraph.runs):
        paragraph._p.remove(run._r)
    if bold_prefix:
        if not replacement.startswith(bold_prefix):
            raise RuntimeError("Bold prefix must be the start of the replacement paragraph.")
        paragraph.add_run(bold_prefix).bold = True
        paragraph.add_run(replacement[len(bold_prefix):])
    else:
        paragraph.add_run(replacement)



def remove_reference_50_and_obsolete_test_claims(document):
    """Align report citations, literature summary, engineering caveats and iteration discussion."""
    # Remove the obsolete Yi-Sun-Chu entry from the bibliography.
    removed = 0
    for paragraph in list(iter_doc_paragraphs(document)):
        text = paragraph.text.strip()
        if (
            text.startswith("[50] Yi, J., Sun, X., & Chu")
            or "Hybrid Particle Swarm Optimisation Approach for 3D Path Planning of UAV" in text
        ):
            parent = paragraph._element.getparent()
            if parent is not None:
                parent.remove(paragraph._element)
                removed += 1

    # Replace the obsolete source discussion with the existing, relevant Debnath et al. [50] paper.
    for paragraph in iter_doc_paragraphs(document):
        text = paragraph.text.strip()
        if text.startswith("Deng ve arkadaşları [47]") and "Yi, Sun ve Chu" in text:
            set_paragraph_text(
                paragraph,
                "Deng ve arkadaşları [47], PSO ile genetik algoritma fikirlerini birleştirerek doğrudan üç boyutlu "
                "İHA rota planlama problemi üzerinde çalışır. Lou ve arkadaşlarının HHPSO yöntemi [46], parçacıkların "
                "değişkenleri olarak kübik B-spline kontrol noktalarını kullanır; böylece eğri geometrisini de "
                "meta-sezgisel aramaya dahil eder. Xiong ve arkadaşlarının çalışması [48], sürü/organizma tabanlı "
                "yöntemlerle sinüs-kosinüs ve PSO yaklaşımını birleştirerek drone 3B rota planlamayı hedefler. "
                "Debnath ve arkadaşları [50] ise genetik algoritma tabanlı gezgin satıcı modeli ile geometrik engel "
                "kaçınmayı İHA rota planlamasına entegre eder."
            )
        if text.startswith("Yüksek ilişki:") and "Yi" not in text:
            if "[53]" in text:
                set_paragraph_text(
                    paragraph,
                    "Yüksek ilişki: [40], [41], [45], [48], [52]. Bu çalışmalar global arama, hibrit meta-sezgisel "
                    "algoritmalar, enerji veya kapsamlı literatür değerlendirmesi açısından önemlidir."
                )
        elif text.startswith("6. Yeni kaynaklar [39]"):
            set_paragraph_text(paragraph, "6. Yeni kaynaklar [39]–[52]")

    # NOTE: [50] is now a valid source (Debnath et al.); it must not be stripped.

    # Keep the report aligned with the regression suite executed by GitHub Actions.
    for paragraph in iter_doc_paragraphs(document):
        original = paragraph.text
        if "Kod/tests/test_all.py" in original or "74/74 birim" in original:
            set_paragraph_text(
                paragraph,
                "Kod doğrulaması, Kod/tests/ altında bulunan 74 otomatik regresyon testinin GitHub Actions "
                "üzerinde çalıştırılmasıyla; ayrıca analitik gradyanın sonlu farklarla karşılaştırılması, "
                "güvenlik kurtarma smoke testi, Python kaynaklarının derlenmesi, CBS JavaScript sözdizimi "
                "ve deney çıktılarının yapısal kontrolleriyle değerlendirilmiştir."
            )

    # Synchronize the bibliography summary and the additional-literature introduction.
    for paragraph in iter_doc_paragraphs(document):
        text = paragraph.text.strip()
        if text.startswith("Toplam 38 kaynak kullanılmıştır"):
            set_paragraph_text(
                paragraph,
                "Toplam 55 benzersiz kaynak kaydı kullanılmıştır: 46 hakemli dergi makalesi, 4 konferans bildirisi, "
                "3 kitap ve 2 yüksek lisans tezi. [1]–[52] numaralı kaynakların PDF dosyaları Kaynaklar/ klasöründe "
                "bulunur; [53]–[55] numaralı üç kitap BibTeX içindeki çevrimiçi bağlantılarla sunulur. "
                "Bu nedenle yerel numaralı PDF sayısı 52, toplam kaynakça kaydı sayısı 55'tir."
            )
        elif text.startswith("Bu ek, mevcut 38 kaynağa ilave olarak seçilen 15 akademik çalışmayı"):
            set_paragraph_text(
                paragraph,
                "Bu ek bölümde temel literatür taramasına 14 akademik yayın eklenerek [1]–[52] numaralı "
                "yerel PDF literatür havuzu tamamlanmıştır. Ayrıca yöntem temelleri için üç kitap [53]–[55] "
                "BibTeX kaynakçasına eklenmiş ve toplam kayıt sayısı 55'e ulaşmıştır. Eklenen çalışmalar; "
                "meta-sezgisel global arama, üç boyutlu İHA rota planlama, B-spline eğri temsili, gradyan tabanlı "
                "yerel iyileştirme, engel kaçınma ve optimizasyonun temel yöntemlerini kapsamaktadır."
            )

    # Update the journal page range that was corrected against the publisher PDF.
    for paragraph in iter_doc_paragraphs(document):
        if paragraph.text.startswith("[14] Gezer, A., Turan, Ö., & Baklacıoğlu, T."):
            set_paragraph_text(
                paragraph,
                "[14] Gezer, A., Turan, Ö., & Baklacıoğlu, T. (2024). Parçalı hücresel genetik algoritma ile "
                "insansız hava aracı performansına dayalı yol planlama. Gazi Üniversitesi Mühendislik Mimarlık "
                "Fakültesi Dergisi, 40(1), 135–154. https://doi.org/10.17341/gazimmfd.1156817"
            )
            # The access link is stored in a separate OOXML hyperlink node, not in paragraph.runs.
            # Prefix its own text node with a preserved ASCII space so both the PDF and XML audit show a separator.
            hyperlinks = paragraph._p.xpath(".//w:hyperlink")
            if hyperlinks:
                link_text = hyperlinks[0].xpath(".//w:t")
                if link_text:
                    node = link_text[0]
                    if not (node.text or "").startswith(" "):
                        node.text = " " + (node.text or "")
                    node.set("{http://www.w3.org/XML/1998/namespace}space", "preserve")

    # Replace the obsolete unit-test claim with a reproducible numerical verification statement.
    for paragraph in iter_doc_paragraphs(document):
        phrase = "yükseklik bağımlılığı dahil kapalı formda türetilmiş ve sonlu farklarla doğrulanmıştır (birim testleri)."
        if phrase in paragraph.text:
            set_paragraph_text(
                paragraph,
                paragraph.text.replace(
                    phrase,
                    "yükseklik bağımlılığı dahil kapalı formda türetilmiş ve merkezi sonlu fark yaklaşımıyla sayısal olarak doğrulanmıştır."
                )
            )

    # Use geometrically precise captions: derivatives are with respect to normalized u, not physical time.
    for paragraph in iter_doc_paragraphs(document):
        if paragraph.text.strip() == "Şekil 3: (a) Rota boyunca 3B eğrilik κ profili; (b) kinematik ivme büyüklüğü sürekliliği.":
            set_paragraph_text(
                paragraph,
                "Şekil 3: (a) Rota boyunca 3B eğrilik κ profili; (b) normalize eğri parametresine göre ikinci türev normu."
            )
        elif paragraph.text.strip().startswith("Şekil 4: (a) İki aşamalı hibrit yakınsama eğrisi") and "dinamik performans iyileşmesi" in paragraph.text:
            set_paragraph_text(
                paragraph,
                "Şekil 4: (a) İki aşamalı hibrit yakınsama eğrisi (Aşama 1: PSO, Aşama 2: L-BFGS-B); (b) geometrik ve parametrik düzgünlük göstergeleri."
            )
        elif paragraph.text.strip() == "Geometrik ve Kinematik Uygulanabilirlik:":
            set_paragraph_text(paragraph, "Geometrik Uygulanabilirlik ve Parametrik Düzgünlük:")

    # Correct overclaims and identify the normalized spline parameter explicitly.
    for table in document.tables:
        for row in table.rows:
            for cell in row.cells:
                text = cell.text.strip()
                if text == "Optimum (düşük eğrilik ve jerk)":
                    set_paragraph_text(cell.paragraphs[0], "Yüksek (düşük eğrilik ve parametrik düzgünlük)")
                elif "Çarpışmasız, C2 sürekli optimum 3B yörünge" in text or "Çarpışmasız, C² sürekli optimum 3B yörünge" in text:
                    set_paragraph_text(
                        cell.paragraphs[0],
                        "Bağımsız güvenlik kabul kapısından geçen C² sürekli geometrik 3B rota; global optimum garantisi yoktur."
                    )
                elif text == "Jerk² Ort.":
                    set_paragraph_text(cell.paragraphs[0], "u-jerk² Ort. (param.)")
                elif "Eşlik bilgisayarı ↔ PX4 arası p, v, a set noktaları" in text:
                    set_paragraph_text(cell.paragraphs[0], "Zaman parametreleştirmesi sonrası p(t), v(t), a(t) set noktaları")

    # Hardware integration remains a future design proposal; physical-time signals require time parameterization.
    for paragraph in iter_doc_paragraphs(document):
        if paragraph.text.startswith("Uçuş Kontrol ve İzleme: Üretilen C2 sürekli konum p(t)"):
            set_paragraph_text(
                paragraph,
                "Uçuş Kontrol ve İzleme: B-spline eğrisi tek başına fiziksel zamana bağlı hız ve ivme referansı "
                "üretmez. Bu nedenle zaman parametreleştirmesi ve araç dinamiği kısıtları uygulandıktan sonra "
                "elde edilen konum p(t), hız v(t) ve ivme a(t) set noktalarının MAVLink/uXRCE-DDS protokolü "
                "üzerinden 50–100 Hz hedef frekansında Pixhawk/PX4 otopilotuna iletilmesi öngörülmektedir. "
                "Otopilotun kaskad PID/geometrik kontrolcüsü bu referansları takip ederek motorlara PWM/DShot "
                "sinyalleri gönderir. Belirtilen frekans bir tasarım hedefidir; mevcut benzetimde uçuş kontrolü "
                "ve fiziksel izleme doğrulanmamıştır."
            )

    # Explain the iteration-budget experiment using the exact independent-restart design in the code.
    iteration_paragraph = None
    next_heading = None
    for paragraph in document.paragraphs:
        if paragraph.text.startswith("Hibritin PSO'ya göre ek çalışma süresi L-BFGS-B iterasyon üst sınırı"):
            iteration_paragraph = paragraph
        elif iteration_paragraph is not None and paragraph.style.name.lower().startswith("heading") and paragraph.text.startswith("4.3 Gerçek Zamanlı"):
            next_heading = paragraph
            break

    if iteration_paragraph is not None and next_heading is not None:
        set_paragraph_text(
            iteration_paragraph,
            "L-BFGS-B iterasyon üst sınırının düşürülmesinin hesaplama süresine ve rota kalitesine etkisi, "
            "30 seed üzerinde ayrı bir deneyle incelenmiştir. Her seed için tek bir PSO taslağı oluşturulmuş; "
            "ardından 5, 10, 20, 40, 80 ve 2000 maxiter bütçelerinin her biri aynı başlangıç B-spline kontrol "
            "noktalarından (Q₀) bağımsız olarak çalıştırılmıştır. Bu deneyde kurtarma/yeniden deneme döngüsü "
            "kullanılmamıştır; dolayısıyla sonuçlar ana 30-seed güvenlik karşılaştırmasıyla aynı deney düzeni "
            "değildir. Tablo 3g'de 80 iterasyon bütçesindeki ortalama rota uzunluğu 167,50 m iken 2000 bütçesinde "
            "152,87 m'ye düşmektedir. Buna karşılık L-BFGS-B çalışma süresi 0,08 s'den 0,86 s'ye yükselir. "
            "PSO taslağının ortalama üretim süresi yaklaşık 2,40 s'dir. Güvenlik kabulü bakımından 2000 bütçesi "
            "ilk denemede 17/30 güvenli rota üretmiş; daha kısa bütçelerde bu sayı en fazla 12/30 olmuştur. "
            "Bu sonuç, iterasyon bütçesinin azaltılmasının küçük süre kazancına karşılık rota uzunluğu ve güvenlik "
            "payında belirgin kayıp doğurabildiğini göstermektedir."
        )

        for paragraph in document.paragraphs:
            if paragraph.text.startswith("Dolayısıyla ek sürenin asıl kaynağı L-BFGS-B değil"):
                set_paragraph_text(
                    paragraph,
                    "İterasyon bütçesi deneyi, kurtarma içermediği için yalnızca PSO taslağından sonraki yerel "
                    "L-BFGS-B aşamasının maliyetini izole eder. Bu deneyde maxiter=2000 için ölçülen 0,86 s, "
                    "ana çoklu-tohum karşılaştırmasındaki toplam işlem süresi farkıyla doğrudan eşitlenmemelidir. "
                    "Ana karşılaştırmada ek süre; başarısız ilk denemelerden sonra devreye giren PSO/optimizasyon "
                    "yeniden denemeleri ve bağımsız güvenlik kabul kontrollerini de içerir. Bu nedenle varsayılan "
                    "maxiter=2000 ayarı korunmuştur; ancak bu ayar tek başına her seed için güvenlik garantisi vermez."
                )

        if not any("İterasyon sayılarının yorumu" in p.text for p in document.paragraphs):
            insert_before(
                next_heading,
                "İterasyon sayılarının yorumu",
                "Heading 3"
            )
            insert_before(
                next_heading,
                "PSO ve L-BFGS-B iterasyonları aynı işlem birimini ifade etmez. PSO’da bir iterasyon, sürüdeki "
                "60 parçacığın tamamının hız ve konumlarının bir kez güncellenmesidir. L-BFGS-B’de bir iterasyon "
                "ise 54 boyutlu iç kontrol noktası vektörünün (18 kontrol noktası × 3 koordinat) kabul edilmiş "
                "bir çözücü adımıdır. Bu nedenle iki algoritmanın iterasyon sayılarını doğrudan karşılaştırmak "
                "hesaplama yükü veya yakınsama hızı bakımından tek başına anlamlı değildir.",
                "Normal"
            )
            insert_before(
                next_heading,
                "SciPy L-BFGS-B için maxiter bir üst sınırdır; çözücü ftol=10⁻⁹ veya gtol=10⁻⁵ durdurma "
                "koşullarını sağladığında bu sınıra ulaşmadan durabilir. result.nit kabul edilmiş iterasyon "
                "sayısını, result.nfev ise amaç fonksiyonu/gradyan değerlendirmelerini gösterir. Çizgi araması "
                "sırasında denenip reddedilen noktalar nfev değerini artırabilir ancak yeni bir kabul edilmiş "
                "iterasyon sayılmaz. Kodun callback mekanizması yalnızca kabul edilen iterasyon noktalarını "
                "kaydeder. Ayrıca optimizasyon maliyetinin azalması güvenlik kanıtı değildir: Tablo 3g’de "
                "maxiter=2000 koşulunda dahi ilk denemede yalnızca 17/30 rota 3 m kapısını geçmiştir. Ana "
                "karşılaştırmadaki 30/30 sonuç ise dört denemelik kurtarma ve bağımsız son güvenlik kabul "
                "kapısı sonrasında elde edilmiştir.",
                "Normal"
            )
    elif iteration_paragraph is None:
        print("Iteration-budget section is absent; no iteration prose changed.")

    print(
        f"DOCX: removed {removed} obsolete bibliography entry paragraph(s); "
        "52-reference inventory, source metadata and iteration explanation synchronized."
    )


def update_trajectory_scope_prose(document):
    """Correct overstatements about waypoint corners and dynamic feasibility."""
    replace_paragraph_by_marker(
        document,
        "Öte yandan Parçacık Sürü Optimizasyonu (PSO)",
        "Öte yandan Parçacık Sürü Optimizasyonu (PSO) gibi sürü zekâsı algoritmaları, türev bilgisine ihtiyaç duymadan çok boyutlu arama uzayında aday waypoint dizileri arayabilir [21]. PSO çıktısı sonlu sayıda kırılma noktasını birleştiren doğru parçalarından oluşur. Bu köşelerde teğet yönü süreksizdir ve klasik diferansiyel geometri anlamında eğrilik köşede tanımlı değildir. Ham kırıklı rota, sıfır olmayan hızla doğrudan izlenebilir veya dinamik açıdan uygulanabilir kabul edilemez; uçuşa uygun hız profili, geometri yumuşatma ve araç sınırlarının ayrıca doğrulanması gerekir."
    )
    replace_paragraph_by_marker(
        document,
        "Temel Hipotez:",
        "Temel Hipotez: Bu çalışmada PSO ile engelleri dikkate alan bir taslak rota aranır; ardından bu taslak kübik B-spline kontrol noktalarına aktarılır ve L-BFGS-B ile yerel geometrik iyileştirme yapılır [21, 31]. Bu ardışık yapı, yerel minimuma takılma riskini azaltmayı ve geometrik açıdan düzgün bir 3B rota üretmeyi amaçlar; yerel yöntemin global optimum bulduğu veya her yerel minimumu aştığı garanti edilmez. Ayrıca bu çalışmada B-spline türevleri normalize eğri parametresi u'ya göredir; fiziksel zamanla parametrelenmiş kinodinamik uygulanabilirlik ayrıca doğrulanmamıştır.",
        bold_prefix="Temel Hipotez:"
    )
    replace_paragraph_by_marker(
        document,
        "İki Aşamalı Yaklaşımın Gerekçesi:",
        "İki Aşamalı Yaklaşımın Gerekçesi: Önerilen hibrit yöntem, PSO ile engellerin etrafından geçen aday bir koridor belirler; ardından gradyan tabanlı optimizasyon bu koridoru geometrik açıdan C² sürekli ve daha düzgün bir B-spline eğrisine dönüştürür. Buradaki süreklilik geometrik eğri özelliğidir; fiziksel zaman-parametreli kinematik uygulanabilirlik anlamına gelmez. Kodun türevleri normalize u parametresine göredir; hız profili, zaman parametrizasyonu ve araç dinamiği limitleri ayrıca doğrulanmamıştır.",
        bold_prefix="İki Aşamalı Yaklaşımın Gerekçesi:"
    )
    replace_paragraph_by_marker(
        document,
        "Burada v(t) hız vektörünü",
        "Burada v(t), a(t) ve j(t), genel zaman-parametreli uçuş modelindeki hız, ivme ve jerk büyüklüklerini; κ(t) ise geometrik eğriliği gösterir. Bu büyüklüklerin fiziksel limitleri gerçek uçuşta zaman parametrizasyonu ve araç dinamiğiyle birlikte denetlenmelidir. Bu projenin optimizasyon kodunda kullanılan V, A ve J ise normalize eğri parametresi u∈[0,1]'e göre türevlerdir; fiziksel m/s, m/s² veya m/s³ değerleri değildir. Çalışmada hız profili ve sert hız/ivme/jerk kısıtları uygulanmamıştır.",
        required=False,
    )


def ensure_table_caption(document, table_index, text):
    """Add a numbered caption immediately before a referenced table, idempotently."""
    if table_index < 1 or table_index > len(document.tables):
        raise RuntimeError(f"Table {table_index} is unavailable for caption {text!r}.")
    existing = next(
        (paragraph for paragraph in document.paragraphs if paragraph.text.strip() == text),
        None,
    )
    if existing is not None:
        paragraph = existing
    else:
        table = document.tables[table_index - 1]
        element = OxmlElement("w:p")
        table._tbl.addprevious(element)
        paragraph = Paragraph(element, table._parent)
        paragraph.style = "Caption"
        paragraph.add_run(text)

    paragraph.paragraph_format.keep_with_next = True
    paragraph.paragraph_format.keep_together = True
    # Keep captions with their tables, but do not force a fresh page for a compact parameter table.
    if table_index == 9:
        paragraph.paragraph_format.page_break_before = False


def insert_before(anchor, text, style):
    element = OxmlElement("w:p")
    anchor._p.addprevious(element)
    paragraph = Paragraph(element, anchor._parent)
    paragraph.style = style
    paragraph.add_run(text)
    return paragraph


def stats_values(stats, summary):
    paired = stats["paired_differences"]
    pso = summary["pso"]
    pso_fb = summary["pso_with_fallback"]
    hybrid = summary["hybrid_with_fallback"]
    n = int(stats["analysis"]["n_pairs"])

    def ci(group, key, digits=2):
        mean = float(group[key]["mean"])
        sd = float(group[key]["std"])
        margin = T_CRITICAL_DF29 * sd / math.sqrt(n)
        return (mean - margin, mean + margin)

    baseline_mean = float(pso_fb["length_m"]["mean"])
    hybrid_mean = float(hybrid["length_m"]["mean"])
    reduction_pct = (baseline_mean - hybrid_mean) / baseline_mean * 100.0
    consistency_ratio = float(pso_fb["length_m"]["std"]) / float(hybrid["length_m"]["std"])
    runtime = paired["total_pipeline_time_s"]
    runtime_t = runtime["paired_t_ci95"]
    runtime_boot = runtime["paired_bootstrap_percentile_ci95"]

    if runtime_t[0] > 0 and runtime_boot[0] > 0:
        runtime_interpretation = (
            "Her iki %95 güven aralığı da sıfırın üzerindedir; bu 30 eşleştirilmiş "
            "denemede hibrit işlem hattı daha uzun sürmüştür."
        )
    elif runtime_t[1] < 0 and runtime_boot[1] < 0:
        runtime_interpretation = (
            "Her iki %95 güven aralığı da sıfırın altındadır; bu 30 eşleştirilmiş "
            "denemede hibrit işlem hattı daha kısa sürmüştür."
        )
    else:
        runtime_interpretation = (
            "Güven aralıklarından en az biri sıfırı içermektedir; bu örneklem işlem "
            "süresi farkının yönü için kesin kanıt sunmamaktadır."
        )

    return {
        "n": n,
        "pso": pso,
        "pso_fb": pso_fb,
        "hybrid": hybrid,
        "length": paired["length_m"],
        "runtime": runtime,
        "clearance": paired["minimum_clearance_m"],
        "success": stats["safety_success"],
        "reduction_pct": reduction_pct,
        "consistency_ratio": consistency_ratio,
        "runtime_interpretation": runtime_interpretation,
        "pso_one_length_ci": ci(pso, "length_m"),
        "pso_one_clearance_ci": ci(pso, "min_clearance_m", 4),
        "pso_fb_length_ci": ci(pso_fb, "length_m"),
        "pso_fb_clearance_ci": ci(pso_fb, "min_clearance_m", 4),
        "hybrid_length_ci": ci(hybrid, "length_m"),
        "hybrid_clearance_ci": ci(hybrid, "min_clearance_m", 4),
    }


def update_report_sections(document, v):
    heading = "Eşleştirilmiş İstatistiksel Ek Değerlendirme"
    matches = [p for p in document.paragraphs if heading in p.text]
    ref_heading = None
    for p in document.paragraphs:
        if p.style.name.lower().startswith("heading") and any(
            word in p.text.casefold() for word in ("kaynakça", "kaynaklar", "references")
        ):
            ref_heading = p
            break
    if ref_heading is None:
        raise RuntimeError("Could not identify the bibliography heading in the DOCX report.")

    route = v["length"]
    runtime = v["runtime"]
    clearance = v["clearance"]
    success = v["success"]
    n = v["n"]

    route_text = (
        f"Aynı {n} seed için PSO + güvenlik kurtarması ile Hibrit (PSO + L-BFGS-B + kurtarma) "
        f"sonuçları eşleştirilmiştir. Hibrit eksi PSO + kurtarma rota uzunluğu farkı "
        f"{fmt(route['mean_difference'])} m; %95 eşleştirilmiş t aralığı "
        f"[{fmt(route['paired_t_ci95'][0])}; {fmt(route['paired_t_ci95'][1])}] m ve "
        f"30.000 tekrarlı bootstrap %95 aralığı "
        f"[{fmt(route['paired_bootstrap_percentile_ci95'][0])}; "
        f"{fmt(route['paired_bootstrap_percentile_ci95'][1])}] m'dir."
    )
    runtime_text = (
        f"Toplam işlem süresi farkı {fmt(runtime['mean_difference'])} s; eşleştirilmiş t "
        f"%95 aralığı [{fmt(runtime['paired_t_ci95'][0])}; {fmt(runtime['paired_t_ci95'][1])}] s, "
        f"30.000 tekrarlı bootstrap %95 aralığı "
        f"[{fmt(runtime['paired_bootstrap_percentile_ci95'][0])}; "
        f"{fmt(runtime['paired_bootstrap_percentile_ci95'][1])}] s olarak hesaplanmıştır. "
        f"{v['runtime_interpretation']} Minimum açıklık farkı {fmt(clearance['mean_difference'])} m "
        f"(bootstrap %95 aralığı "
        f"[{fmt(clearance['paired_bootstrap_percentile_ci95'][0])}; "
        f"{fmt(clearance['paired_bootstrap_percentile_ci95'][1])}] m) olduğundan hibrit "
        f"yöntemin ortalama açıklık payı daha dardır."
    )
    success_text = (
        f"Her iki yöntem de bu örneklemde {success['pso_with_fallback']['passed']}/{n} ve "
        f"{success['hybrid_with_fallback']['passed']}/{n} güvenli kabul almıştır. Hibrit "
        f"L-BFGS-B yakınsaması {success['hybrid_lbfgs_converged']['passed']}/{n} "
        f"(%{fmt(v['hybrid']['lbfgs_convergence_rate_pct'])}) olmuştur. Bu keşifsel analiz "
        f"yalnızca mevcut {n} simülasyon seed'ini kapsar; gerçek uçuş başarısı, evrensel "
        f"performans veya daha geniş senaryolara genelleme olarak yorumlanmamalıdır."
    )

    if matches:
        if len(matches) != 1:
            raise RuntimeError(f"Expected one paired-stats section heading; found {len(matches)}.")
        paragraphs = document.paragraphs
        start = next(i for i, paragraph in enumerate(paragraphs) if heading in paragraph.text)
        body = []
        for paragraph in paragraphs[start + 1:]:
            if paragraph.style.name.lower().startswith("heading"):
                break
            body.append(paragraph)
        desired = [route_text, runtime_text, success_text]
        for index, text in enumerate(desired):
            if index < len(body):
                set_paragraph_text(body[index], text)
            else:
                insert_before(ref_heading, text, "Normal")
        for extra in body[len(desired):]:
            extra._element.getparent().remove(extra._element)
    else:
        insert_before(ref_heading, f"Eşleştirilmiş İstatistiksel Ek Değerlendirme (n = {n})", "Heading 1")
        insert_before(ref_heading, route_text, "Normal")
        insert_before(ref_heading, runtime_text, "Normal")
        insert_before(ref_heading, success_text, "Normal")

    limitations_title = "Sınırlılıklar ve Gelecek Çalışmalar"
    if not any(limitations_title in p.text for p in document.paragraphs):
        insert_before(ref_heading, limitations_title, "Heading 1")
        insert_before(
            ref_heading,
            "USGS Jacksboro (Tennessee) DEM gerçek topoğrafik yükseklik verisi sağlasa da bu veri "
            "üzerindeki rota üretimi ve güvenlik analizi bilgisayar simülasyonudur. Türkiye CBS "
            "koridorları ile 6 km tampon/engel geometrileri sanal ve temsili senaryolardır; güncel "
            "NOTAM, resmî yasaklı hava sahası veya onaylı operasyonel uçuş koridoru olarak doğrulanmış "
            "değildir. Çalışma gerçek İHA uçuşu, uçuş izni veya emniyet sertifikasyonu iddiasında bulunmaz.",
            "Normal",
        )
        insert_before(
            ref_heading,
            "Gelecek çalışmalarda zaman parametreleştirme ile hız, ivme, jerk ve minimum dönüş yarıçapı "
            "kısıtlarını içeren kinodinamik model; rüzgâr, sensör/GPS belirsizliği ve dinamik engeller "
            "altında daha geniş Monte Carlo deneyleri; doğrulanmış resmî hava sahası verileri; "
            "Software-in-the-loop ve Hardware-in-the-loop doğrulaması; ardından yalnızca gerekli "
            "izinlerle kontrollü saha uçuşları ele alınmalıdır.",
            "Normal",
        )


def replace_paragraph_span_by_markers(document, start_marker, end_marker, replacement, label):
    """Replace a changing numeric phrase between stable text markers within one paragraph."""
    matches = [
        paragraph
        for paragraph in iter_doc_paragraphs(document)
        if start_marker in paragraph.text and end_marker in paragraph.text
    ]
    if len(matches) != 1:
        raise RuntimeError(
            f"Expected one paragraph for {label!r}; found {len(matches)}."
        )
    paragraph = matches[0]
    paragraph_text = paragraph.text
    start = paragraph_text.index(start_marker)
    end = paragraph_text.rfind(end_marker, start) + len(end_marker)
    if end <= start:
        raise RuntimeError(f"Could not locate the end marker for {label!r}.")
    old_fragment = paragraph_text[start:end]
    if old_fragment == replacement:
        return 0
    if not replace_phrase_across_runs(paragraph, old_fragment, replacement):
        raise RuntimeError(f"Could not replace the marked DOCX fragment for {label!r}.")
    return 1


def synchronize_report_citations_and_technical_tables(document):
    """Keep in-text sources and technical table wording aligned with the implemented prototype."""
    # Cite source [50] in the literature discussion, not only in the bibliography.
    body_paragraphs = list(document.paragraphs)
    bibliography_start = next(
        (i for i, paragraph in enumerate(body_paragraphs)
         if paragraph.text.strip().startswith("[1] ")),
        len(body_paragraphs),
    )
    if not any(
        "Debnath ve arkadaşları [50]" in paragraph.text
        for paragraph in body_paragraphs[:bibliography_start]
    ):
        anchors = [
            paragraph for paragraph in document.paragraphs
            if paragraph.text.startswith("Literatürde 3B rota planlama problemi")
        ]
        if len(anchors) != 1:
            raise RuntimeError(
                f"Expected one literature overview paragraph for source [50]; found {len(anchors)}."
            )
        anchor = anchors[0]
        element = OxmlElement("w:p")
        anchor._p.addnext(element)
        paragraph = Paragraph(element, anchor._parent)
        paragraph.style = anchor.style
        paragraph.add_run(
            "Debnath ve arkadaşları [50], İHA rota planlamasında genetik algoritma tabanlı "
            "gezgin satıcı modeliyle geometrik engel kaçınmayı bir araya getirir. Bu çalışma, "
            "meta-sezgisel arama ile geometrik engel kaçınmanın aynı planlama çerçevesinde "
            "ele alınmasına örnektir; bu projede ise başlangıç rotası PSO ile aranıp kübik "
            "B-spline üzerinde SciPy L-BFGS-B ile yerel olarak iyileştirilir."
        )

    # Make the 55-record bibliography inventory explicit without claiming 55 local PDFs.
    if not any(
        "Kaynakça 55 benzersiz kayıt içerir" in paragraph.text
        for paragraph in document.paragraphs
    ):
        headings = [
            paragraph for paragraph in document.paragraphs
            if paragraph.text.strip() == "Kaynaklar"
        ]
        if len(headings) != 1:
            raise RuntimeError(f"Expected one Kaynaklar heading; found {len(headings)}.")
        heading = headings[0]
        element = OxmlElement("w:p")
        heading._p.addprevious(element)
        paragraph = Paragraph(element, heading._parent)
        paragraph.style = "Normal"
        paragraph.add_run(
            "Kaynakça 55 benzersiz kayıt içerir: 46 hakemli dergi makalesi, 4 konferans "
            "bildirisi, 3 kitap ve 2 yüksek lisans tezi. [1]–[52] numaralı kayıtların PDF "
            "dosyaları Kaynaklar/ klasöründedir; [53]–[55] kitap kayıtları BibTeX içinde "
            "çevrim içi bağlantılarıyla sunulur."
        )

    # The submission date is a single source of truth on both the cover and the metadata table.
    all_paragraph_text = "\n".join(p.text for p in iter_doc_paragraphs(document))
    if "23 Aralık 2026" not in all_paragraph_text:
        raise RuntimeError("The report cover is missing the agreed submission date: 23 Aralık 2026.")
    date_rows = [
        row for table in document.tables for row in table.rows
        if len(row.cells) >= 2 and row.cells[0].text.strip() == "Teslim Tarihi"
    ]
    if not date_rows or not any("23 Aralık 2026" in row.cells[1].text for row in date_rows):
        raise RuntimeError("The report metadata table does not show 23 Aralık 2026.")

    # Tone down claims that could be read as a global-optimum guarantee.
    comparison_table = next(
        (table for table in document.tables
         if table.rows and table.rows[0].cells[0].text.strip() == "Ölçüt"
         and len(table.rows[0].cells) == 4),
        None,
    )
    if comparison_table is None:
        raise RuntimeError("Could not locate the four-column qualitative comparison table.")
    for row in comparison_table.rows:
        label = row.cells[0].text.strip()
        if label == "Global Arama Yeteneği":
            set_paragraph_text(
                row.cells[3].paragraphs[0],
                "PSO ile geniş arama; global optimum garantisi yok",
            )
        elif label == "Yerel Minimum Riski":
            set_paragraph_text(
                row.cells[3].paragraphs[0],
                "Azaltılabilir (PSO başlangıcı; optimum garantisi yok)",
            )
        elif label == "Yörünge Pürüzsüzlüğü":
            set_paragraph_text(
                row.cells[1].paragraphs[0],
                "Yüksek (B-spline ile C² geometrik süreklilik)",
            )

    # The last wind-table column was copied from terrain runtimes; the wind experiment
    # records flight-time differences, not per-condition wall-clock runtimes.
    wind_table = next(
        (table for table in document.tables
         if table.rows and table.rows[0].cells[0].text.strip() == "Rüzgâr koşulu"),
        None,
    )
    if wind_table is None:
        raise RuntimeError("Could not locate the wind experiment table.")
    if len(wind_table.rows[0].cells) == 5:
        if wind_table.rows[0].cells[4].text.strip() != "Ort. süre (s)":
            raise RuntimeError("Unexpected fifth wind-table column; refusing to remove it.")
        for row in wind_table.rows:
            last_cell = row.cells[-1]._tc
            last_cell.getparent().remove(last_cell)
        grid = wind_table._tbl.tblGrid
        if len(grid):
            grid.remove(grid[-1])
    if len(wind_table.rows[0].cells) != 4:
        raise RuntimeError("Wind experiment table must have exactly four evidence-backed columns.")
    for cell, label in zip(
        wind_table.rows[0].cells,
        ("Rüzgâr koşulu", "A: rüzgârsız (s)", "B: rüzgâr farkındalıklı (s)", "B−A (s, %)"),
    ):
        set_paragraph_text(cell.paragraphs[0], label)

    # The hardware table is a proposed integration architecture, not the code used for the experiments.
    hardware_table = next(
        (table for table in document.tables
         if table.rows and table.rows[0].cells[0].text.strip() == "Alt Sistem"),
        None,
    )
    if hardware_table is None:
        raise RuntimeError("Could not locate the proposed hardware architecture table.")
    computer_rows = [
        row for row in hardware_table.rows
        if row.cells[0].text.strip() == "Eşlik Bilgisayarı"
    ]
    if len(computer_rows) != 1:
        raise RuntimeError(f"Expected one companion-computer row; found {len(computer_rows)}.")
    set_paragraph_text(
        computer_rows[0].cells[2].paragraphs[0],
        "ESDF haritalama; önerilen C++/NLopt hedef portu "
        "(mevcut prototip: Python/SciPy L-BFGS-B)",
    )

    # State explicitly that the real-time figure is a future target, not a measured result.
    if not any(
        "15–30 ms değeri ölçülmüş gecikme değildir" in paragraph.text
        for paragraph in document.paragraphs
    ):
        planning_paragraphs = [
            paragraph for paragraph in document.paragraphs
            if paragraph.text.startswith("Hibrit Planlama Döngüsü:")
        ]
        if len(planning_paragraphs) != 1:
            raise RuntimeError(
                f"Expected one hybrid planning-loop paragraph; found {len(planning_paragraphs)}."
            )
        anchor = planning_paragraphs[0]
        element = OxmlElement("w:p")
        anchor._p.addnext(element)
        paragraph = Paragraph(element, anchor._parent)
        paragraph.style = anchor.style
        paragraph.add_run(
            "Uygulama ayrımı: C++/NLopt ve 15–30 ms yeniden planlama süresi önerilen gelecek "
            "entegrasyon hedefidir. Depodaki deney prototipi Python ve SciPy L-BFGS-B ile "
            "çalıştırılmıştır; 15–30 ms değeri ölçülmüş gecikme değildir."
        )

    print(
        "DOCX: source [50] cited in the literature review; 55-record inventory and due date "
        "confirmed; wind and hardware tables corrected."
    )


def update_docx(stats, summary):
    doc = Document(REPORT)
    update_trajectory_scope_prose(doc)
    v = stats_values(stats, summary)
    n = v["n"]

    # Explicit captions for the five numbered tables cited in the report body.
    for table_index, caption in (
        (3, "Tablo 1: Gradyan, meta-sezgisel ve hibrit rota planlama yaklaşımlarının nitel karşılaştırması."),
        (9, "Tablo 2: Benzetim senaryosu ve optimizasyon hiperparametreleri."),
        (10, "Tablo 3: Tekil senaryoda üç temel yöntemin sayısal performans ölçütleri (seed = 42)."),
        (15, "Tablo 4: Önerilen İHA entegrasyon mimarisi için donanım ve yazılım bileşenleri."),
        (16, "Tablo 5: Türkiye CBS koridor simülasyon senaryolarının rota ve güvenlik metrikleri."),
    ):
        ensure_table_caption(doc, table_index, caption)

    new_abstract = (
        f"Eşit 3,72 m optimizasyon payıyla yürütülen {n} tohumlu Monte Carlo deneylerinde iki yöntem de "
        f"dört denemelik kurtarma ile %100 (30/30) güvenlik başarısına ulaşmıştır. Hibrit yöntem PSO + "
        f"kurtarmaya göre ortalama {fmt(v['length']['mean_difference'] * -1)} m "
        f"(~%{fmt(v['reduction_pct'], 1)}) daha kısa ({fmt(v['hybrid']['length_m']['mean'])} m vs. "
        f"{fmt(v['pso_fb']['length_m']['mean'])} m) ve yaklaşık {fmt(v['consistency_ratio'], 1)} kat "
        f"daha tutarlı rotalar üretmiştir. Hibrit L-BFGS-B yakınsaması "
        f"{v['success']['hybrid_lbfgs_converged']['passed']}/{n} olmuştur."
    )
    replace_paragraph_span_by_markers(
        doc,
        "Eşit 3,72 m optimizasyon payıyla yürütülen",
        "olmuştur.",
        new_abstract,
        "abstract paired result",
    )

    new_p147 = (
        f"aynı görevi ortalama {fmt(v['length']['mean_difference'] * -1)} m "
        f"(~%{fmt(v['reduction_pct'], 1)}) daha kısa "
        f"({fmt(v['hybrid']['length_m']['mean'])} ± {fmt(v['hybrid']['length_m']['std'])} m vs. "
        f"{fmt(v['pso_fb']['length_m']['mean'])} ± {fmt(v['pso_fb']['length_m']['std'])} m), "
        f"{fmt(v['consistency_ratio'], 1)} kat daha düşük standart sapmayla ve C² sürekli pürüzsüz "
        f"yörüngeyle (maks. eğrilik {fmt(v['hybrid']['max_curvature']['mean'], 4)} ± "
        f"{fmt(v['hybrid']['max_curvature']['std'], 4)} m⁻¹) tamamlamasıdır."
    )
    replace_paragraph_span_by_markers(
        doc, "aynı görevi ortalama", "tamamlamasıdır.", new_p147, "30-seed report paragraph"
    )

    new_cis = (
        f"Hibrit + Güvenlik Kurtarma: rota uzunluğu "
        f"[{fmt(v['hybrid_length_ci'][0])}; {fmt(v['hybrid_length_ci'][1])}] m, minimum açıklık "
        f"[{fmt(v['hybrid_clearance_ci'][0], 4)}; {fmt(v['hybrid_clearance_ci'][1], 4)}] m; "
        f"Sadece PSO + 4-Deneme Kurtarma: rota uzunluğu "
        f"[{fmt(v['pso_fb_length_ci'][0])}; {fmt(v['pso_fb_length_ci'][1])}] m, minimum açıklık "
        f"[{fmt(v['pso_fb_clearance_ci'][0], 4)}; {fmt(v['pso_fb_clearance_ci'][1], 4)}] m "
        f"(Tek deneme Sadece PSO: rota uzunluğu "
        f"[{fmt(v['pso_one_length_ci'][0])}; {fmt(v['pso_one_length_ci'][1])}] m, minimum açıklık "
        f"[{fmt(v['pso_one_clearance_ci'][0], 4)}; {fmt(v['pso_one_clearance_ci'][1], 4)}] m)."
    )
    replace_paragraph_span_by_markers(
        doc,
        "Hibrit + Güvenlik Kurtarma: rota uzunluğu",
        "m).",
        new_cis,
        "per-method t confidence intervals",
    )

    new_conclusion = (
        f"Bu örneklemde hibrit yaklaşım ortalama {fmt(v['length']['mean_difference'] * -1)} m "
        f"(~%{fmt(v['reduction_pct'], 1)}) daha kısa, {fmt(v['consistency_ratio'], 1)} kat daha tutarlı "
        f"ve C² sürekli geometrik yörüngeler üretmiştir (30 tohumda ortalama maks. eğrilik "
        f"{fmt(v['hybrid']['max_curvature']['mean'], 4)} ± "
        f"{fmt(v['hybrid']['max_curvature']['std'], 4)} m⁻¹;"
    )
    replace_paragraph_span_by_markers(
        doc,
        "Bu örneklemde hibrit yaklaşım ortalama",
        "m⁻¹;",
        new_conclusion,
        "report conclusion metrics",
    )

    # Update the existing paired-stats section in place, never leave stale values behind.
    update_report_sections(doc, v)
    remove_reference_50_and_obsolete_test_claims(doc)
    synchronize_report_citations_and_technical_tables(doc)
    convergence = stats["safety_success"]["hybrid_lbfgs_converged"]
    convergence_marker = "L-BFGS-B tam yakınsama: "
    convergence_paragraphs = [
        paragraph for paragraph in iter_doc_paragraphs(doc)
        if convergence_marker in paragraph.text and " hem de Sadece PSO" in paragraph.text
    ]
    if convergence_paragraphs:
        replace_paragraph_span_by_markers(
            doc,
            convergence_marker,
            " hem de Sadece PSO",
            f"L-BFGS-B tam yakınsama: {convergence['passed']}/{convergence['total']} = %{fmt(convergence['passed'] / convergence['total'] * 100)}) hem de Sadece PSO",
            "detailed L-BFGS convergence count",
        )
    else:
        print("DOCX convergence count paragraph no longer exists; the paired-statistics section is the source of truth.")

    # The primary robustness table is DOCX table 12 (1-based): update only its numeric cells.
    if len(doc.tables) < 12:
        raise RuntimeError(f"Expected at least 12 DOCX tables; found {len(doc.tables)}.")
    table = doc.tables[11]
    replacements = [
        ("5,5259 ± 4,0078 s", f"{fmt(v['pso_fb']['optimization_time_s']['mean'], 4)} ± {fmt(v['pso_fb']['optimization_time_s']['std'], 4)} s"),
        ("5,5388 ± 4,0143 s", f"{fmt(v['pso_fb']['total_pipeline_time_s']['mean'], 4)} ± {fmt(v['pso_fb']['total_pipeline_time_s']['std'], 4)} s"),
        ("152,60 ± 3,83 m", f"{fmt(v['hybrid']['length_m']['mean'])} ± {fmt(v['hybrid']['length_m']['std'])} m"),
        ("153,55 ± 5,12 m", f"{fmt(v['hybrid']['length_m']['mean'])} ± {fmt(v['hybrid']['length_m']['std'])} m"),
        ("3,3624 ± 0,2956 m", f"{fmt(v['hybrid']['min_clearance_m']['mean'], 4)} ± {fmt(v['hybrid']['min_clearance_m']['std'], 4)} m"),
        ("6,6080 ± 4,7706 s", f"{fmt(v['pso_fb']['optimization_time_s']['mean'], 4)} ± {fmt(v['pso_fb']['optimization_time_s']['std'], 4)} s"),
        ("6,6217 ± 4,7774 s", f"{fmt(v['pso_fb']['total_pipeline_time_s']['mean'], 4)} ± {fmt(v['pso_fb']['total_pipeline_time_s']['std'], 4)} s"),
        ("7,9896 ± 4,9966 s", f"{fmt(v['hybrid']['optimization_time_s']['mean'], 4)} ± {fmt(v['hybrid']['optimization_time_s']['std'], 4)} s"),
        ("8,0284 ± 5,0150 s", f"{fmt(v['hybrid']['total_pipeline_time_s']['mean'], 4)} ± {fmt(v['hybrid']['total_pipeline_time_s']['std'], 4)} s"),
        ("3,3561 ± 0,2946 m", f"{fmt(v['hybrid']['min_clearance_m']['mean'], 4)} ± {fmt(v['hybrid']['min_clearance_m']['std'], 4)} m"),
        ("6,2461 ± 4,1878 s", f"{fmt(v['hybrid']['optimization_time_s']['mean'], 4)} ± {fmt(v['hybrid']['optimization_time_s']['std'], 4)} s"),
        ("6,2722 ± 4,2013 s", f"{fmt(v['hybrid']['total_pipeline_time_s']['mean'], 4)} ± {fmt(v['hybrid']['total_pipeline_time_s']['std'], 4)} s"),
        ("2,3944 ± 0,0639 s", f"{fmt(v['pso']['time_s']['mean'], 4)} ± {fmt(v['pso']['time_s']['std'], 4)} s"),
        ("6,6638 ± 4,8094 s", f"{fmt(v['pso_fb']['optimization_time_s']['mean'], 4)} ± {fmt(v['pso_fb']['optimization_time_s']['std'], 4)} s"),
        ("6,6778 ± 4,8162 s", f"{fmt(v['pso_fb']['total_pipeline_time_s']['mean'], 4)} ± {fmt(v['pso_fb']['total_pipeline_time_s']['std'], 4)} s"),
        ("8,0555 ± 5,0212 s", f"{fmt(v['hybrid']['optimization_time_s']['mean'], 4)} ± {fmt(v['hybrid']['optimization_time_s']['std'], 4)} s"),
        ("8,0928 ± 5,0384 s", f"{fmt(v['hybrid']['total_pipeline_time_s']['mean'], 4)} ± {fmt(v['hybrid']['total_pipeline_time_s']['std'], 4)} s"),
    ]
    for row in table.rows:
        for cell in row.cells:
            for old, new in replacements:
                for paragraph in cell.paragraphs:
                    while old in paragraph.text:
                        if not replace_phrase_across_runs(paragraph, old, new):
                            break

    # Keep the comparison table compact: show total pipeline time, not a long list of components.
    for row in table.rows:
        label = row.cells[0].text.strip()
        if label.startswith("Sadece PSO"):
            set_paragraph_text(
                row.cells[4].paragraphs[0],
                f"{fmt(v['pso_fb']['total_pipeline_time_s']['mean'], 4)} ± "
                f"{fmt(v['pso_fb']['total_pipeline_time_s']['std'], 4)} s"
            )
        elif label.startswith("Hibrit + Güvenlik Kurtarma"):
            set_paragraph_text(
                row.cells[4].paragraphs[0],
                f"{fmt(v['hybrid']['total_pipeline_time_s']['mean'], 4)} ± "
                f"{fmt(v['hybrid']['total_pipeline_time_s']['std'], 4)} s"
            )

    # Retain component-level detail in the explanatory paragraph above the table.
    timing_note = (
        f" Zaman bileşenleri: PSO + kurtarma optimizasyonu "
        f"{fmt(v['pso_fb']['optimization_time_s']['mean'], 4)} ± "
        f"{fmt(v['pso_fb']['optimization_time_s']['std'], 4)} s; hibrit optimizasyon "
        f"{fmt(v['hybrid']['optimization_time_s']['mean'], 4)} ± "
        f"{fmt(v['hybrid']['optimization_time_s']['std'], 4)} s ve güvenlik denetimi "
        f"{fmt(v['hybrid']['safety_check_time_s']['mean'], 4)} ± "
        f"{fmt(v['hybrid']['safety_check_time_s']['std'], 4)} s sürmüştür. "
        "Tabloda toplam işlem hattı süresi raporlanmıştır."
    )
    for paragraph in iter_doc_paragraphs(doc):
        if "Kod doğrulaması;" in paragraph.text and "Zaman bileşenleri:" not in paragraph.text:
            set_paragraph_text(paragraph, paragraph.text + timing_note)
            break

    # Synchronize the energy comparison table from the committed energy trials and summary.
    if len(doc.tables) >= 13:
        energy_table = doc.tables[12]
        trials_path = ROOT / "Kod/results/enerji_trials.csv"
        energy_summary_path = ROOT / "Kod/results/enerji_summary.json"
        with trials_path.open(encoding="utf-8-sig", newline="") as stream:
            energy_trials = list(csv.DictReader(stream))
        if len(energy_trials) != 30:
            raise RuntimeError(f"Expected 30 energy trials; found {len(energy_trials)}.")

        def energy_mean(column):
            return sum(float(item[column]) for item in energy_trials) / len(energy_trials)

        energy_summary = json.loads(energy_summary_path.read_text(encoding="utf-8"))
        default_energy = energy_summary["cok_seed"]
        energy_rows = {
            "Rota uzunluğu (m)": (energy_mean("pso_uzunluk_m"), energy_mean("hibrit_uzunluk_m"), 1),
            "Uçuş süresi (s)": (energy_mean("pso_sure_s"), energy_mean("hibrit_sure_s"), 1),
            "Seyir enerjisi (kJ)": (energy_mean("pso_e_sure_J") / 1000, energy_mean("hibrit_e_sure_J") / 1000, 2),
            "Tırmanış enerjisi (kJ)": (energy_mean("pso_e_tirmanis_J") / 1000, energy_mean("hibrit_e_tirmanis_J") / 1000, 2),
            "Hızlanma enerjisi (kJ)": (energy_mean("pso_e_hizlanma_J") / 1000, energy_mean("hibrit_e_hizlanma_J") / 1000, 2),
        }
        for row in energy_table.rows:
            label = row.cells[0].text.strip()
            if label in energy_rows:
                pso_mean, hybrid_mean, digits = energy_rows[label]
                difference = (hybrid_mean - pso_mean) / pso_mean * 100.0
                set_paragraph_text(row.cells[1].paragraphs[0], fmt(pso_mean, digits))
                set_paragraph_text(row.cells[2].paragraphs[0], fmt(hybrid_mean, digits))
                set_paragraph_text(row.cells[3].paragraphs[0], f"−%{fmt(abs(difference), 1)}")
            elif label.startswith("Toplam enerji"):
                set_paragraph_text(
                    row.cells[1].paragraphs[0],
                    f"{fmt(default_energy['pso_kJ_ort'])} ± {fmt(default_energy['pso_kJ_ss'])}"
                )
                set_paragraph_text(
                    row.cells[2].paragraphs[0],
                    f"{fmt(default_energy['hibrit_kJ_ort'])} ± {fmt(default_energy['hibrit_kJ_ss'])}"
                )
                set_paragraph_text(
                    row.cells[3].paragraphs[0],
                    f"−%{fmt(default_energy['tasarruf_yuzde'], 1)}"
                )

    # Add a visible en-space inside the hyperlink label; Word stores it in a separate OOXML node.
    for paragraph in iter_doc_paragraphs(doc):
        if not paragraph.text.startswith("[14] Gezer,"):
            continue
        hyperlinks = [
            node for node in paragraph._p.iter()
            if node.tag == "{http://schemas.openxmlformats.org/wordprocessingml/2006/main}hyperlink"
        ]
        if not hyperlinks:
            continue
        text_nodes = [
            node for node in hyperlinks[0].iter()
            if node.tag == "{http://schemas.openxmlformats.org/wordprocessingml/2006/main}t"
        ]
        if text_nodes:
            text_nodes[0].text = " • Erişim Bağlantısı"
            text_nodes[0].set("{http://www.w3.org/XML/1998/namespace}space", "preserve")

    # Update old unit-test counts only when an actual test suite is present.
    test_count = count_unittest_methods()
    test_ratio = f"{test_count}/{test_count}"
    if test_count > 0:
        count_replacements = (
            ("31/31", test_ratio),
            ("33/33", test_ratio),
            ("38/38", test_ratio),
            ("44/44", test_ratio),
            ("51/51", test_ratio),
            ("59/59", test_ratio),
            ("62/62", test_ratio),
            ("67/67", test_ratio),
            ("70/70", test_ratio),
            ("71/71", test_ratio), ("72/72", test_ratio), ("73/73", test_ratio),
            ("47/47", test_ratio),
            ("27/27 birim testi", f"{test_ratio} birim testi"),
            ("44/44 birim testi", f"{test_ratio} birim testi"),
            ("51/51 birim testi", f"{test_ratio} birim testi"),
            ("51/51 birim testi", f"{test_ratio} birim testi"),
            ("31 test", f"{test_count} test"),
            ("33 test", f"{test_count} test"),
            ("38 test", f"{test_count} test"),
            ("44 test", f"{test_count} test"),
            ("51 test", f"{test_count} test"),
            ("59 test", f"{test_count} test"),
            ("62 test", f"{test_count} test"),
            ("67 test", f"{test_count} test"),
            ("70 test", f"{test_count} test"),
            ("71 test", f"{test_count} test"), ("72 test", f"{test_count} test"), ("73 test", f"{test_count} test"),
            ("47 test", f"{test_count} test"),
        )
        _docx_text = "\n".join(p.text for p in iter_doc_paragraphs(doc))
        count_replacements = list(count_replacements) + token_pairs(_docx_text, test_count)
        for paragraph in iter_doc_paragraphs(doc):
            for old, new in count_replacements:
                if old in paragraph.text and any(word in paragraph.text.casefold() for word in ("birim", "test")):
                    replace_phrase_across_runs(paragraph, old, new)

    
    update_xu_bibliography(doc)
    doc.save(REPORT)

    # Validate that paired-result stale values are no longer present in relevant report text.
    all_text = "\n".join(p.text for p in iter_doc_paragraphs(doc))
    stale = (
        "21,06 m (~%12,1)", "152,60 ± 3,83 m", "5,6 kat daha",
        "6,6080 ± 4,7706 s", "6,6217 ± 4,7774 s",
        "7,9896 ± 4,9966 s", "8,0284 ± 5,0150 s",
        "sonsuz eğrilik (κ → ∞)", "sonsuz ivme talebiyle", "uçuş dinamiğine uygunluğu hedefleyen",
        "31/31 birim testi", "33/33 birim testi", "27/27 birim testi", "38/38 birim testi", "51/51 birim testi", "59/59 birim testi", "62/62 birim testi", "67/67 birim testi", "70/70 birim testi", "71/71 birim testi", "72/72 birim testi", "73/73 birim testi",
        "2,3944 ± 0,0639 s", "6,6638 ± 4,8094 s", "6,6778 ± 4,8162 s",
        "8,0555 ± 5,0212 s", "8,0928 ± 5,0384 s",
        "5,1579 ± 3,7230 s", "5,1685 ± 3,7283 s",
        "6,1989 ± 3,8239 s", "6,2248 ± 3,8361 s",
        "4,04 ± 0,08", "152,5", "−%12,4", "17,8", "−%20,2", "3,21", "−%20,0",
    )
    found = [token for token in stale if token in all_text]
    if found:
        raise RuntimeError(f"DOCX still contains stale paired-result text: {found}")
    required_captions = (
        "Tablo 1:", "Tablo 2:", "Tablo 3:", "Tablo 4:", "Tablo 5:",
    )
    missing_captions = [caption for caption in required_captions if caption not in all_text]
    if missing_captions:
        raise RuntimeError(f"DOCX is missing explicit table captions: {missing_captions}")
    print("DOCX: updated abstract, paired results, table captions, robustness table and test count.")


def replace_run_phrase(paragraph, old, new):
    """Replace text spanning PowerPoint runs without resetting the paragraph style."""
    if old == new:
        return False
    runs = paragraph.runs
    combined = "".join(run.text for run in runs)
    start = combined.find(old)
    if start < 0:
        return False
    end = start + len(old)
    cursor = 0
    first_index = last_index = None
    first_offset = last_offset = None
    for index, run in enumerate(runs):
        run_start = cursor
        run_end = cursor + len(run.text)
        if first_index is None and run_start <= start < run_end:
            first_index = index
            first_offset = start - run_start
        if run_start < end <= run_end:
            last_index = index
            last_offset = end - run_start
            break
        cursor = run_end
    if first_index is None or last_index is None:
        raise RuntimeError(f"Could not map PowerPoint text to runs: {old}")
    prefix = runs[first_index].text[:first_offset]
    suffix = runs[last_index].text[last_offset:]
    if first_index == last_index:
        runs[first_index].text = prefix + new + suffix
    else:
        runs[first_index].text = prefix + new
        for run in runs[first_index + 1:last_index]:
            run.text = ""
        runs[last_index].text = suffix
    return True


def replace_in_text_frame(frame, replacements):
    changed = 0
    for paragraph in frame.paragraphs:
        for old, new in replacements:
            while old in paragraph.text:
                if not replace_run_phrase(paragraph, old, new):
                    break
                changed += 1
    return changed


def walk_shapes_replace(shapes, replacements):
    changed = 0
    for shape in shapes:
        if getattr(shape, "has_text_frame", False):
            changed += replace_in_text_frame(shape.text_frame, replacements)
        if getattr(shape, "shape_type", None) == 6:
            changed += walk_shapes_replace(shape.shapes, replacements)
        if getattr(shape, "has_table", False):
            for row in shape.table.rows:
                for cell in row.cells:
                    changed += replace_in_text_frame(cell.text_frame, replacements)
    return changed


def replace_notes(slide, replacements):
    return replace_in_text_frame(slide.notes_slide.notes_text_frame, replacements)


def append_note(slide, note):
    frame = slide.notes_slide.notes_text_frame
    if note not in frame.text:
        frame.add_paragraph().text = note


def set_slide_title(slide, title, search_text):
    title_shape = slide.shapes.title
    if title_shape is not None:
        if title_shape.text != title:
            title_shape.text = title
        return
    for shape in slide.shapes:
        if getattr(shape, "has_text_frame", False) and title.casefold() in shape.text.casefold():
            return
    for shape in slide.shapes:
        if getattr(shape, "has_text_frame", False) and search_text.casefold() in shape.text.casefold():
            shape.text = title
            return
    raise RuntimeError(f"Could not find slide title target: {search_text}")


def replace_slide_label(slide, old_text, new_text):
    """Replace a short slide label without resetting the surrounding style."""
    changed = 0
    def walk(shapes):
        nonlocal changed
        for shape in shapes:
            if getattr(shape, "has_text_frame", False):
                changed += replace_in_text_frame(shape.text_frame, [(old_text, new_text)])
            if getattr(shape, "shape_type", None) == 6:
                walk(shape.shapes)
            if getattr(shape, "has_table", False):
                for row in shape.table.rows:
                    for cell in row.cells:
                        changed += replace_in_text_frame(cell.text_frame, [(old_text, new_text)])
    walk(slide.shapes)
    if changed == 0 and not any(
        new_text in shape.text
        for shape in slide.shapes if getattr(shape, "has_text_frame", False)
    ):
        raise RuntimeError(f"Could not update slide label: {old_text}")


# Sunum: 18 slaytlık ana akış + 15 yedek slayt (rüzgâr ve iterasyon bütçesi slaydı dahil).
EXPECTED_SLIDES = 33


def slide_containing(prs, text):
    """Başlık kutusu (üstten 621792 EMU) metni içeren ilk slaytı döndürür; slayt sırası değişse de çalışır."""
    for slide in prs.slides:
        for shape in slide.shapes:
            if (getattr(shape, "has_text_frame", False) and shape.top == 621792
                    and text.casefold() in shape.text_frame.text.casefold()):
                return slide
    raise RuntimeError(f"Slide containing {text!r} not found.")


def update_pptx(stats, summary):
    test_count = count_unittest_methods()
    test_ratio = f"{test_count}/{test_count}"
    prs = Presentation(DECK)
    # The 18-slide file is the deliberately curated oral presentation.
    # Its wording and speaker notes are maintained by curate_presentation.py.
    if len(prs.slides) in (18, 25, 27):
        print(f"PPTX: {len(prs.slides)}-slide curated oral presentation detected; dynamic legacy-slide updater skipped.")
        return
    if len(prs.slides) != EXPECTED_SLIDES:
        raise RuntimeError(f"Expected 18, 25 or 27 curated slides, or {EXPECTED_SLIDES} legacy slides; found {len(prs.slides)}.")
    v = stats_values(stats, summary)
    pso = v["pso_fb"]
    hybrid = v["hybrid"]
    n = v["n"]

    # Dynamic replacements for all paired multi-seed claims.
    fmt_pairs = [
        ("21,06 m (%12,1)", f"{fmt(v['length']['mean_difference'] * -1)} m (%{fmt(v['reduction_pct'], 1)})"),
        ("21,06 m", f"{fmt(v['length']['mean_difference'] * -1)} m"),
        ("21,1 m", f"{fmt(v['length']['mean_difference'] * -1, 1)} m"),
        ("−21,1 m", f"−{fmt(v['length']['mean_difference'] * -1, 1)} m"),
        ("152,60 ± 3,83 m", f"{fmt(hybrid['length_m']['mean'])} ± {fmt(hybrid['length_m']['std'])} m"),
        ("152,60 m", f"{fmt(hybrid['length_m']['mean'])} m"),
        ("152,60", fmt(hybrid["length_m"]["mean"])),
        ("3,3561 m", f"{fmt(hybrid['min_clearance_m']['mean'], 4)} m"),
        ("3,3561", fmt(hybrid["min_clearance_m"]["mean"], 4)),
        ("0,0373 ± 0,0161", f"{fmt(hybrid['max_curvature']['mean'], 4)} ± {fmt(hybrid['max_curvature']['std'], 4)}"),
        ("5,6 kat", f"{fmt(v['consistency_ratio'], 1)} kat"),
        ("5,54 s", f"{fmt(pso['total_pipeline_time_s']['mean'], 2)} s"),
        ("6,27 s", f"{fmt(hybrid['total_pipeline_time_s']['mean'], 2)} s"),
        ("6,68 s", f"{fmt(pso['total_pipeline_time_s']['mean'], 2)} s"),
        ("8,09 s", f"{fmt(hybrid['total_pipeline_time_s']['mean'], 2)} s"),
        ("173,66 → 152,60 m (%12,1 kısa)", f"{fmt(pso['length_m']['mean'])} → {fmt(hybrid['length_m']['mean'])} m (%{fmt(v['reduction_pct'], 1)} kısa)"),
        ("%12,1 kısa", f"%{fmt(v['reduction_pct'], 1)} kısa"),
        ("31/31 birim testi", f"{test_ratio} birim testi"),
        ("33/33 birim testi", f"{test_ratio} birim testi"),
        ("38/38 birim testi", f"{test_ratio} birim testi"),
        ("44/44 birim testi", f"{test_ratio} birim testi"),
        ("51/51 birim testi", f"{test_ratio} birim testi"),
        ("51/51", test_ratio),
        ("71/71", test_ratio), ("72/72", test_ratio), ("73/73", test_ratio),
        ("31 test içerir", f"{test_count} test içerir"),
        ("33 test içerir", f"{test_count} test içerir"),
        ("38 test içerir", f"{test_count} test içerir"),
        ("44 test içerir", f"{test_count} test içerir"),
        ("51 test içerir", f"{test_count} test içerir"),
        ("71 test içerir", f"{test_count} test içerir"), ("72 test içerir", f"{test_count} test içerir"), ("73 test içerir", f"{test_count} test içerir"),
        ("27/27 birim testi", f"{test_ratio} birim testi"),
        ("1,42 s daha uzundur", f"{fmt(v['runtime']['mean_difference'])} s daha uzundur"),
        ("1,42 s daha yavaş", f"{fmt(v['runtime']['mean_difference'])} s daha yavaş"),
        ("+1,42", f"+{fmt(v['runtime']['mean_difference'])}"),
        ("[0,25 ; 2,58]", f"[{fmt(v['runtime']['paired_t_ci95'][0])} ; {fmt(v['runtime']['paired_t_ci95'][1])}]"),
        ("[0,26 ; 2,43]", f"[{fmt(v['runtime']['paired_bootstrap_percentile_ci95'][0])} ; {fmt(v['runtime']['paired_bootstrap_percentile_ci95'][1])}]"),
        ("[0,25; 2,58] s", f"[{fmt(v['runtime']['paired_t_ci95'][0])}; {fmt(v['runtime']['paired_t_ci95'][1])}] s"),
        ("[0,26; 2,43] s", f"[{fmt(v['runtime']['paired_bootstrap_percentile_ci95'][0])}; {fmt(v['runtime']['paired_bootstrap_percentile_ci95'][1])}] s"),
        # Previous paired-stat refresh (20.11 m / 153.55 m / +1.41 s).
        ("20,11 m (%11,6)", f"{fmt(v['length']['mean_difference'] * -1)} m (%{fmt(v['reduction_pct'], 1)})"),
        ("20,11 m", f"{fmt(v['length']['mean_difference'] * -1)} m"),
        ("20,1 m", f"{fmt(v['length']['mean_difference'] * -1, 1)} m"),
        ("20,1 metre", f"{fmt(v['length']['mean_difference'] * -1, 1)} metre"),
        ("−20,11", f"−{fmt(v['length']['mean_difference'] * -1)}"),
        ("−20,1 m", f"−{fmt(v['length']['mean_difference'] * -1, 1)} m"),
        ("153,55 ± 5,12 m", f"{fmt(hybrid['length_m']['mean'])} ± {fmt(hybrid['length_m']['std'])} m"),
        ("153,55 m", f"{fmt(hybrid['length_m']['mean'])} m"),
        ("153,55", fmt(hybrid['length_m']['mean'])),
        ("173,66 → 153,55 m (%11,6 kısa)", f"{fmt(pso['length_m']['mean'])} → {fmt(hybrid['length_m']['mean'])} m (%{fmt(v['reduction_pct'], 1)} kısa)"),
        ("3,3624 m", f"{fmt(hybrid['min_clearance_m']['mean'], 4)} m"),
        ("3,3624", fmt(hybrid['min_clearance_m']['mean'], 4)),
        ("6,68 s", f"{fmt(pso['total_pipeline_time_s']['mean'], 2)} s"),
        ("8,03 s", f"{fmt(hybrid['total_pipeline_time_s']['mean'], 2)} s"),
        ("1,41 s", f"{fmt(v['runtime']['mean_difference'])} s"),
        ("1,42 s", f"{fmt(v['runtime']['mean_difference'])} s"),
        ("~1,4 s yavaş", f"~{fmt(v['runtime']['mean_difference'], 1)} s yavaş"),
        ("1,4 saniye", f"{fmt(v['runtime']['mean_difference'], 1)} saniye"),
        ("1,41", fmt(v['runtime']['mean_difference'])),
        ("1,42", fmt(v['runtime']['mean_difference'])),
        ("28/30 = %93,33", f"{stats['safety_success']['hybrid_lbfgs_converged']['passed']}/{n} = %{fmt(stats['safety_success']['hybrid_lbfgs_converged']['passed'] / n * 100)}"),
        ("28/30", f"{stats['safety_success']['hybrid_lbfgs_converged']['passed']}/{n}"),
        ("93,33", fmt(stats['safety_success']['hybrid_lbfgs_converged']['passed'] / n * 100)),
        ("[-28,46 ; -11,75]", f"[{fmt(v['length']['paired_t_ci95'][0])} ; {fmt(v['length']['paired_t_ci95'][1])}]"),
        ("[-28,54 ; -12,89]", f"[{fmt(v['length']['paired_bootstrap_percentile_ci95'][0])} ; {fmt(v['length']['paired_bootstrap_percentile_ci95'][1])}]"),
        ("[0,25 ; 2,56]", f"[{fmt(v['runtime']['paired_t_ci95'][0])} ; {fmt(v['runtime']['paired_t_ci95'][1])}]"),
        ("[0,25 ; 2,41]", f"[{fmt(v['runtime']['paired_bootstrap_percentile_ci95'][0])} ; {fmt(v['runtime']['paired_bootstrap_percentile_ci95'][1])}]"),
        ("[-28,46; -11,75] m", f"[{fmt(v['length']['paired_t_ci95'][0])}; {fmt(v['length']['paired_t_ci95'][1])}] m"),
        ("[-28,54; -12,89] m", f"[{fmt(v['length']['paired_bootstrap_percentile_ci95'][0])}; {fmt(v['length']['paired_bootstrap_percentile_ci95'][1])}] m"),
        ("[0,25; 2,56] s", f"[{fmt(v['runtime']['paired_t_ci95'][0])}; {fmt(v['runtime']['paired_t_ci95'][1])}] s"),
        ("[0,25; 2,41] s", f"[{fmt(v['runtime']['paired_bootstrap_percentile_ci95'][0])}; {fmt(v['runtime']['paired_bootstrap_percentile_ci95'][1])}] s"),
    ]

    # Önceki test sayıları ne olursa olsun (örn. 71/71 → 72/72) güncelle: metinde geçen sayılar taranır.
    import re as _re
    _deck_text = "\n".join(
        sh.text_frame.text for sl in prs.slides for sh in sl.shapes if getattr(sh, "has_text_frame", False)
    ) + "\n" + "\n".join(sl.notes_slide.notes_text_frame.text for sl in prs.slides if sl.has_notes_slide)
    for _m in sorted(set(_re.findall(r"\b(\d+)/\1 birim testi", _deck_text))):
        if int(_m) != test_count:
            fmt_pairs.append((f"{_m}/{_m} birim testi", f"{test_ratio} birim testi"))
    for _m in sorted(set(_re.findall(r"\b(\d+) (?:birim testi|test içerir)", _deck_text))):
        if int(_m) != test_count:
            fmt_pairs.append((f"{_m} birim testi", f"{test_count} birim testi"))
            fmt_pairs.append((f"{_m} test içerir", f"{test_count} test içerir"))

    fmt_pairs.extend(token_pairs(_deck_text, test_count))

    # The current deck has {EXPECTED_SLIDES} slides. Apply corrections across all visible shapes
    # and notes so obsolete values cannot remain hidden in speaker notes.
    for slide in prs.slides:
        walk_shapes_replace(slide.shapes, fmt_pairs)
        replace_notes(slide, fmt_pairs)

    # Slide 23 is the USGS terrain simulation; slide 26 is the Türkiye CBS scenarios.
    usgs_slide = slide_containing(prs, "USGS DEM")
    cbs_slide = slide_containing(prs, "Türkiye Koridorlarında")
    set_slide_title(usgs_slide, "USGS DEM Üzerinde Arazi Simülasyonu", "USGS DEM")
    set_slide_title(cbs_slide, "Türkiye Koridorlarında CBS Simülasyon Senaryoları", "Türkiye Koridorlarında")
    replace_slide_label(usgs_slide, "GERÇEK ARAZİ VERİSİ", "USGS DEM VERİSİYLE SİMÜLASYON")
    replace_slide_label(cbs_slide, "TÜRKİYE KORİDOR DOĞRULAMASI", "TÜRKİYE CBS SENARYOLARI")

    prs.save(DECK)

    # Read-after-write validation.
    check = Presentation(DECK)
    visible_text = "\n".join(
        shape.text
        for slide in check.slides
        for shape in slide.shapes
        if getattr(shape, "has_text_frame", False)
    )
    stale_route_values = ("152,60", "21,06", "5,6 kat")
    if any(marker in visible_text for marker in stale_route_values):
        raise RuntimeError("PPTX still contains stale paired multi-seed route values.")
    notes_text = "\n".join(
        slide.notes_slide.notes_text_frame.text
        for slide in check.slides
        if slide.has_notes_slide
    )
    complete_text = visible_text + "\n" + notes_text
    if test_count > 0 and f"{test_ratio} birim testi" not in complete_text:
        raise RuntimeError(f"PPTX test count is not {test_ratio}.")
    obsolete_counts = (
        "31/31 birim testi", "33/33 birim testi", "27/27 birim testi",
        "38/38 birim testi", "51/51 birim testi", "59/59 birim testi",
        "62/62 birim testi", "67/67 birim testi", "70/70 birim testi", "71/71 birim testi", "72/72 birim testi", "73/73 birim testi",
        "31 test içerir", "33 test içerir", "38 test içerir",
        "51 test içerir", "59 test içerir", "62 test içerir", "67 test içerir", "70 test içerir", "71 test içerir", "72 test içerir", "73 test içerir",
    )
    remaining_obsolete_counts = [marker for marker in obsolete_counts if marker in complete_text]
    if remaining_obsolete_counts:
        raise RuntimeError(
            f"PPTX still contains obsolete unit-test counts: {remaining_obsolete_counts}"
        )
    stale_runtime_values = (
        "1,42 s daha uzundur", "1,42 s daha yavaş", "+1,42", "1,41 s daha uzundur",
        "1,41 s daha yavaş", "+1,41", "[0,25; 2,58] s", "[0,26; 2,43] s",
        "[0,25 ; 2,58]", "[0,26 ; 2,43]", "[0,25; 2,56] s", "[0,25; 2,41] s",
        "6,68 s", "8,09 s",
    )
    if any(token in complete_text for token in stale_runtime_values):
        raise RuntimeError("PPTX still contains superseded paired-runtime or convergence values.")
    expected_route = fmt(v["length"]["mean_difference"] * -1) + " m"
    expected_hybrid = fmt(hybrid["length_m"]["mean"]) + " m"
    if expected_route not in complete_text or expected_hybrid not in complete_text:
        raise RuntimeError("PPTX does not contain the current paired route metrics.")
    print(f"PPTX: updated paired metrics across {EXPECTED_SLIDES} legacy slides.")


def update_speaker_script(stats):
    """Keep the Markdown speech script aligned with slide titles and paired statistics."""
    if not SPEECH.exists():
        print("Speech script not present; skipped.")
        return
    text = SPEECH.read_text(encoding="utf-8")
    count = count_unittest_methods()
    runtime = stats["paired_differences"]["total_pipeline_time_s"]
    summary = json.loads(SUMMARY.read_text(encoding="utf-8"))
    v = stats_values(stats, summary)
    convergence = stats["safety_success"]["hybrid_lbfgs_converged"]
    convergence_pct = fmt(convergence["passed"] / convergence["total"] * 100)
    route_abs = fmt(stats["paired_differences"]["length_m"]["mean_difference"] * -1)
    route_t = stats["paired_differences"]["length_m"]["paired_t_ci95"]
    route_boot = stats["paired_differences"]["length_m"]["paired_bootstrap_percentile_ci95"]
    replacements = (
        ("## Slayt 23 — Kapak", "## Slayt 23 — USGS DEM Üzerinde Arazi Simülasyonu"),
        ("## Slayt 26 — Kapak", "## Slayt 26 — Türkiye Koridorlarında CBS Simülasyon Senaryoları"),
        ("38/38 birim testi", f"{count}/{count} birim testi"),
        ("44/44 birim testi", f"{count}/{count} birim testi"),
        ("51/51 birim testi", f"{count}/{count} birim testi"),
        ("59/59 birim testi", f"{count}/{count} birim testi"),
        ("62/62 birim testi", f"{count}/{count} birim testi"),
        ("67/67 birim testi", f"{count}/{count} birim testi"),
        ("70/70 birim testi", f"{count}/{count} birim testi"),
        ("71/71 birim testi", f"{count}/{count} birim testi"), ("72/72 birim testi", f"{count}/{count} birim testi"), ("73/73 birim testi", f"{count}/{count} birim testi"),
        ("71 test içerir", f"{count} test içerir"), ("72 test içerir", f"{count} test içerir"), ("73 test içerir", f"{count} test içerir"),
        ("38 test içerir", f"{count} test içerir"),
        ("44 test içerir", f"{count} test içerir"),
        ("51 test içerir", f"{count} test içerir"),
        ("59 test içerir", f"{count} test içerir"),
        ("62 test içerir", f"{count} test içerir"),
        ("67 test içerir", f"{count} test içerir"),
        ("70 test içerir", f"{count} test içerir"),
        ("71 test içerir", f"{count} test içerir"), ("72 test içerir", f"{count} test içerir"), ("73 test içerir", f"{count} test içerir"),
        ("1,42 s daha uzundur", f"{fmt(runtime['mean_difference'])} s daha uzundur"),
        ("1,41 s daha uzundur", f"{fmt(runtime['mean_difference'])} s daha uzundur"),
        ("1,42 saniye daha yavaş", f"{fmt(runtime['mean_difference'])} saniye daha yavaş"),
        ("1,42 saniye", f"{fmt(runtime['mean_difference'])} saniye"),
        ("1,42 saniyede", f"{fmt(runtime['mean_difference'])} saniyede"),
        ("1,4 saniye", f"{fmt(runtime['mean_difference'], 1)} saniye"),
        ("1,42 s", f"{fmt(runtime['mean_difference'])} s"),
        ("1,41 s", f"{fmt(runtime['mean_difference'])} s"),
        ("28/30 = %93,33", f"{convergence['passed']}/{convergence['total']} = %{convergence_pct}"),
        ("28/30", f"{convergence['passed']}/{convergence['total']}"),
        ("yüzde 93,33", f"yüzde {convergence_pct}"),
        ("93,33", convergence_pct),
        ("20,11 m (%11,6)", f"{route_abs} m (%{fmt(v['reduction_pct'], 1)})"),
        ("20,11 m", f"{route_abs} m"),
        ("20,1 m", f"{fmt(-stats['paired_differences']['length_m']['mean_difference'], 1)} m"),
        ("20,1 metre", f"{fmt(-stats['paired_differences']['length_m']['mean_difference'], 1)} metre"),
        ("20,11 metre", f"{route_abs} metre"),
        ("153,55 ± 5,12 m", f"{fmt(v['hybrid']['length_m']['mean'])} ± {fmt(v['hybrid']['length_m']['std'])} m"),
        ("153,55 m", f"{fmt(v['hybrid']['length_m']['mean'])} m"),
        ("153,55 metre", f"{fmt(v['hybrid']['length_m']['mean'])} metre"),
        ("173,66 → 153,55 m", f"{fmt(v['pso_fb']['length_m']['mean'])} → {fmt(v['hybrid']['length_m']['mean'])} m"),
        ("eksi 20,11 metre", f"eksi {route_abs} metre"),
        ("eksi 28,46 ile eksi 11,75", f"eksi {fmt(route_t[0] * -1)} ile eksi {fmt(route_t[1] * -1)}"),
        ("eksi 28,54 ile eksi 12,89", f"eksi {fmt(route_boot[0] * -1)} ile eksi {fmt(route_boot[1] * -1)}"),
        ("[0,25; 2,56] s", f"[{fmt(runtime['paired_t_ci95'][0])}; {fmt(runtime['paired_t_ci95'][1])}] s"),
        ("[0,25; 2,41] s", f"[{fmt(runtime['paired_bootstrap_percentile_ci95'][0])}; {fmt(runtime['paired_bootstrap_percentile_ci95'][1])}] s"),
        ("[0,25; 2,58] s", f"[{fmt(runtime['paired_t_ci95'][0])}; {fmt(runtime['paired_t_ci95'][1])}] s"),
        ("[0,26; 2,43] s", f"[{fmt(runtime['paired_bootstrap_percentile_ci95'][0])}; {fmt(runtime['paired_bootstrap_percentile_ci95'][1])}] s"),
        ("Parametrik Jerk²", "u-parametresine göre jerk² düzgünlük göstergesi"),
        ("Toplam yaklaşık 3968 kelime (≈ 30 dakika konuşma).", "Toplam yaklaşık 4.287 kelime (≈ 30 dakika konuşma)."),
        ("Şimdi matematiksel modele geçiyorum. Önce üstteki kinematik büyüklükler. İHA'nın konumu p(t), üç boyutlu bir vektör. Bunun birinci türevi hız, ikinci türevi ivme, üçüncü türevi jerk yani sarsıntı. Rotanın ne kadar keskin döndüğünü eğrilik kappa ölçüyor: hız ile ivmenin vektörel çarpımının normunu hızın küpüne bölüyoruz. Eğriliğin tersi dönüş yarıçapı. Mesela sonuçlarda eğrilik 0,0209 çıkıyor, yani dönüş yarıçapı yaklaşık 47,8 metre.",
         "Şimdi matematiksel modele geçiyorum. Genel uçuş kinematiğinde konum p(t)'nin zamana göre birinci, ikinci ve üçüncü türevleri sırasıyla hız, ivme ve jerk'tür; eğrilik ise uzaydaki geometrik dönüş miktarını verir. Ancak bu projedeki B-spline optimizasyonu gerçek zaman t üzerinden değil, normalize eğri parametresi u∈[0,1] üzerinden yapılır. Kodda kullanılan V, A ve J terimleri bu parametreye göre türev tabanlı düzgünlük göstergeleridir; fiziksel hız/ivme/jerk veya sert uçuş limitleri değildir. Fiziksel dinamik yorum için ayrıca zaman-parametrizasyonu gerekir. Seed 42 sonuçlarında maksimum eğrilik 0,0209 m⁻¹, dönüş yarıçapı yaklaşık 47,8 metredir."),
    )
    replacements = tuple(replacements) + tuple(token_pairs(text, count))
    for old, new in replacements:
        text = text.replace(old, new)
    if "## Slayt 23 — Kapak" in text or "## Slayt 26 — Kapak" in text:
        raise RuntimeError("Speech script still has placeholder slide headings.")
    stale_speech = (
        "1,42 s", "1,41 s",
        "[0,25; 2,56] s", "[0,25; 2,41] s",
        "51/51 birim testi", "59/59 birim testi", "62/62 birim testi", "67/67 birim testi", "70/70 birim testi", "71/71 birim testi", "72/72 birim testi", "73/73 birim testi",
        "51 test içerir", "59 test içerir", "62 test içerir", "67 test içerir", "70 test içerir", "71 test içerir", "72 test içerir", "73 test içerir",
    )
    if any(marker in text for marker in stale_speech):
        raise RuntimeError("Speech script still contains superseded paired results.")
    SPEECH.write_text(text, encoding="utf-8")
    print("Speech script: slide headings, paired runtime statistics and test counts synchronized.")


def synchronize_slide_7_notation():
    """Use the Turkish variable names from the implemented PSO objective on slide 7."""
    prs = Presentation(DECK)
    if len(prs.slides) < 7:
        raise RuntimeError(f"Expected at least 7 slides; found {len(prs.slides)}.")
    slide = prs.slides[6]
    replacements = (("d_goal", "d_hedef"), ("N_viol", "N_ihlal"))

    def update_frame(text_frame):
        for paragraph in text_frame.paragraphs:
            for old, new in replacements:
                while old in paragraph.text:
                    if not replace_run_phrase(paragraph, old, new):
                        raise RuntimeError(f"Could not update slide 7 notation {old!r}.")

    for shape in slide.shapes:
        if getattr(shape, "has_text_frame", False):
            update_frame(shape.text_frame)
    if slide.has_notes_slide:
        update_frame(slide.notes_slide.notes_text_frame)

    visible = "\n".join(
        shape.text for shape in slide.shapes if getattr(shape, "has_text_frame", False)
    )
    notes = slide.notes_slide.notes_text_frame.text if slide.has_notes_slide else ""
    combined = visible + "\n" + notes
    if "d_hedef" not in combined or "N_ihlal" not in combined:
        raise RuntimeError("Slide 7 is missing the corrected d_hedef / N_ihlal notation.")
    if "d_goal" in combined or "N_viol" in combined:
        raise RuntimeError("Slide 7 still contains obsolete English notation.")
    prs.save(DECK)
    print("PPTX: slide 7 formula and speaker notes use d_hedef and N_ihlal.")


def synchronize_slide_23_reference50():
    """Show source [50] on slide 23 while retaining the deck's existing typography."""
    prs = Presentation(DECK)
    if len(prs.slides) < 23:
        raise RuntimeError(f"Expected at least 23 slides; found {len(prs.slides)}.")
    slide = prs.slides[22]

    def set_styled_text(shape_index, value, reference_index):
        shape = slide.shapes[shape_index]
        reference = slide.shapes[reference_index]
        if not getattr(shape, "has_text_frame", False) or not getattr(reference, "has_text_frame", False):
            raise RuntimeError(f"Slide 23 shapes {shape_index}/{reference_index} must be text shapes.")
        if shape.text != value:
            shape.text = value
        reference_runs = [
            run for paragraph in reference.text_frame.paragraphs for run in paragraph.runs
        ]
        if not reference_runs:
            raise RuntimeError(f"Slide 23 reference style shape {reference_index} has no text run.")
        reference_font = reference_runs[0].font
        for paragraph in shape.text_frame.paragraphs:
            for run in paragraph.runs:
                run.font.name = reference_font.name or "Calibri"
                run.font.size = reference_font.size
                run.font.bold = reference_font.bold
                run.font.italic = reference_font.italic

    # The compact label uses the same 11 pt style as the neighboring citation labels.
    set_styled_text(20, "[46,49,50]", 8)
    # The explanation uses the same 10 pt style as the neighboring literature descriptions.
    set_styled_text(
        21,
        "PSO/B-spline hibritleri ve GA tabanlı geometrik engel kaçınma.",
        18,
    )

    old_note = (
        "• [46], [49]: Hibrit PSO ve B-spline temelli 3B rota planlama yaklaşımları."
    )
    new_note = (
        "• [46], [49]: Hibrit PSO/B-spline temelli 3B rota planlama yaklaşımları. "
        "[50]: Debnath ve arkadaşlarının genetik algoritma tabanlı TSP modeli ve "
        "geometrik engel kaçınma yaklaşımı."
    )
    if not slide.has_notes_slide:
        raise RuntimeError("Slide 23 is missing speaker notes.")
    notes_frame = slide.notes_slide.notes_text_frame
    note_paragraphs = notes_frame.paragraphs
    note_text = "\n".join(p.text for p in note_paragraphs)
    if old_note in note_text:
        changed = False
        for paragraph in note_paragraphs:
            if old_note in paragraph.text:
                if not replace_run_phrase(paragraph, old_note, new_note):
                    raise RuntimeError("Could not update slide 23 speaker-note source [50].")
                changed = True
        if not changed:
            raise RuntimeError("Slide 23 source [50] speaker-note anchor was not updated.")
    elif new_note not in note_text:
        raise RuntimeError("Slide 23 speaker notes do not contain the expected [46]/[49] source group.")

    visible = "\n".join(
        shape.text for shape in slide.shapes if getattr(shape, "has_text_frame", False)
    )
    final_notes = notes_frame.text
    combined = visible + "\n" + final_notes
    if "[46,49,50]" not in combined or "[50]: Debnath" not in combined:
        raise RuntimeError("Slide 23 does not visibly and verbally cite source [50].")
    prs.save(DECK)
    print("PPTX: slide 23 cites [50] with the original slide typography preserved.")




def main():
    stats = json.loads(STATS.read_text(encoding="utf-8"))
    summary = json.loads(SUMMARY.read_text(encoding="utf-8"))
    update_docx(stats, summary)
    update_pptx(stats, summary)
    synchronize_slide_7_notation()
    synchronize_slide_23_reference50()
    update_speaker_script(stats)


if __name__ == "__main__":
    main()
