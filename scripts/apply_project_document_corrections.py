#!/usr/bin/env python3
"""Apply carefully scoped terminology and scope corrections to the report and slides.

Uses existing paragraph and shape formatting where possible; see the workflow render artifact for review. The workflow rebases its generated binary edits onto the latest main before pushing.
"""

from __future__ import annotations

import ast
import re
from pathlib import Path

from docx import Document
from docx.oxml import OxmlElement
from docx.text.paragraph import Paragraph
from pptx import Presentation
from pptx.dml.color import RGBColor
from pptx.enum.text import PP_ALIGN
from pptx.util import Pt

ROOT = Path(__file__).resolve().parents[1]

def count_unittest_methods() -> int:
    """Count unittest.TestCase methods from the current test source tree."""
    total = 0
    for path in sorted((ROOT / "Kod" / "tests").glob("test_*.py")):
        module = ast.parse(path.read_text(encoding="utf-8"))
        for node in ast.walk(module):
            if isinstance(node, ast.ClassDef) and any(
                (isinstance(base, ast.Attribute) and base.attr == "TestCase")
                or (isinstance(base, ast.Name) and base.id == "TestCase")
                for base in node.bases
            ):
                total += sum(
                    isinstance(member, (ast.FunctionDef, ast.AsyncFunctionDef))
                    and member.name.startswith("test_")
                    for member in node.body
                )
    return total

TITLE = (
    "İnsansız Hava Araçları için Meta-Sezgisel ve Gradyan Tabanlı "
    "Hibrit Optimizasyon ile 3 Boyutlu Rota Planlama"
)


def set_paragraph_text(paragraph, new_text: str) -> None:
    """Replace paragraph text, remove stale hyperlink nodes, and retain first-run styling."""
    # python-docx exposes hyperlink labels separately from normal runs. Remove those
    # XML children so a previous "Erişim Bağlantısı" label cannot survive replacement.
    for child in list(paragraph._p):
        if child.tag.endswith("}hyperlink"):
            paragraph._p.remove(child)
    if paragraph.runs:
        paragraph.runs[0].text = new_text
        for run in paragraph.runs[1:]:
            run.text = ""
    else:
        paragraph.add_run(new_text)


def iter_docx_paragraphs(document):
    for paragraph in document.paragraphs:
        yield paragraph
    for table in document.tables:
        for row in table.rows:
            for cell in row.cells:
                for paragraph in cell.paragraphs:
                    yield paragraph
                for nested in cell.tables:
                    for nested_row in nested.rows:
                        for nested_cell in nested_row.cells:
                            for paragraph in nested_cell.paragraphs:
                                yield paragraph
    for section in document.sections:
        for paragraph in section.header.paragraphs:
            yield paragraph
        for paragraph in section.footer.paragraphs:
            yield paragraph


def replace_docx_text(document, old: str, new: str, *, required: bool = True) -> int:
    count = 0
    for paragraph in iter_docx_paragraphs(document):
        text = paragraph.text
        if old in text:
            set_paragraph_text(paragraph, text.replace(old, new))
            count += 1
    if required and count == 0:
        already_applied = any(new in paragraph.text for paragraph in iter_docx_paragraphs(document))
        if not already_applied:
            raise RuntimeError(f"Required report text was not found: {old[:120]}")
    return count



ENERGY_SCOPE_NOTE = (
    "Önemli karşılaştırma notu: Önceki kayıtlı enerji deneyinde PSO araması 3,72 m, "
    "hibrit arama ise 3,0 m optimizasyon güvenlik hedefi kullanmıştır. Bu nedenle "
    "%23,5 enerji farkı ve %15,6–29,2 duyarlılık aralığı eşit koşullarda yapılmış "
    "adil bir yöntem karşılaştırması değildir. Güncel deney kodu her iki yöntemde de "
    "3,72 m hedef ve bağımsız 3,0 m son güvenlik kapısı kullanır; yeni deney "
    "yeniden üretilmeden eski yüzdeler yöntem üstünlüğü olarak sunulmamalıdır. "
    "Enerji değerleri gerçek uçuş ölçümü değil, basitleştirilmiş model tahminidir."
)


