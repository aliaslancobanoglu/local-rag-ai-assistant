# Demo ve Sunum Notları

Program rehberi sunum için 10 dakika + 5 dakika soru-cevap ayırıyor ve beş
başlık zorunlu tutuyor. Aşağıdaki akış bu beş başlığı sırayla karşılıyor.

## Sunum öncesi hazırlık (demo gününden bir gün önce)

```bash
python smoke_test.py          # saniyeler sürer, hepsi OK olmalı
python data_ingestion.py      # "Değişiklik yok" demeli
python sweep.py               # README tablolarını tazeler
python main.py                # /config ile korpus boyutunu doğrula
```

Modeller diskte önbelleğe alınmış olmalı; demo sırasında indirme başlatmak
10 dakikalık sunumu tek başına bitirir. Laboratuvar makineleri her gece 02:00'de
sıfırlandığı için ilk çalıştırmayı sunumdan **önce** yapmak şart.

İnternet bağlantısını sunum başında kesin. Çevrimdışı çalışma iddiasının kanıtı
budur ve rehber bunu açıkça istiyor.

## Akış

### 1. Problem tanımı (1 dk)

Bir dil modeli yalnızca eğitim verisinde gördüğünü bilir. Bu programın ders
notları, laboratuvar kuralları ve teslim tarihleri hiçbir modelin
parametrelerinde yok. Model bu sorulara ya "bilmiyorum" der ya da makul görünen
bir cevap uydurur.

Asistan, bu belge kümesi üzerinden çevrimdışı ve kaynak göstererek cevap verir.

### 2. Mimari (2 dk)

README'deki şemayı göster. Vurgulanacak dört kutu:

- `data_ingestion.py` — belge → chunk → vektör → SQLite
- `rag_agent.py` — sorgu vektörü, kosinüs benzerliği, eşik
- `foundry_client.py` — tek init, model cache
- `config.py` — hiçbir modülde hardcoded değer yok

Tek cümlelik özet: retrieval NumPy'de tek matris çarpımı, üretim cihaz üzerinde.

### 3. Canlı demo (4 dk)

Sırayı bozmayın; her adım bir öncekinin üzerine bir şey kanıtlıyor.

**Adım 1 — cevaplanabilir soru, `/v` açık.**

```
/v
Laboratuvarda kaç iş istasyonu var?
```

Gösterilecek: üç chunk skorlarıyla listeleniyor, en yüksek skorlu chunk doğru
belgeden geliyor, cevap `[Kaynak: ...]` bloğuyla bitiyor.

**Adım 2 — kapsam dışı soru.**

```
2026 Dünya Kupası'nı kim kazandı?
```

Gösterilecek: hiçbir chunk eşiği geçmiyor, model **hiç çağrılmıyor**, cevap
yarım saniyede dönüyor. Söylenecek cümle: "Burada modeli engelleyen şey prompt
değil, eşik. Model bu soruyu hiç görmedi."

**Adım 3 — near-miss soru. Sistemin sınırını burada gösteriyoruz.**

```
FAISS indeksi nasıl kurulur, adımları nelerdir?
```

Belgelerde FAISS adı geçiyor ama kurulum adımları yok. Sistem bu soruyu
**reddetmiyor**: skor eşiği geçiyor ve model, projenin kendi brute-force
yaklaşımını FAISS kurulumu diye sunuyor.

Bunu saklamayın, ölçümün merkezine koyun. Söylenecek cümle: "İlk test paketimizde
reddetme oranı %100'dü çünkü kapsam dışı sorularımız korpustan çok uzaktı. Yakın
sorular ekleyince oran 3/12'ye düştü. Buradaki asıl bulgu şu: eşiği geçen
soruların hiçbirinde sistem prompt'u devreye girmedi, yani iki katmanlı koruma
tasarımı pratikte tek katman olarak çalışıyor."

Ardından çözümü söyleyin: üretimden önce modele "bu pasajlar bu soruyu cevaplıyor
mu?" diye sormak. Ek bir model çağrısı, iki kat gecikme — ölçüm bunun gerekli
olduğunu gösteriyor.

**Adım 4 — kenar durum.**

```
/config
     
```

Önce aktif ayarları ve korpus yoğunluğunu göster, sonra boş girdi ver: sistem
çökmüyor, girdiyi reddediyor.

### 4. Ölçüm (2 dk)

README'deki iki tabloyu aç.

