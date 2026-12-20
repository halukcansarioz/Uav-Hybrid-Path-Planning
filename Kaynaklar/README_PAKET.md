# İHA Hibrit Rota Planlama — Kaynak Paketi

Bu klasör, 2021–2024 döneminde yayımlanmış 32 akademik kaynağın bibliyografik kayıtlarını ve açık erişim koşulları uygun olan beş makalenin yayıncı PDF bağlantılarını içerir.

## Paket içeriği

- `00_KAYNAK_DIZINI.txt`: 32 eserin numaralandırılmış kaynakçası
- `references.bib`: BibTeX kayıtları
- `01_KAYNAK_DOGRULAMA_RAPORU.md`: yıl, tür ve erişim oranı denetimi
- `02_RAPOR_VE_SUNUM_KAYNAK_KULLANIM_REHBERI.md`: rapor ve sunum atıf eşleştirmesi
- `source_download_manifest.csv`: indirilecek beş PDF'nin yayıncı bağlantıları ve dosya adları
- `make_sources_zip.py`: PDF'leri indiren, PDF imzasını doğrulayan ve ZIP oluşturan betik
- `Kaynaklari_Indir.ipynb`: Google Colab üzerinden tek hücreyle indirme seçeneği
- İndirme tamamlandığında `PDF_Acik_Erisim/`: yalnızca manifestteki beş PDF
- İndirme tamamlandığında `Paketler/IHA_Proje_Kaynaklari_Acik_Erisim.zip`: PDF'ler ve bibliyografik belgeler

## Bilgisayardan indirme

Depoyu bilgisayarına klonladıktan sonra proje ana klasöründe şu komutu çalıştır:

```bash
python Kaynaklar/make_sources_zip.py
```

Betik Python standart kütüphanesini kullanır; ek paket kurulumu gerektirmez. Beş PDF'nin her birinin gerçek PDF dosyası olduğu kontrol edilir. Bir indirme başarısız olursa eksik paket oluşturulmaz; ayrıntı `INDIRME_DURUMU.txt` içine yazılır.

## GitHub Actions üzerinden indirme

1. Değişiklikler ana dala alındıktan sonra GitHub deposunda **Actions** sekmesini aç.
2. **Download Open-Access Reference PDFs** iş akışını seç.
3. **Run workflow** düğmesine bas ve çalıştırılacak dalı seç.
4. PDF ve ZIP dosyalarının seçili dala commit edilmesini istiyorsan `save_to_repository` seçeneğini açık bırak.
5. İşlem bitince çalışma kaydındaki **Artifacts** bölümünden ZIP paketini de indirebilirsin.

İş akışı sadece seçilen dala yazar; sabit olarak `main` dalına push yapmaz.

## Erişim ve telif notu

32 kaydın tamamı için tam metin PDF bulunduğu iddia edilmemektedir. Doğrudan PDF adresi yalnızca yayıncı tarafından açık erişimli sunulan beş makale için tanımlıdır. Diğer kitap, konferans bildirisi ve tezler DOI, yayınevi veya üniversite katalog sayfalarına yönlendirilir. Tam metni ücretli ya da erişim lisansı belirsiz olan eserler bu PDF paketine eklenmez.

İndirilen PDF'lerdeki yazar, yayıncı, telif ve lisans bildirimleri korunmalıdır. Akademik kullanımda her eser kendi DOI/kaynakça kaydıyla gösterilmelidir.