def ensure_docx_energy_scope_note(document) -> None:
    """Make the unequal-target caveat present even when legacy paragraph text varies."""
    if any(ENERGY_SCOPE_NOTE[:45] in paragraph.text for paragraph in iter_docx_paragraphs(document)):
        return
    replaced = False
    for paragraph in document.paragraphs:
        text = paragraph.text
        lowered = text.lower()
        if ("23,5" in text or "%23.5" in text) and "enerji" in lowered and "hibrit" in lowered:
            set_paragraph_text(paragraph, ENERGY_SCOPE_NOTE)
            replaced = True
        elif "%15,6" in text and "%29,2" in text:
            set_paragraph_text(paragraph,
                "Önceki koşunun %15,6–29,2 duyarlılık aralığı da aynı eşit-hedef sorunu nedeniyle "
                "geçerli bir yöntem üstünlüğü kanıtı değildir; düzeltilmiş deney yeniden üretilmelidir.")
    if replaced:
        return
    heading = next((
        paragraph for paragraph in iter_docx_paragraphs(document)
        if "Basitleştirilmiş Model ile Tahmini Enerji Tüketimi Karşılaştırması" in paragraph.text
    ), None)
    if heading is None:
        raise RuntimeError("Energy section heading was not found; cannot attach the comparison-scope note.")
    xml_paragraph = OxmlElement("w:p")
    heading._p.addnext(xml_paragraph)
    note_paragraph = Paragraph(xml_paragraph, heading._parent)
    note_paragraph.style = "Normal"
    note_paragraph.add_run(ENERGY_SCOPE_NOTE)


def ensure_pptx_energy_scope_note(presentation) -> None:
    """Add the comparison caveat to slide 22 notes even if old narration wording changed."""
    target = None
    for slide in presentation.slides:
        for shape in slide.shapes:
            if getattr(shape, "has_text_frame", False) and "Önceki Koşu: %23,5 (Eşit Hedef Değil)" in shape.text:
                target = slide
                break
        if target is not None:
            break
    if target is None:
        raise RuntimeError("Energy-comparison slide title was not found in the presentation.")
    notes = target.notes_slide.notes_text_frame
    if not any(ENERGY_SCOPE_NOTE[:45] in paragraph.text for paragraph in notes.paragraphs):
        notes.add_paragraph().text = ENERGY_SCOPE_NOTE

def replace_docx_paragraph(document, old: str, new: str) -> None:
    paragraphs = list(iter_docx_paragraphs(document))
    for paragraph in paragraphs:
        if paragraph.text.strip() == old:
            set_paragraph_text(paragraph, new)
            return
    # A second run is permitted when the replacement is already present.
    for paragraph in paragraphs:
        if paragraph.text.strip().startswith(new):
            if paragraph.text.strip() != new:
                set_paragraph_text(paragraph, new)
            return
    # Reports may contain a numerically refreshed or lightly reworded version of the
    # same long paragraph. Match a distinctive prefix rather than failing on harmless
    # punctuation or metric edits made by the report finalizer.
    old_prefix = old.strip()[:80]
    if len(old_prefix) >= 40:
        for paragraph in paragraphs:
            if old_prefix in paragraph.text.strip():
                set_paragraph_text(paragraph, new)
                return
    raise RuntimeError(f"Required report paragraph was not found: {old[:150]}")


def remove_docx_paragraphs_by_prefix(document, prefixes: tuple[str, ...]) -> int:
    removed = 0
    for paragraph in list(iter_docx_paragraphs(document)):
        if paragraph.text.strip().startswith(prefixes):
            paragraph._element.getparent().remove(paragraph._element)
            removed += 1
    return removed


