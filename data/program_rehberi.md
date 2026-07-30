# Yaz Okulu Program Rehberi

> **Not:** Bu belgedeki sayılar ve kurallar test amaçlı kurgulanmıştır; gerçek
> program verisi değildir. Kasten uydurulmuş olmaları bilinçlidir — dil modeli
> bu bilgileri ön-eğitimden bilemeyeceği için, doğru cevap verdiğinde bunun
> yalnızca retrieval'dan geldiği kesinleşir.

## Genel bilgiler

Program tam zamanlıdır ve **beş hafta** sürer; altıncı hafta yalnızca sunum
tekrarına ayrılmış isteğe bağlı bir haftadır. Dersler hafta içi her gün
09:30'da başlar, 16:30'da biter. Öğle arası 12:30 - 13:30 arasındadır.
Cuma günleri öğleden sonra ders yapılmaz, o zaman dilimi proje çalışmasına
ayrılmıştır.

Takımlar **en fazla üç kişiden** oluşur. Tek başına çalışmak serbesttir ancak
teslim beklentileri aynıdır.

## Haftalık akış

| Hafta | Faz | Odak |
| --- | --- | --- |
| 1 | Faz 1 | RAG kavramı, Foundry Local kurulumu, proje iskeleti |
| 2 | Faz 1 | Embedding, vektör arama, SQLite, prompt temelleri |
| 3 | Faz 2 | Belge alımı ve getirme hattı |
| 4 | Faz 2 | Yerel model entegrasyonu ve arayüz |
| 5 | Faz 3 | Test, değerlendirme, dokümantasyon |
| 6 | Faz 3 | Sunum provası (isteğe bağlı) |

## Teslim tarihleri

- **Hafta 1 Cuma 16:00** — çalışan Foundry Local kurulumu ve "Hello Model"
  çıktısının ekran görüntüsü.
- **Hafta 2 Cuma 16:00** — SQLite şema taslağı ve kosinüs benzerliği egzersizi.
- **Hafta 3 Cuma 16:00** — dolu veritabanı ve çalışan `get_top_chunks()`.
- **Hafta 4 Cuma 16:00** — uçtan uca çalışan soru-cevap uygulaması.
- **Hafta 5 Çarşamba 16:00** — değerlendirme raporu ve README.
- **Hafta 5 Cuma 10:00** — demo günü sunumları.

Geç teslim her gün için not üzerinden **%10** düşürür. Üç günden fazla gecikme
kabul edilmez.

## Değerlendirme ağırlıkları

| Bileşen | Ağırlık |
| --- | --- |
| Çalışan uygulama | %40 |
| Ölçüm ve değerlendirme raporu | %25 |
| Dokümantasyon (README) | %20 |
| Sunum ve demo | %15 |

Geçme notu 100 üzerinden **60**'tır.

## Sunumda beklenenler

Sunum süresi takım başına **10 dakika**, ardından 5 dakika soru-cevaptır.
Sunumda mutlaka yer alması gerekenler:

1. Problem tanımı — asistan hangi ihtiyaca cevap veriyor.
2. Mimari şeması ve bileşenlerin görevleri.
3. Canlı demo: en az bir cevaplanabilir, en az bir cevaplanamaz soru.
4. Ölçüm tablosu ve en az bir ablasyon karşılaştırması.
5. Öğrenilenler — karşılaşılan en az iki somut problem ve çözümü.

Canlı demoda internet bağlantısının kapatılması beklenir; çevrimdışı çalışma
iddiasının kanıtı budur.

## Akademik dürüstlük

Hazır RAG kütüphaneleri (LangChain, LlamaIndex, Haystack) bu programda
**kullanılamaz**. Amaç bileşenleri elle kurarak anlamaktır. Yardımcı araç
kullanımı serbesttir ancak üretilen her satırın açıklanabilmesi gerekir;
sunum sırasında koda dair soru sorulur.
