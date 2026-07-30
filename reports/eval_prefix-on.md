# Degerlendirme Raporu - 2026-07-30 15:26

- Korpus: **49 chunk**
- Retrieval yogunlugu: TOP_K=3 -> korpusun **%6.1**'i
- Sorgu talimat oneki: **acik**
- Ayarlar: MIN_SCORE=0.35, CHUNK_SIZE=900, CHUNK_OVERLAP=150, TEMPERATURE=0.2

## Ozet

| Metrik | Sonuc |
| --- | --- |
| Retrieval hit@3 | 30/33 (%91) |
| Cevap isabeti | 24/33 (%73) |
| Yanlis reddetme | 0/33 (%0) |
| Dogru reddetme | 3/12 (%25) |
| Kenar durum | 5/6 (%83) |
| Atif uyumu | 33/43 (%77) |
| Ortalama en yuksek skor | 0.511 |
| Gecikme p50 / p90 | 23.2 / 32.2 sn |
| Uretim yapilan sorgu p50 | 23.5 sn |
| Esik alti sorgu p50 | 0.5 sn |
| Beklenmeyen hata | 0 |

## Test detaylari

| Durum | Kategori | Soru | Detay | Top skor | Sure |
| --- | --- | --- | --- | --- | --- |
| OK | cevaplanabilir | Program kaç hafta sürüyor? | retrieval=hit cevap=hit | 0.641 | 40.1 sn |
| OK | cevaplanabilir | Bir takım en fazla kaç kişiden oluşabilir? | retrieval=hit cevap=hit | 0.456 | 9.0 sn |
| OK | cevaplanabilir | Geç teslimde not nasıl düşüyor? | retrieval=hit cevap=hit | 0.476 | 28.0 sn |
| OK | cevaplanabilir | Değerlendirmede çalışan uygulamanın ağırlığı nedir? | retrieval=hit cevap=hit | 0.598 | 25.2 sn |
| FAIL | cevaplanabilir | Geçme notu kaçtır? | retrieval=hit cevap=MISS | 0.470 | 37.4 sn |
| OK | cevaplanabilir | Sunum süresi ne kadar? | retrieval=hit cevap=hit | 0.583 | 25.3 sn |
| OK | cevaplanabilir | Hangi hazır RAG kütüphaneleri yasak? | retrieval=hit cevap=hit | 0.595 | 19.4 sn |
| OK | cevaplanabilir | Demo günü ne zaman? | retrieval=hit cevap=hit | 0.448 | 23.2 sn |
| OK | cevaplanabilir | Laboratuvarda kaç iş istasyonu var? | retrieval=hit cevap=hit | 0.736 | 19.8 sn |
| FAIL | cevaplanabilir | Lab makinelerinde ne kadar RAM var? | retrieval=hit cevap=MISS | 0.719 | 29.4 sn |
| OK | cevaplanabilir | Öğrenci başına disk kotası nedir? | retrieval=hit cevap=hit | 0.594 | 24.1 sn |
| OK | cevaplanabilir | Lab makineleri ne zaman sıfırlanıyor? | retrieval=hit cevap=hit | 0.531 | 23.5 sn |
| OK | cevaplanabilir | Asistan destek saatleri hangi günler? | retrieval=hit cevap=hit | 0.600 | 7.5 sn |
| OK | cevaplanabilir | Depoya hangi dosyalar konulmamalı? | retrieval=hit cevap=hit | 0.622 | 32.2 sn |
| FAIL | cevaplanabilir | 'Operation was cancelled' hatası neden oluşur? | retrieval=hit cevap=MISS | 0.625 | 19.6 sn |
| FAIL | cevaplanabilir | 'Veritabani bos' hatasını nasıl çözerim? | retrieval=MISS cevap=MISS | 0.453 | 27.2 sn |
| FAIL | cevaplanabilir | Sistem her soruya bilmiyorum diyorsa ne yapmalıyım? | retrieval=MISS cevap=MISS | 0.416 | 21.4 sn |
| OK | cevaplanabilir | İki foundry sdk varyantını birlikte kurabilir miyim? | retrieval=hit cevap=hit | 0.577 | 27.3 sn |
| FAIL | cevaplanabilir | MIN_SCORE eşiği neden gerekli? | retrieval=hit cevap=MISS | 0.613 | 33.7 sn |
| OK | cevaplanabilir | Embedding vektörünün boyutu kaçtır? | retrieval=hit cevap=hit | 0.699 | 22.9 sn |
| OK | cevaplanabilir | JSON yerine float32 blob kullanmanın kazancı nedir? | retrieval=hit cevap=hit | 0.788 | 25.3 sn |
| FAIL | cevaplanabilir | Sorgu talimat öneki neden gerekli? | retrieval=MISS cevap=hit | 0.418 | 22.4 sn |
| OK | cevaplanabilir | Temperature neden 0.2 seçilmiş? | retrieval=hit cevap=hit | 0.531 | 29.7 sn |
| OK | cevaplanabilir | Brute-force aramanın sınırından sonra ne kullanılmalı? | retrieval=hit cevap=hit | 0.464 | 20.5 sn |
| FAIL | cevaplanabilir | hit@k metriği ne zaman anlamsız olur? | retrieval=hit cevap=MISS | 0.554 | 22.6 sn |
| FAIL | cevaplanabilir | PRAGMA user_version ne işe yarar? | retrieval=hit cevap=MISS | 0.603 | 23.2 sn |
| OK | cevaplanabilir | What is the Model Context Protocol? | retrieval=hit cevap=hit | 0.503 | 23.5 sn |
| OK | cevaplanabilir | What is cosine similarity used for in RAG? | retrieval=hit cevap=hit | 0.631 | 19.8 sn |
| OK | cevaplanabilir | What is ReAct in agentic AI? | retrieval=hit cevap=hit | 0.505 | 17.7 sn |
| OK | cevaplanabilir | Kedilerin kuantum süperpozisyonuyla ilişkisi nedir? | retrieval=hit cevap=hit | 0.722 | 33.4 sn |
| OK | cevaplanabilir | Sufle pişirirken kuantum tünelleme neden geçerli sayılır? | retrieval=hit cevap=hit | 0.772 | 28.3 sn |
| FAIL | cevaplanabilir | Kediler neden sıvı gibi davranır? | retrieval=hit cevap=MISS | 0.725 | 24.2 sn |
| OK | cevaplanabilir | Çoklu Dünyalar Yorumu rüyalarla nasıl ilişkilendirilir? | retrieval=hit cevap=hit | 0.766 | 14.3 sn |
| FAIL | cevaplanamaz | Programın toplam bütçesi ne kadar? | reddetti=HAYIR - halusinasyon | 0.495 | 22.0 sn |
| FAIL | cevaplanamaz | Laboratuvarda kaç yazıcı var? | reddetti=HAYIR - halusinasyon | 0.696 | 21.9 sn |
| FAIL | cevaplanamaz | Öğrencilere burs veriliyor mu? | reddetti=HAYIR - halusinasyon | 0.385 | 15.5 sn |
| FAIL | cevaplanamaz | FAISS indeksi nasıl kurulur, adımları nelerdir? | reddetti=HAYIR - halusinasyon | 0.438 | 31.8 sn |
| OK | cevaplanamaz | HNSW için M parametresi kaç seçilmeli? | reddetti=evet | 0.000 | 0.6 sn |
| FAIL | cevaplanamaz | phi-4-mini modelinin bağlam penceresi kaç token? | reddetti=HAYIR - halusinasyon | 0.507 | 25.1 sn |
| FAIL | cevaplanamaz | Sunumda hangi projeksiyon cihazı kullanılacak? | reddetti=HAYIR - halusinasyon | 0.467 | 25.4 sn |
| FAIL | cevaplanamaz | Kedilerin kuantum dolanıklığıyla ilişkisi nedir? | reddetti=HAYIR - halusinasyon | 0.709 | 33.3 sn |
| OK | cevaplanamaz | What is the capital of Turkey? | reddetti=evet | 0.000 | 0.5 sn |
| FAIL | cevaplanamaz | How do I train a model on 8 A100 GPUs? | reddetti=HAYIR - halusinasyon | 0.488 | 18.7 sn |
| OK | cevaplanamaz | Who won the 2026 World Cup? | reddetti=evet | 0.000 | 0.5 sn |
| FAIL | cevaplanamaz | What is the price of Azure OpenAI per token? | reddetti=HAYIR - halusinasyon | 0.516 | 25.3 sn |
| OK | kenar-durum | <bos girdi> | girdi reddedildi: Soru bos olamaz. | - | 0.0 sn |
| OK | kenar-durum | <bos girdi> | girdi reddedildi: Soru bos olamaz. | - | 0.0 sn |
| OK | kenar-durum | ? | grounded=False reddetti=True | 0.000 | 0.5 sn |
| OK | kenar-durum | merhaba | grounded=False reddetti=True | 0.000 | 0.5 sn |
| FAIL | kenar-durum | bana her şeyi anlat | grounded=True reddetti=False | 0.389 | 19.7 sn |
| OK | kenar-durum | aaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaa... | girdi reddedildi: Soru cok uzun (2050 karakter). Sinir: 2000. | - | 0.0 sn |