def edit_report(path: Path) -> None:
    document = Document(path)
    old_title = (
        "İnsansız Hava Araçlarında (İHA) Yapay Zeka ve Gradyan Tabanlı "
        "Hibrit Optimizasyon Yöntemi ile 3 Boyutlu Rota Planlama"
    )
    replace_docx_paragraph(document, old_title, TITLE)
    replace_docx_text(document, "16 Aralık 2026", "17 Aralık 2026")

    replace_docx_paragraph(
        document,
        "Özet",
        "Özet",
    )

    old_summary = (
        "İnsansız Hava Araçlarının (İHA) engellerle dolu üç boyutlu (3B) ortamlarda güvenli "
        "uçabilmesi için hem çarpışmasız hem de uçuş dinamiğine uygun rotalar üretmek temel "
        "bir mühendislik problemidir. Geleneksel gradyan tabanlı optimizasyon yöntemleri "
        "(örneğin En Dik İniş, L-BFGS-B veya Sıralı Kuadratik Programlama) pürüzsüz ve hızlı "
        "yakınsayan çözümler sunmalarına karşın, konveks olmayan engel alanlarında yerel "
        "minimumlara takılma riski taşımaktadır. Buna karşılık, Parçacık Sürü Optimizasyonu "
        "(PSO) gibi yapay zeka tabanlı meta-sezgisel yaklaşımlar global arama uzayını "
        "başarıyla tarayarak engellerden kaçınan rotalar bulabilmekte; ancak ürettikleri "
        "parçalı doğrusal yollar yüksek eğrilik sıçramalarına, keskin köşelere ve uçuş "
        "dinamiğine uygun olmayan ani manevralara yol açmaktadır."
    )
    new_summary = (
        "İnsansız Hava Araçlarının (İHA) engellerle dolu üç boyutlu (3B) ortamlarda güvenli "
        "rotalar oluşturması, çarpışmadan kaçınma ve geometrik düzgünlüğün birlikte ele "
        "alınmasını gerektirir. Gradyan tabanlı yöntemler, başlangıç çözümüne bağlı olarak "
        "yerel minimumlarda kalabilir. Parçacık Sürü Optimizasyonu (PSO) gibi meta-sezgisel "
        "yöntemler türev kullanmadan aday rotalar arayabilir; ancak global optimum garantisi "
        "vermez ve üretilen kırıklı rotalar keskin dönüşler içerebilir. Bu çalışmada PSO ile "
        "engelleri dikkate alan bir taslak rota oluşturulmakta, rota kübik B-spline ile "
        "temsil edilmekte ve analitik gradyan kullanan SciPy L-BFGS-B çözücüsüyle yerel "
        "olarak iyileştirilmektedir. Genetik Algoritma (GA), alternatif bir meta-sezgisel "
        "yöntem olarak karşılaştırmalara dâhildir. PSO ve GA, makine öğrenmesiyle eğitilen "
        "modeller değil, meta-sezgisel optimizasyon yöntemleridir."
    )
    replace_docx_paragraph(document, old_summary, new_summary)

    # The numerical abstract is kept, with an explicit boundary around simulated evidence.
    for paragraph in iter_docx_paragraphs(document):
        if paragraph.text.startswith("100 m × 100 m × 50 m boyutlarındaki"):
            text = paragraph.text
            text = text.replace(
                "Not: Bu bulgular rüzgar, sensör gürültüsü veya fiziksel donanım içermeyen "
                "benzetim ortamına aittir; gerçek uçuş başarısı olarak yorumlanmamalıdır.",
                "Not: Bu bulgular idealize bilgisayar benzetimine aittir; gerçek uçuş başarısı "
                "olarak yorumlanmamalıdır. Enerji tüketimi ayrıca basitleştirilmiş bir modelle "
                "tahmin edilmiştir; enerji terimi ana optimizasyon amaç fonksiyonunda yer almaz "
                "ve model aerodinamik sürükleme, rüzgâr veya gerçek batarya davranışını içermez."
            )
            set_paragraph_text(paragraph, text)
            break
    else:
        raise RuntimeError("The report's numerical abstract paragraph was not found.")

    replace_docx_text(
        document,
        "Dinamik ve Aerodinamik Uygulanabilirlik:",
        "Geometrik ve Kinematik Uygulanabilirlik:",
    )
    replace_docx_paragraph(
        document,
        "Geometrik ve Kinematik Uygulanabilirlik: İHA'nın fiziksel hız, ivme, tırmanma açısı "
        "ve dönüş yarıçapı (eğrilik) sınırları aşılmamalıdır. Keskin köşeler veya süreksiz hız "
        "vektörleri, aracın durup yeniden yönlenmesini gerektirir; bu durum sabit kanatlı "
        "İHA'larda fiziksel olarak imkânsızdır, döner kanatlı (kuadrotor) İHA'larda ise aşırı "
        "enerji kaybına ve kontrol kararsızlığına yol açar [22].",
        "Geometrik ve Kinematik Uygulanabilirlik: Rota boyunca irtifa, dönüş ve eğrilik gibi "
        "geometrik ölçütlerin tanımlanan sınırlar içinde kalması hedeflenir. Bu çalışmadaki "
        "ivme ve jerk terimleri eğri parametresine bağlı düzgünlük göstergeleridir; fiziksel "
        "zamanla parametrelenmiş uçuş dinamiği, aerodinamik performans ve otopilot izlenebilirliği "
        "bu benzetimde doğrulanmamıştır. Keskin köşeler gerçek araçta ayrıca zaman-parametreli "
        "dinamik kısıtlarla ele alınmalıdır [22]."
    )
    replace_docx_paragraph(
        document,
        "Enerji ve Zaman Verimliliği: Rota uzunluğu ile birlikte kontrol eforunun (ivme ve "
        "sarsıntı/jerk integrali) minimize edilmesi, enerji verimliliğini destekler; ancak gerçek "
        "batarya tüketimi donanım ve uçuş testleriyle doğrulanmalıdır [29].",
        "Enerji ve Zaman Verimliliği: Ana amaç fonksiyonunda rota uzunluğu, geometrik "
        "pürüzsüzlük, engel cezası ve eğrilik değerlendirilir; doğrudan enerji minimizasyonu "
        "yapılmaz. Enerji sonuçları ayrı ve basitleştirilmiş bir modelin tahminidir. Gerçek "
        "batarya tüketimi donanım ve uçuş testleriyle doğrulanmalıdır."
    )

    replace_docx_text(document, "yapay zeka / meta-sezgisel arama yöntemleri", "meta-sezgisel arama yöntemleri")
    replace_docx_text(document, "yapay zeka tabanlı meta-sezgisel", "meta-sezgisel", required=False)
    replace_docx_text(document, "Sadece Yapay Zeka (PSO)", "Sadece Meta-Sezgisel (PSO)")
    replace_docx_text(document, "Sadece Yapay Zeka", "Sadece Meta-Sezgisel", required=False)

    # Remove the duplicated LaValle citation [30] from the introductory citation pair.
    replace_docx_text(document, "[4, 30]", "[4]", required=False)
    replace_docx_text(document, "[3, 11, 26, 27]", "[3, 11, 26]", required=False)

    replace_docx_text(
        document,
        "Pürüzsüzlük ve Enerji Maliyeti (Jpürüzsüzlük)",
        "Geometrik Pürüzsüzlük Maliyeti (Jpürüzsüzlük)",
        required=False,
    )
    replace_docx_text(
        document,
        "Sadece Yapay Zeka (PSO):",
        "Sadece Meta-Sezgisel (PSO):",
        required=False,
    )
    replace_docx_text(
        document,
        "global bir taslak rota oluşturulması",
        "engelleri dikkate alan bir taslak rota oluşturulması",
        required=False,
    )

    replace_docx_paragraph(
        document,
        "Enerji Tüketimi Karşılaştırması",
        "Basitleştirilmiş Model ile Tahmini Enerji Tüketimi Karşılaştırması",
    )
    replace_docx_paragraph(
        document,
        "Düzgün rotanın enerji verimliliğine etkisini sayısal olarak görmek için, üretilen "
        "rotalar 1,5 kg’lık çok rotorlu bir İHA için basit bir enerji modeliyle "
        "değerlendirilmiştir (Kod/enerji_modeli.py). Toplam enerji üç terimden oluşur:",
        "Rotaların enerji açısından nasıl farklılaşabileceğini karşılaştırmak için, üretilen "
        "rotalar 1,5 kg’lık çok rotorlu bir İHA varsayımı altında basitleştirilmiş bir modelle "
        "değerlendirilmiştir (Kod/enerji_modeli.py). Bu model ana rota optimizasyon "
        "amaç fonksiyonundan ayrıdır; enerji doğrudan optimize edilmez. Hesaplanan değerler "
        "ölçülmüş uçuş tüketimi değil, model tahminidir. Toplam tahmin üç terimden oluşur:"
    )
    replace_docx_text(
        document,
        "Hibrit rota, 30 tohumun 30’unda PSO rotasından daha az enerji harcamış ve ortalama "
        "tüketim %23,5 azalmıştır.",
        ENERGY_SCOPE_NOTE,
        required=False,
    )
    replace_docx_text(
        document,
        "Tasarruf %15,6 ile %29,2 arasında kalmış ve denenen tüm ayarlarda hibrit rota "
        "30/30 tohumda daha az enerji harcamıştır.",
        "Önceki koşunun duyarlılık aralığı %15,6–29,2 olarak kaydedilmiştir; aynı eşit-hedef sorunu "
        "bu deneyi de etkilediğinden aralık geçerli bir yöntem üstünlüğü kanıtı değildir. Düzeltilmiş "
        "deneyin yeniden üretilmesi gerekir.",
        required=False,
    )

    ensure_docx_energy_scope_note(document)

    replace_docx_paragraph(
        document,
        "Bu raporda incelenen PSO + L-BFGS-B hibrit rota planlama yaklaşımı, sadece gradyan "
        "yöntemlerinin yerel minimuma takılma sorununu ortadan kaldırırken, sadece yapay zeka "
        "yöntemlerinin ürettiği 41,25°'ye varan keskin yön değişimlerini ve uzun rota "
        "sapmalarını gidermektedir. Eşit 3,72 m optimizasyon güvenlik payı ile yürütülen 30 "
        "tohumlu deneylerde her iki yöntem de dört denemelik kurtarma ile %100,00 (30/30) "
        "güvenlik başarısına ulaşırken, hibrit yaklaşım ortalama 21,06 m (~%12,1) daha kısa, "
        "5,6 kat daha tutarlı ve C² sürekli (maks. eğrilik 0,0209 m⁻¹, R_min ≈ 47,8 m) "
        "uçulabilir yörüngeler sunmaktadır.",
        "Bu raporda incelenen PSO + L-BFGS-B hibrit rota planlama yaklaşımı, incelenen "
        "başlangıç-hedef ve engel düzeninde PSO ile bir aday koridor oluşturup bu rotayı "
        "gradyan tabanlı yerel iyileştirmeye aktarmıştır. Eşit 3,72 m optimizasyon güvenlik "
        "payı ile yürütülen 30 tohumlu benzetimlerde her iki yöntem de dört denemelik kurtarma "
        "ile %100,00 (30/30) güvenlik başarısına ulaşmıştır. Bu örneklemde hibrit yaklaşım "
        "ortalama 21,06 m (~%12,1) daha kısa, 5,6 kat daha tutarlı ve C² sürekli geometrik "
        "yörüngeler üretmiştir (maks. eğrilik 0,0209 m⁻¹, R_min ≈ 47,8 m). Bu sonuçlar "
        "idealize edilmiş simülasyon kapsamındadır; genel global optimum, gerçek uçuş veya "
        "aerodinamik uygulanabilirlik garantisi değildir."
    )
    replace_docx_paragraph(
        document,
        "Sonuç olarak, yapay zekanın küresel keşif gücü ile gradyan tabanlı optimizasyonun "
        "yerel matematiksel kesinliğini birleştiren hibrit mimari, otonom İHA'ların güvenli ve "
        "geometrik açıdan düzgün 3B rotalar üretmesi için en etkili mühendislik çözümlerinden "
        "birini sunmaktadır.",
        "Sonuç olarak, meta-sezgisel arama ile gradyan tabanlı yerel iyileştirmeyi birleştiren "
        "hibrit mimari, bu çalışmada incelenen 3B engel benzetiminde güvenli ve geometrik "
        "açıdan düzgün aday rotalar üretmek için uygulanabilir bir yaklaşım sunmuştur. "
        "Yöntemin gerçek uçuşta kullanılabilirliği; zaman-parametreli dinamik kısıtlar, "
        "aerodinamik modelleme, rüzgâr ve donanım testleriyle ayrıca değerlendirilmelidir."
    )

    # Correct the explanation attached to the smoothness objective.
    replace_docx_text(
        document,
        "İvme ve sarsıntı (jerk) karelerinin ortalamasını cezalandırır ve ani ivmelenmeler "
        "ile keskin yön değişimlerini azaltarak uçuş dinamiğine uygunluğu destekler",
        "Eğri parametresine göre hesaplanan ivme ve jerk göstergelerini cezalandırarak "
        "geometrik düzgünlüğü destekler; bu terimler fiziksel zaman-parametreli uçuş dinamiği "
        "veya batarya enerjisi modeli değildir"
    )

    # Align in-text citations with the corrected bibliography inventory.
    replace_docx_text(
        document,
        "otonom uçuşun en temel adımlarından biridir [4].",
        "otonom uçuşun en temel adımlarından biridir [4, 27].",
        required=False,
    )
    replace_docx_text(
        document,
        "meta-sezgisel arama yöntemleri [12, 13, 14, 15, 16]",
        "meta-sezgisel arama yöntemleri [12, 13, 14, 15, 16, 29]",
        required=False,
    )
    replace_docx_text(
        document,
        "Gerçek batarya tüketimi donanım ve uçuş testleriyle doğrulanmalıdır [29].",
        "Gerçek batarya tüketimi donanım ve uçuş testleriyle doğrulanmalıdır.",
        required=False,
    )

    old_future = (
        "Dinamik Engeller ve Rüzgar Bozuntuları: Mevcut benzetimde engeller statik kabul edilmiştir. "
        "Hareketli engellerin (diğer İHA'lar, kuşlar) bulunduğu ortamlarda zaman-bağımlı "
        "(4B uzay-zaman) B-spline kısıtları ve rüzgar kestirimi tabanlı gürbüz (robust) kontrol "
        "katmanları eklenmelidir [28]. Ayrıca mevcut formülasyonda maksimum hız, ivme, jerk veya "
        "rotor itkisi için sert dinamik kısıtlar, zaman parametrizasyonu (hız profili s(t)) ve "
        "fiziksel batarya/enerji tüketim modeli bulunmamaktadır; dolayısıyla sonuçlar doğrudan "
        "aerodinamik veya enerji optimumu olarak değil, geometrik düzgünlük, eğrilik ve parametrik "
        "jerk göstergesi açısından iyileştirilmiş yörünge olarak değerlendirilmelidir."
    )
    new_future = (
        "Dinamik Engeller ve Rüzgar Bozuntuları: Mevcut benzetimde engeller statik kabul edilmiştir. "
        "Hareketli engellerin (diğer İHA'lar, kuşlar) bulunduğu ortamlarda zaman-bağımlı "
        "(4B uzay-zaman) B-spline kısıtları ve rüzgar kestirimi tabanlı gürbüz (robust) kontrol "
        "katmanları eklenmelidir. İletişim destekli İHA görevlerinde yörünge planlaması ile "
        "kaynak/zaman çizelgelemesinin birlikte ele alınması da ayrı bir genişletme alanıdır [28]. "
        "Mevcut formülasyonda maksimum hız, ivme, jerk veya rotor itkisi için sert dinamik "
        "kısıtlar, zaman parametrizasyonu (hız profili s(t)) ve fiziksel batarya/enerji tüketim "
        "modeli bulunmamaktadır; dolayısıyla sonuçlar doğrudan aerodinamik veya enerji optimumu "
        "olarak değil, geometrik düzgünlük, eğrilik ve parametrik jerk göstergesi açısından "
        "iyileştirilmiş yörünge olarak değerlendirilmelidir."
    )
    replace_docx_paragraph(document, old_future, new_future)

    old_pullu = (
        "[27] Pullu, M. (2023). İnsansız Hava Aracı Rotalama Problemleri İçin Matematiksel Model "
        "Önerileri ve Marmara Bölgesinde Bir Uygulama. Yüksek Lisans Tezi, Balıkesir Üniversitesi "
        "Fen Bilimleri Enstitüsü, Balıkesir. Erişim Bağlantısı"
    )
    new_pullu = (
        "[27] Pullu, M. (2023). İnsansız Hava Aracı Rotalama Problemleri İçin Matematiksel Model "
        "Önerileri ve Marmara Bölgesinde Bir Uygulama. Yüksek Lisans Tezi, Balıkesir Üniversitesi "
        "Fen Bilimleri Enstitüsü, Balıkesir. Danışman akademik profilinde 2023 yılında tamamlanmış "
        "yüksek lisans tezi olarak listelenmiştir: https://akbis.balikesir.edu.tr/profil.php?id=kucukkoc-ibrahim"
    )
    replace_docx_paragraph(document, old_pullu, new_pullu)

    old_hohmann = (
        "[29] Honda Research Institute Europe (HRI-EU). Multi-objective 3D Path Planning for UAVs "
        "in Large-Scale Urban Scenarios (Doğrudan Teknik Doküman PDF). Erişim Bağlantısı"
    )
    new_hohmann = (
        "[29] Hohmann, N., Bujny, M., Adamy, J., & Olhofer, M. (2022). Multi-objective 3D Path "
        "Planning for UAVs in Large-Scale Urban Scenarios. In 2022 IEEE Congress on Evolutionary "
        "Computation (CEC) (pp. 1–8). IEEE. https://doi.org/10.1109/CEC55065.2022.9870265 "
        "(Depodaki HRI-EU PDF'si, kabul edilmiş bildirinin 2022 tarihli ön baskısıdır.)"
    )
    replace_docx_paragraph(document, old_hohmann, new_hohmann)

    replace_docx_text(
        document,
        "https://akbis.balikesir.edu.tr/profil.php?id=kucukkoc-ibrahimErişim Bağlantısı",
        "https://akbis.balikesir.edu.tr/profil.php?id=kucukkoc-ibrahim",
        required=False,
    )
    replace_docx_text(
        document,
        "https://doi.org/10.1109/CEC55065.2022.9870265 (Depodaki HRI-EU PDF'si, kabul edilmiş bildirinin 2022 tarihli ön baskısıdır.)Erişim Bağlantısı",
        "https://doi.org/10.1109/CEC55065.2022.9870265 (Depodaki HRI-EU PDF'si, kabul edilmiş bildirinin 2022 tarihli ön baskısıdır.)",
        required=False,
    )

    # [30] duplicated the canonical [4] LaValle book; [31] Fast-Planner was
    # not cited in the report body, so neither belongs in this report's bibliography.
    remove_docx_paragraphs_by_prefix(document, ("[30] LaValle,", "[31] HKUST Aerial Robotics Group."))

    document.core_properties.title = TITLE
    document.core_properties.subject = (
        "PSO/GA meta-sezgisel araması ve analitik gradyan tabanlı B-spline yerel iyileştirmesi"
    )
    document.core_properties.keywords = (
        "İHA, 3B rota planlama, PSO, GA, B-spline, L-BFGS-B, meta-sezgisel optimizasyon"
    )
    document.save(path)


