# Rapor ve Sunum için Kaynak Kullanım Rehberi

**Sürüm:** 20 Aralık 2026  
**Kanonik liste:** 00_KAYNAK_DIZINI.txt  
**BibTeX:** references.bib  
**Denetim:** 01_KAYNAK_DOGRULAMA_RAPORU.md

## Bölümlere göre kaynak eşleştirmesi

| Rapor konusu | Kaynak numaraları | Kullanım |
|---|---|---|
| İHA sistemlerinin temelleri | [1], [2], [4] | Sistem mimarisi, otonomi, tasarım ve uygulamalar |
| Robotik, kinematik ve hareket planlama altyapısı | [3], [5] | Robotik ve hareket planlamanın kuramsal temeli |
| İHA rota planlama literatürünün genel görünümü | [11], [12], [13], [14] | Sistematik derleme ve yöntem sınıflandırması |
| PSO ve meta-sezgisel arama | [7], [9], [10], [14], [15], [16], [17], [19], [28] | PSO ve alternatif arama stratejileri |
| Gradyan tabanlı yörünge planlama | [6], [8], [18], [20], [25] | Gradyanla yerel iyileştirme ve B-spline yörüngeler |
| 3B ve çoklu İHA planlama | [8], [15], [16], [21], [24] | Çoklu araç ve kentsel 3B optimizasyon |
| Dinamik engel algılama ve kaçınma | [20], [22], [25], [26], [29], [30] | Hareketli engeller, haritalama ve yeniden planlama |
| Sabit kanatlı araç ve kinematik planlama | [4], [23] | Sabit kanatlı İHA'nın kinematik ihtiyaçları |
| Güvenlik odaklı planlama | [7], [9], [18], [20], [22], [27] | Engel cezası, güvenli rota ve belirsizlik |
| Lisansüstü araştırma örnekleri | [27]–[32] | Tez düzeyindeki yakın dönem çalışmalar |

## Kaynak numarası – BibTeX anahtarı

| No | Anahtar |
|---:|---|
| [1] | koubaa2021unmannedaerial |
| [2] | koubaa2021deeplearning |
| [3] | jazar2022appliedrobotics |
| [4] | fahlstrom2022uavsystems |
| [5] | martinezgarcia2022motionplanning |
| [6] | zhou2021egoplanner |
| [7] | phung2021spsouav |
| [8] | xia2021multiuavgradient |
| [9] | chu2022chaospso |
| [10] | ma2022adaptiveuav |
| [11] | yahia2023metaheuristicreview |
| [12] | jones2023pathplanningsurvey |
| [13] | husnain2023autonomousslr |
| [14] | poudel2023bioinspiredsurvey |
| [15] | aslan2023gdrrt |
| [16] | tan2023multiuavpso |
| [17] | sonny2023modifiedpsouav |
| [18] | sun2024gradientbspline |
| [19] | debnath2024geneticalgorithm |
| [20] | fu2024gradientreplanning |
| [21] | zhou2021egoswarm |
| [22] | xu2022dpmpc |
| [23] | zhang2022fixedwingvfh |
| [24] | hohmann2022multiobjective |
| [25] | xu2023visionbspline |
| [26] | xu2023dynamicmapping |
| [27] | chen2021fuzzyrrt |
| [28] | say2021psothesis |
| [29] | cortez2022dynamicresources |
| [30] | liu2023visibilityuncertainty |
| [31] | uzun2023pathplanning |
| [32] | drago2023trajectoryml |

## Bilimsel ifade ve kaynak kullanım ilkeleri

1. “En iyi”, “en hızlı” veya “en güvenli” gibi evrensel ifadelerden kaçınılmalı; karşılaştırmaların ilgili makalenin deney koşullarıyla sınırlı olduğu belirtilmelidir.
2. Simülasyon sonuçları gerçek uçuş testi olarak sunulmamalıdır.
3. PSO ve GA, projede meta-sezgisel optimizasyon yöntemleridir; eğitilmiş makine öğrenmesi modeli olarak tanımlanmamalıdır.
4. B-spline ve gradyan tabanlı optimizasyon kaynakları geometrik düzgünlük ve yerel yörünge iyileştirmesini destekler; tek başına zaman-parametreli uçuş dinamiği doğrulamasını kanıtlamaz.
5. Enerji ile ilgili yayınlar, projenin basitleştirilmiş enerji tahminini gerçek batarya ölçümüyle eşdeğer kılmaz.

## ZIP kaynak paketi

Kaynak paketini oluşturmak için make_sources_zip.py kullanılır. Betik, beş açık erişimli PDF'yi indirmeyi dener; herhangi bir bağlantı başarısız olsa bile bibliyografya, BibTeX, manifest ve durum raporlarını içeren ZIP dosyasını üretir. Colab üzerinden indirme için Kaynaklari_Indir.ipynb defteri kullanılabilir.
