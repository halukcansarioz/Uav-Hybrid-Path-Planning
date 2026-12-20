# Kaynak Paketi Durumu

- Kaynakça: **32 akademik eser**.
- Yayın yılı: **2021–2024**.
- Dağılım: 5 kitap, 15 dergi makalesi, 6 konferans bildirisi, 6 tez.
- Doğrudan PDF bağlantısı: **5/32 (%15,6)**.
- Kaynakların geri kalanı DOI, yayınevi veya üniversite tez kataloğu sayfalarıyla gösterilir.
- 2020 veya daha eski yayınlar yeni kaynakça ve ZIP paketine dahil edilmez.

## ZIP nasıl oluşturulur?

Kaynak paketi scripti Kaynaklar/make_sources_zip.py:

1. Kaynakça, BibTeX, doğrulama raporu ve manifest dosyalarını ZIP'e ekler.
2. Açık erişim listesinde yer alan beş PDF bağlantısını sırayla dener.
3. İndirilen her dosyanın PDF başlığını doğrular.
4. Bir indirme başarısız olsa bile diğer indirmelere ve ZIP oluşturmaya devam eder.
5. Başarılı ve başarısız indirmeleri INDIRME_DURUMU.txt dosyasına yazar.
6. ZIP'i dist/IHA_Hibrit_Rota_Planlama_Kaynaklari.zip yoluna kaydeder.

Ayrıca GitHub Actions workflow'u aynı ZIP'i indirilebilir build artifact olarak üretir. Ağ erişimi olmayan bir ortamda bile yalnızca PDF indirme adımı başarısız olabilir; temel kaynak dosyalarını içeren ZIP yine oluşturulur.
