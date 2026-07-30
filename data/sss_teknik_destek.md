# Sık Sorulan Sorular — Teknik Destek

## Kurulum

**S: `pip install foundry-local-sdk` çalıştı ama `import` hata veriyor.**
Sanal ortamın etkin olduğundan emin olun. Windows'ta `.venv\Scripts\activate`,
macOS'ta `source .venv/bin/activate`. Terminal yeniden açıldığında sanal ortam
otomatik etkinleşmez.

**S: Windows'ta hem `foundry-local-sdk` hem `foundry-local-sdk-winml` kurdum.**
Bu desteklenmeyen bir durumdur. İkisini de kaldırın
(`pip uninstall foundry-local-sdk foundry-local-sdk-winml`), ardından yalnızca
birini kurun. Donanım hızlandırma isteniyorsa winml varyantı seçilmelidir.

**S: Model indirmesi %0'da takılı kalıyor.**
Kurumsal ağlarda proxy sorunu olabilir. Mobil hotspot ile deneyin. İndirme
tamamlandıktan sonra internet gerekmez.

## Çalışma zamanı hataları

**S: "Operation was cancelled" hatası alıyorum.**
Yerel çalışma zamanının bellek baskısı altında verdiği geçici bir hatadır.
Proje bu çağrıyı otomatik olarak yeniden dener. Sürekli tekrarlıyorsa
`MAX_ANSWER_TOKENS` değerini düşürün veya diğer uygulamaları kapatın.

**S: `RuntimeError: Veritabani bos` hatası.**
Henüz belge indekslenmemiş. Önce `python data_ingestion.py` çalıştırın.

**S: `ValueError: all the input array dimensions must match` hatası.**
Veritabanında farklı boyutlarda embedding var; muhtemelen embedding modeli
değiştirilip yeniden ingest yapılmamış. `python data_ingestion.py --reset`
ile tabloyu sıfırdan doldurun.

**S: `AttributeError: 'ChatClient' object has no attribute 'completions'`.**
`chat.completions.create()` kullanılmış. Yerel istemcide doğru çağrı
`complete_chat()`'tir.

## Kalite sorunları

**S: Sistem her soruya "Bu bilgi elimdeki belgelerde yok" diyor.**
`MIN_SCORE` çok yüksek olabilir. `/v` komutuyla skorları görün; en yüksek skor
sürekli eşiğin hemen altındaysa eşiği 0.30'a düşürüp yeniden ölçün.

**S: Sistem alakasız sorulara bile cevap uyduruyor.**
Tersi durum: `MIN_SCORE` çok düşük. 0.40 - 0.45 aralığını deneyin ve reddetme
oranındaki değişimi raporlayın.

**S: Cevaplar Türkçe soruda İngilizce geliyor.**
`phi-3.5-mini` çok dilli değildir ve Türkçede zayıftır. Sistem prompt'una
cevap dili talimatı eklenebilir, ancak kalıcı çözüm daha büyük veya çok dilli
bir modeldir. Bu sınır raporda belirtilmelidir.

**S: Cevaplar atıf bloğu içermiyor.**
Küçük modeller biçim talimatlarını her zaman uygulamaz. Atıf uyum oranı
`evaluate.py` tarafından ölçülür; düşük oran bir başarısızlık değil,
raporlanması gereken bir bulgudur.

## Performans

**S: Bir soru 15 saniyeden uzun sürüyor, normal mi?**
CPU üzerinde `phi-3.5-mini` ile 10-20 saniye beklenen aralıktadır. Hızlandırmak
için `TOP_K` değerini 2'ye, `MAX_ANSWER_TOKENS` değerini 128'e düşürün ya da
donanım hızlandırmalı varyanta geçin. Eşik altında kalan sorgular model hiç
çağrılmadığı için yaklaşık yarım saniyede döner.
