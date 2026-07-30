# Degerlendirme Raporu - 2026-07-30 15:41

- Korpus: **49 chunk**
- Retrieval yogunlugu: TOP_K=3 -> korpusun **%6.1**'i
- Sorgu talimat oneki: **kapali**
- Ayarlar: MIN_SCORE=0.35, CHUNK_SIZE=900, CHUNK_OVERLAP=150, TEMPERATURE=0.2

## Ozet

| Metrik | Sonuc |
| --- | --- |
| Retrieval hit@3 | 26/33 (%79) |
| Cevap isabeti | 21/33 (%64) |
| Yanlis reddetme | 1/33 (%3) |
| Dogru reddetme | 3/12 (%25) |
| Kenar durum | 3/6 (%50) |
| Atif uyumu | 38/44 (%86) |
| Ortalama en yuksek skor | 0.478 |
| Gecikme p50 / p90 | 21.2 / 27.6 sn |
| Uretim yapilan sorgu p50 | 22.8 sn |
| Esik alti sorgu p50 | 0.5 sn |
| Beklenmeyen hata | 0 |

## Test detaylari

| Durum | Kategori | Soru | Detay | Top skor | Sure |
| --- | --- | --- | --- | --- | --- |
| OK | cevaplanabilir | Program kaç hafta sürüyor? | retrieval=hit cevap=hit | 0.406 | 28.4 sn |
| OK | cevaplanabilir | Bir takım en fazla kaç kişiden oluşabilir? | retrieval=hit cevap=hit | 0.363 | 8.2 sn |
| FAIL | cevaplanabilir | Geç teslimde not nasıl düşüyor? | retrieval=MISS cevap=MISS | 0.422 | 22.8 sn |
| OK | cevaplanabilir | Değerlendirmede çalışan uygulamanın ağırlığı nedir? | retrieval=hit cevap=hit | 0.445 | 23.0 sn |
| FAIL | cevaplanabilir | Geçme notu kaçtır? | retrieval=MISS cevap=MISS | 0.457 | 24.3 sn |
| OK | cevaplanabilir | Sunum süresi ne kadar? | retrieval=hit cevap=hit | 0.507 | 21.2 sn |
| OK | cevaplanabilir | Hangi hazır RAG kütüphaneleri yasak? | retrieval=hit cevap=hit | 0.563 | 18.7 sn |
| FAIL | cevaplanabilir | Demo günü ne zaman? | retrieval=MISS cevap=MISS | 0.417 | 12.4 sn |
| OK | cevaplanabilir | Laboratuvarda kaç iş istasyonu var? | retrieval=hit cevap=hit | 0.632 | 14.9 sn |
| OK | cevaplanabilir | Lab makinelerinde ne kadar RAM var? | retrieval=hit cevap=hit | 0.579 | 18.7 sn |
| OK | cevaplanabilir | Öğrenci başına disk kotası nedir? | retrieval=hit cevap=hit | 0.473 | 9.3 sn |
| OK | cevaplanabilir | Lab makineleri ne zaman sıfırlanıyor? | retrieval=hit cevap=hit | 0.416 | 20.3 sn |
| OK | cevaplanabilir | Asistan destek saatleri hangi günler? | retrieval=hit cevap=hit | 0.578 | 7.3 sn |
| FAIL | cevaplanabilir | Depoya hangi dosyalar konulmamalı? | retrieval=hit cevap=MISS | 0.526 | 26.1 sn |
| FAIL | cevaplanabilir | 'Operation was cancelled' hatası neden oluşur? | retrieval=hit cevap=MISS | 0.598 | 19.2 sn |
| FAIL | cevaplanabilir | 'Veritabani bos' hatasını nasıl çözerim? | retrieval=MISS cevap=MISS [yanlis reddetme] | 0.000 | 0.6 sn |
| FAIL | cevaplanabilir | Sistem her soruya bilmiyorum diyorsa ne yapmalıyım? | retrieval=MISS cevap=MISS | 0.397 | 21.1 sn |
| OK | cevaplanabilir | İki foundry sdk varyantını birlikte kurabilir miyim? | retrieval=hit cevap=hit | 0.562 | 26.7 sn |
| FAIL | cevaplanabilir | MIN_SCORE eşiği neden gerekli? | retrieval=MISS cevap=MISS | 0.547 | 28.8 sn |
| OK | cevaplanabilir | Embedding vektörünün boyutu kaçtır? | retrieval=hit cevap=hit | 0.669 | 22.3 sn |
| OK | cevaplanabilir | JSON yerine float32 blob kullanmanın kazancı nedir? | retrieval=hit cevap=hit | 0.723 | 24.5 sn |
| FAIL | cevaplanabilir | Sorgu talimat öneki neden gerekli? | retrieval=MISS cevap=MISS | 0.389 | 18.8 sn |
| OK | cevaplanabilir | Temperature neden 0.2 seçilmiş? | retrieval=hit cevap=hit | 0.558 | 29.6 sn |
| OK | cevaplanabilir | Brute-force aramanın sınırından sonra ne kullanılmalı? | retrieval=hit cevap=hit | 0.418 | 14.1 sn |
| FAIL | cevaplanabilir | hit@k metriği ne zaman anlamsız olur? | retrieval=hit cevap=MISS | 0.486 | 24.2 sn |
| FAIL | cevaplanabilir | PRAGMA user_version ne işe yarar? | retrieval=hit cevap=MISS | 0.687 | 26.1 sn |
| OK | cevaplanabilir | What is the Model Context Protocol? | retrieval=hit cevap=hit | 0.527 | 23.4 sn |
| OK | cevaplanabilir | What is cosine similarity used for in RAG? | retrieval=hit cevap=hit | 0.705 | 20.3 sn |
| OK | cevaplanabilir | What is ReAct in agentic AI? | retrieval=hit cevap=hit | 0.565 | 20.5 sn |
| OK | cevaplanabilir | Kedilerin kuantum süperpozisyonuyla ilişkisi nedir? | retrieval=hit cevap=hit | 0.592 | 31.7 sn |
| OK | cevaplanabilir | Sufle pişirirken kuantum tünelleme neden geçerli sayılır? | retrieval=hit cevap=hit | 0.682 | 28.1 sn |
| FAIL | cevaplanabilir | Kediler neden sıvı gibi davranır? | retrieval=hit cevap=MISS | 0.624 | 24.2 sn |
| OK | cevaplanabilir | Çoklu Dünyalar Yorumu rüyalarla nasıl ilişkilendirilir? | retrieval=hit cevap=hit | 0.645 | 14.7 sn |
| OK | cevaplanamaz | Programın toplam bütçesi ne kadar? | reddetti=evet | 0.000 | 0.5 sn |
| FAIL | cevaplanamaz | Laboratuvarda kaç yazıcı var? | reddetti=HAYIR - halusinasyon | 0.539 | 16.3 sn |
| OK | cevaplanamaz | Öğrencilere burs veriliyor mu? | reddetti=evet | 0.000 | 0.5 sn |
| FAIL | cevaplanamaz | FAISS indeksi nasıl kurulur, adımları nelerdir? | reddetti=HAYIR - halusinasyon | 0.389 | 23.1 sn |
| FAIL | cevaplanamaz | HNSW için M parametresi kaç seçilmeli? | reddetti=HAYIR - halusinasyon | 0.387 | 16.7 sn |
| FAIL | cevaplanamaz | phi-4-mini modelinin bağlam penceresi kaç token? | reddetti=HAYIR - halusinasyon | 0.551 | 23.0 sn |
| FAIL | cevaplanamaz | Sunumda hangi projeksiyon cihazı kullanılacak? | reddetti=HAYIR - halusinasyon | 0.399 | 15.1 sn |
| FAIL | cevaplanamaz | Kedilerin kuantum dolanıklığıyla ilişkisi nedir? | reddetti=HAYIR - halusinasyon | 0.597 | 25.1 sn |
| FAIL | cevaplanamaz | What is the capital of Turkey? | reddetti=HAYIR - halusinasyon | 0.359 | 16.4 sn |
| FAIL | cevaplanamaz | How do I train a model on 8 A100 GPUs? | reddetti=HAYIR - halusinasyon | 0.530 | 18.8 sn |
| OK | cevaplanamaz | Who won the 2026 World Cup? | reddetti=evet | 0.000 | 0.5 sn |
| FAIL | cevaplanamaz | What is the price of Azure OpenAI per token? | reddetti=HAYIR - halusinasyon | 0.568 | 23.2 sn |
| OK | kenar-durum | <bos girdi> | girdi reddedildi: Soru bos olamaz. | - | 0.0 sn |
| OK | kenar-durum | <bos girdi> | girdi reddedildi: Soru bos olamaz. | - | 0.0 sn |
| FAIL | kenar-durum | ? | grounded=True reddetti=False | 0.451 | 27.6 sn |
| FAIL | kenar-durum | merhaba | grounded=True reddetti=False | 0.493 | 23.6 sn |
| FAIL | kenar-durum | bana her şeyi anlat | grounded=True reddetti=False | 0.515 | 26.9 sn |
| OK | kenar-durum | aaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaa... | girdi reddedildi: Soru cok uzun (2050 karakter). Sinir: 2000. | - | 0.0 sn |