def set_pptx_paragraph(paragraph, new_text: str, *, font_size_pt: float | None = None) -> None:
    if paragraph.runs:
        first = paragraph.runs[0]
        first.text = new_text
        for run in paragraph.runs[1:]:
            run.text = ""
        if font_size_pt:
            first.font.size = Pt(font_size_pt)
    else:
        run = paragraph.add_run()
        run.text = new_text
        if font_size_pt:
            run.font.size = Pt(font_size_pt)


def replace_pptx_text(presentation, old: str, new: str, *, required: bool = True,
                      font_size_pt: float | None = None) -> int:
    count = 0
    for slide in presentation.slides:
        for shape in slide.shapes:
            if getattr(shape, "has_text_frame", False):
                for paragraph in shape.text_frame.paragraphs:
                    if old in paragraph.text:
                        set_pptx_paragraph(
                            paragraph, paragraph.text.replace(old, new),
                            font_size_pt=font_size_pt
                        )
                        count += 1
        if slide.has_notes_slide:
            notes = slide.notes_slide.notes_text_frame
            for paragraph in notes.paragraphs:
                if old in paragraph.text:
                    set_pptx_paragraph(paragraph, paragraph.text.replace(old, new))
                    count += 1
    if required and count == 0:
        already_applied = False
        for slide in presentation.slides:
            for shape in slide.shapes:
                if getattr(shape, "has_text_frame", False):
                    already_applied = already_applied or any(
                        new in paragraph.text for paragraph in shape.text_frame.paragraphs
                    )
            if slide.has_notes_slide:
                already_applied = already_applied or any(
                    new in paragraph.text for paragraph in slide.notes_slide.notes_text_frame.paragraphs
                )
        if not already_applied:
            raise RuntimeError(f"Required presentation text was not found: {old[:120]}")
    return count