Söylenmesi gereken en önemli cümle **korpus yoğunluğu** hakkında: 49 chunk'ta
`TOP_K=3` ile sorgu başına korpusun %6,1'i getiriliyor. İlk sürümde korpus 8
chunk'tı ve %37,5 getiriliyordu; o koşulda hit@3 skoru %100 çıkıyordu ama bu
sistemin kalitesini değil korpusun küçüklüğünü ölçüyordu.

Ardından eşik eğrisini göster: yanlış reddetme ve doğru reddetme sütunları zıt
yönde hareket ediyor, seçilen `MIN_SCORE` bu ödünleşmenin bilinçli olarak
verilmiş hali.

Son olarak önek ablasyonu: sorgu talimat öneki açık/kapalı iki koşum, ayrım
aralığındaki fark.

### 5. Öğrenilenler (1 dk)

İki tanesini seçin, üçünü birden anlatmaya vakit yetmez.

- **Ölçüm, korpus olmadan anlamsızdır.** %100 skoru geçerlilik koşulu
  raporlanmadan sunmak, hiçbir şey söylememektir.
- **Aynı hata iki kez uygulanınca sessiz kalır.** Chunking'de overlap hem bölme
  hem birleştirme adımında uygulanıyordu; sistem çalışıyordu, sadece chunk'lar
  şişiyordu. Hatayı çıktıya değil ara veriye bakmak gösterdi.
- **Embedding modelinin kullanım sözleşmesi okunmalı.** Sorgu ve belge tarafını
  simetrik varsaymak hata vermez, sadece skorları düşürür. Bu tür varsayımları
  ancak ablasyon yakalar.

## Muhtemel sorular

**"Reddetme oranınız neden bu kadar düşük?"**
Çünkü test setimiz zor. İlk sürümde 4 kapsam dışı soru vardı ve hepsi korpustan
uzaktı, oran %100'dü. Near-miss sorular ekleyince gerçek performans ortaya çıktı.
Düşük sayı sistemin kötüleştiğini değil, ölçümün dürüstleştiğini gösteriyor.

**"Neden hazır bir vektör veritabanı kullanmadınız?"**
Rehber hazır RAG kütüphanelerini yasaklıyor. Ayrıca 49 chunk'ta brute-force
arama milisaniyeler sürüyor; `sqlite-vec` veya FAISS ~10k chunk'tan sonra
anlamlı hale gelir. Bu sınır README'nin "Bilinen sınırlar" bölümünde yazılı.

**"Cevap yanlış olsaydı nasıl anlardınız?"**
Cevap isabeti metriği tam bunu ölçüyor. Retrieval isabeti yüksek ama cevap
isabeti düşükse sorun prompt'ta veya model kapasitesinde; ikisi de düşükse
sorun retrieval'da. İki metriği ayırmanın sebebi bu.

**"Neden 17 saniye, plan 1-3 saniye diyordu?"**
Plandaki beklenti donanım hızlandırmalı bir kurulum varsayıyor. Saf CPU'da
`phi-3.5-mini` ile gerçekçi aralık 10-20 saniye ve gecikmenin neredeyse tamamı
token üretiminden geliyor — retrieval tarafı milisaniyeler. `MAX_ANSWER_TOKENS`
128'e indirilerek veya winml varyantına geçilerek düşürülebilir.

**"Türkçe cevaplar neden zayıf?"**
`phi-3.5-mini` çok dilli değil. Bu bilinen bir sınır ve README'de yazılı. Cevap
isabeti metriği Türkçe ve İngilizce sorular arasındaki farkı görünür kılıyor.

**"Bir belgeyi değiştirirseniz ne oluyor?"**
Ingest kaynak bazında değişiklik tespiti yapıyor: değişmemiş belge yeniden
vektörleştirilmiyor, değişen belgenin eski chunk'ları siliniyor, `data/`'dan
kaldırılan belgenin satırları temizleniyor. Canlı gösterilebilir.

## Zamanlama

| Bölüm | Süre | Toplam |
| --- | --- | --- |
| Problem tanımı | 1 dk | 1 |
| Mimari | 2 dk | 3 |
| Canlı demo | 4 dk | 7 |
| Ölçüm | 2 dk | 9 |
| Öğrenilenler | 1 dk | 10 |

Demo dört adımda 4 dakika demek, adım başına bir dakika. Her sorgu CPU'da
10-20 saniye sürdüğü için konuşarak bekleyecek malzemeyi önceden hazırlayın —
sessizlik dolduracak cümle, o adımda ne kanıtladığınızdır.