def replace_pptx_exact(presentation, old: str, new: str, *, font_size_pt=None) -> None:
    replace_pptx_text(presentation, old, new, required=True, font_size_pt=font_size_pt)


def edit_presentation(path: Path) -> None:
    test_ratio = f"{count_unittest_methods()}/{count_unittest_methods()}"
    presentation = Presentation(path)
    replace_pptx_text(
        presentation,
        "16 Aralık 2026",
        "17 Aralık 2026",
        required=False,
    )
    replace_pptx_exact(
        presentation,
        "İHA İçin Hibrit 3B Rota Planlama",
        "İnsansız Hava Araçları için Meta-Sezgisel ve Gradyan Tabanlı\nHibrit Optimizasyon ile 3 Boyutlu Rota Planlama",
        font_size_pt=24,
    )
    replace_pptx_text(
        presentation,
        "Parçacık Sürü Optimizasyonu (PSO) ve Analitik Gradyan Tabanlı Yaklaşım",
        "PSO/GA meta-sezgisel araması ve analitik gradyan tabanlı B-spline iyileştirmesi",
        required=False,
        font_size_pt=17,
    )
    replace_pptx_text(
        presentation,
        "İHA İçin Hibrit 3 Boyutlu Rota Planlama: Parçacık Sürü Optimizasyonu ve Analitik Gradyan Tabanlı Yaklaşım",
        f"{TITLE}: PSO ve analitik gradyan tabanlı hibrit rota planlama",
        required=False,
    )

    replace_pptx_text(presentation, "Küresel Arama (PSO)", "Meta-Sezgisel Arama (PSO)", required=False)
    replace_pptx_text(
        presentation,
        "1. Optimizasyon: PSO (Küresel)",
        "1. Optimizasyon: PSO (Meta-Sezgisel Arama)",
        required=False,
    )
    replace_pptx_text(
        presentation,
        "PSO (Küresel)",
        "PSO (meta-sezgisel arama; global optimum garantisi yok)",
        required=False,
    )
    replace_pptx_text(
        presentation,
        "60 parçacık (60 aday rota) ve 120 adımda (7.200 değerlendirme) taslak koridor 2,513 s'de bulunur.",
        "PSO, 60 aday rota ve 120 adım ile bu senaryoda bir taslak koridor üretir (7.200 değerlendirme; global optimum garantisi yok).",
        required=False,
    )

    replace_pptx_exact(
        presentation,
        "Hibrit Rota %23,5 Daha Az Enerji Harcıyor",
        "Önceki Koşu: %23,5 (Eşit Hedef Değil)",
        font_size_pt=25,
    )
    replace_pptx_text(
        presentation,
        "30 tohum ortalaması · 1,5 kg çok rotorlu İHA · 10 m/s seyir hızı",
        "30 tohum ortalaması · 1,5 kg varsayımı · basitleştirilmiş model tahmini",
        required=False,
    )
    replace_pptx_text(
        presentation,
        "Hız, ivme ve köşe varsayımları değişse de tasarruf %15,6–29,2; hibrit her ayarda 30/30 tohumda daha az harcıyor.",
        "Önceki koşunun %15,6–29,2 duyarlılık aralığı eşit optimizasyon hedefi kullanılmadığı için geçerli yöntem üstünlüğü kanıtı değildir; gerçek uçuş tasarrufu olarak da yorumlanamaz.",
        required=False,
    )
    replace_pptx_text(
        presentation,
        "Basitleştirilmiş model: sürükleme, rüzgar ve batarya yok. Aynı taslakta (seed 42) fark yalnızca %2,3.",
        "Basitleştirilmiş model: aerodinamik sürükleme, rüzgâr ve batarya davranışı yoktur. Aynı taslakta (seed 42) tahmini fark %2,3'tür; enerji ana amaç fonksiyonunda yer almaz.",
        required=False,
    )
    replace_pptx_text(
        presentation,
        "Bu parçacık",
        "Bu parçacık",
        required=False,
    )

    replace_pptx_text(
        presentation,
        "PSO + L-BFGS-B birleşimi 3,3276 m açıklıkla yerel minimum sorununu aşmıştır.",
        "Bu senaryoda PSO taslağının L-BFGS-B ile iyileştirilmesi 3,3276 m minimum açıklık sağlamıştır.",
        required=False,
    )
    replace_pptx_text(
        presentation,
        "Sonuç olarak; önerilen PSO + L-BFGS-B hibrit yaklaşımı yerel minimum sorununu 3,3276 m güvenlik açıklığıyla aşmış, PSO rotalarındaki 41,25° kırıklar yerine 0,0209 m⁻¹ maksimum eğrilikli (R ≈ 47,8 m) C² sürekli yörünge üretmiştir. Eşit 3,72 m payla 30 tohumda her iki yöntem de %100 başarıya ulaşırken, hibrit rota ortalama 21,1 m (%12,1) daha kısa ve 5,6 kat daha tutarlıdır. Yöntem ayrıca beş Türkiye koridorunda doğrulanmış ve 23/23 birim testiyle güvence altına alınmıştır.",
        f"Sonuç olarak, bu çalışmada PSO ile oluşturulan taslak rota L-BFGS-B ile iyileştirilmiş ve incelenen simülasyon senaryosunda 3,3276 m minimum açıklık ile C² sürekli geometrik yörünge elde edilmiştir. Eşit 3,72 m payla 30 tohumda her iki yaklaşım da dört denemelik kurtarma ile %100 simülasyon başarısına ulaşırken hibrit rotalar ortalama 21,06 m (%12,1) daha kısa ve 5,6 kat daha tutarlıdır. Bu bulgular gerçek uçuş veya global optimum garantisi değildir; {test_ratio} birim testi yazılım doğrulamasını, fiziksel uçuş doğrulamasını değil, ifade eder.",
    )

    replace_pptx_text(
        presentation,
        "Hibrit rota daha kısa, daha az tırmanıyor ve keskin köşesi yok; bu yüzden ortalama yüzde 23,5 daha az harcıyor.",
        ENERGY_SCOPE_NOTE,
        required=False,
    )
    ensure_pptx_energy_scope_note(presentation)
    replace_pptx_text(
        presentation,
        "Sonuç olarak; önerilen PSO + L-BFGS-B hibrit yaklaşımı",
        "Sonuç olarak; incelenen senaryoda PSO + L-BFGS-B hibrit yaklaşımı",
        required=False,
    )
    replace_pptx_text(
        presentation,
        "yapay zekanın küresel keşif gücü",
        "meta-sezgisel aramanın keşif kapasitesi",
        required=False,
    )

    presentation.core_properties.title = TITLE
    presentation.core_properties.subject = (
        "PSO/GA meta-sezgisel araması ve analitik gradyan tabanlı B-spline iyileştirmesi"
    )
    presentation.core_properties.keywords = (
        "İHA, 3B rota planlama, PSO, GA, B-spline, L-BFGS-B, meta-sezgisel"
    )
    presentation.save(path)


def main() -> None:
    report = ROOT / "Rapor/IHA_Hibrit_Rota_Planlama_Raporu.docx"
    slides = ROOT / "Sunum/Sunum_Haluk_Can_Sarioz.pptx"
    edit_report(report)
    edit_presentation(slides)
    print(f"UPDATED_DOCX={report.relative_to(ROOT)}")
    print(f"UPDATED_PPTX={slides.relative_to(ROOT)}")
    print(f"APPROVED_TITLE={TITLE}")


if __name__ == "__main__":
    main()
