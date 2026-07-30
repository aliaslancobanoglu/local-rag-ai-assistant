# Yerel RAG Asistanı — Microsoft Foundry Local

Tamamen cihaz üzerinde çalışan bir belge soru-cevap asistanı. İnternet bağlantısı
olmadan, kendi belgelerinden alınan bağlamla cevap üretir.

## Mimari

```
Kullanıcı sorusu
      │
      ▼
   main.py ──────────────► rag_agent.answer_query()
                                │
                 ┌──────────────┼──────────────┐
                 ▼              ▼              ▼
        embed_query()   SQLite (BLOB)    complete_chat()
        (qwen3-emb)     cosine/numpy     (phi-3.5-mini)
                 └──────── foundry_client.py ─┘
```

| Dosya                | Görevi                                                    |
| -------------------- | --------------------------------------------------------- |
| `config.py`          | Tüm sabitler (model alias, chunk boyutu, TOP_K, eşik)     |
| `foundry_client.py`  | Foundry Local SDK sarmalayıcısı; tek init, model cache    |
| `setup_database.py`  | Şema + blob dönüşümleri + sürüm tabanlı migration          |
| `data_ingestion.py`  | Belge → chunk → batch embedding → SQLite                  |
| `rag_agent.py`       | Retrieval (top-K + eşik) + prompt kurma + generation      |
| `main.py`            | CLI döngüsü                                               |
| `evaluate.py`        | Faz 3 test koşumu (hit@k, cevap isabeti, reddetme, atıf)  |
| `sweep.py`           | Eşik taraması + sorgu öneki ablasyonu                     |
| `smoke_test.py`      | Model gerektirmeyen birim testleri                        |
| `SUNUM.md`           | Demo akışı, zamanlama ve muhtemel sorular                 |

## Kurulum

```bash
python -m venv .venv
# Windows:  .venv\Scripts\activate
# macOS:    source .venv/bin/activate

pip install -r requirements.txt
# Windows'ta donanım hızlandırma için (foundry-local-sdk YERİNE):
#   pip install foundry-local-sdk-winml
# İki varyantı aynı ortama kurma.
```

## Çalıştırma

```bash
python smoke_test.py                # model gerektirmeyen hızlı kontrol
python setup_database.py            # şema (--reset ile sıfırdan)
python data_ingestion.py            # data/ altındaki belgeleri indeksle
python main.py                      # soru-cevap CLI
python sweep.py                     # eşik taraması + ablasyon (hızlı)
python evaluate.py                  # tam uçtan uca test koşumu (yavaş)
```

İlk çalıştırmada modeller indirilir (internet gerekir, ~2–3 GB). Sonrasında
tamamen çevrimdışı.

CLI komutları: `/help` komut listesi, `/v` retrieval skorları, `/config` aktif
ayarlar ve korpus boyutu, `/reload` indeksi bellekten atar, `/q` çıkar.

## Kendi belgenizi ekleme

`data/` klasörüne `.txt` veya `.md` uzantılı bir dosya bırakmak yeterli, sonra:

```bash
python data_ingestion.py
```

Ingest **kaynak bazında değişiklik tespiti** yapar:

- İçeriği değişmemiş belge yeniden vektörleştirilmez (embedding çağrısı yapılmaz).
- İçeriği değişmiş belgenin eski chunk'ları silinip yenileri yazılır — öksüz
  satır kalmaz.
- `data/` içinden silinmiş bir belgenin satırları veritabanından temizlenir.

`--reset` yalnızca şema değiştiğinde veya embedding modeli değiştirildiğinde
gerekir.

Yeni belge eklendiğinde `evaluate.py` içindeki `TEST_CASES` listesine o
belgeyi hedefleyen en az bir soru eklemek gerekir; aksi halde retrieval'ın
yeni içerikte de çalıştığına dair ölçülebilir bir kanıt olmaz.

## Tasarım kararları

**Neden float32 BLOB, JSON değil?** JSON'da vektör başına ~22 KB, float32
blob'da 4 KB. Ayrıca her sorguda `json.loads` yapmak gerekmiyor —
`np.frombuffer` sıfır kopya.

**Neden `content_hash` UNIQUE?** `data_ingestion.py` iki kez çalıştığında
kopya kayıt oluşmasın diye. `INSERT OR IGNORE` idempotent ingest sağlar.

**Neden overlap tek noktada uygulanıyor?** İlk sürümde uzun paragraflar hem
bölme sırasında hem de son adımda örtüşüyordu; kuyruk metinde iki kez
görünüyor ve chunk uzunluğu `CHUNK_SIZE` sınırını aşıyordu. Artık bölme
örtüşmesiz yapılıyor, overlap yalnızca son adımda ekleniyor. Gövde sınırı
`CHUNK_SIZE - CHUNK_OVERLAP - 1` olarak alındığı için toplam uzunluk sınırı
aşamaz; bu `smoke_test.py` tarafından doğrulanıyor.

**Neden sorgu ve belge farklı vektörleştiriliyor?** `qwen3-embedding` ailesi
asimetrik kullanım için eğitilmiştir: belgeler düz metin, sorgular talimat
öneki ile verilir. Önek olmadan iki taraf farklı dağılımlardan gelir ve
benzerlik skorları sistematik olarak düşer. Etkisi `--no-prefix` ablasyonuyla
ölçülebilir.

**Neden cosine = dot product?** qwen3-embedding-0.6b vektörleri zaten
L2-normalize dönüyor (‖v‖ = 1.0). Normalize vektörlerde cosine similarity
dot product'a eşittir, yani her karşılaştırmada norm hesaplamak gereksiz.
Yine de indeks yüklenirken bir kez güvenlik normalizasyonu uygulanıyor; model
değişirse skorların sessizce bozulmaması için.

**Neden `MIN_SCORE` eşiği?** Eşik olmadan sistem her zaman "en yakın" chunk'ı
bulur — alakasız olsa bile. Model o alakasız bağlamla cevap uydurur. Eşik,
"bilmiyorum" demeyi *mümkün* kılan şeydir.

**Neden `complete_chat`, `chat.completions.create` değil?** Native SDK client'ı
OpenAI arayüzünü taşımaz; o REST sunucusuna aittir. Native yol: `complete_chat`.

**Neden SDK importu tembel?** Modül seviyesinde import edilseydi
`data_ingestion → foundry_client → SDK` zinciri yüzünden `chunk_text` gibi saf
fonksiyonlar SDK kurulu olmayan bir ortamda test edilemezdi. `smoke_test.py`
bu sayede her yerde saniyeler içinde koşuyor.

## Ayar düğmeleri (`config.py`)

| Parametre        | Varsayılan | Etkisi                                                  |
| ---------------- | ---------- | ------------------------------------------------------- |
| `CHUNK_SIZE`     | 900        | Küçült → daha isabetli retrieval, daha az bağlam        |
| `CHUNK_OVERLAP`  | 150        | Sınırda kalan cümlelerin kaybolmasını önler             |
| `TOP_K`          | 3          | Artır → daha çok bağlam, daha yavaş, daha çok gürültü   |
| `MIN_SCORE`      | 0.35       | Artır → daha çok "bilmiyorum". Bedelsiz değil, "Bulgular" bölümüne bak |
| `TEMPERATURE`    | 0.2        | Artır → daha çeşitli ama belgeden sapan cevaplar        |
| `USE_QUERY_PREFIX` | True     | Kapat → sorgu/belge asimetrisi kaybolur, skorlar düşer  |

> `MIN_SCORE` bu kurulumun tek gerçek koruma mekanizmasıdır; sistem prompt'undaki
> reddetme talimatı ölçümde hiçbir vakada devreye girmemiştir. Eşiği yükseltmek
> halüsinasyonu azaltır ama yanlış reddetmeyi orantısız artırır — ayrıntı ve
> sayılar için "Bulgular" bölümüne bakın.

## Ölçüm yöntemi

`evaluate.py` beş metriği **ayrı ayrı** raporlar, çünkü bir RAG sistemi iki
bağımsız yerde bozulabilir: yanlış belge getirilir ya da doğru belge getirilip
yanlış cevap üretilir. Tek bir "doğruluk" sayısı bu ikisini ayırt edemez.

| Metrik | Neyi ölçer |
| --- | --- |
| Retrieval hit@k | Beklenen anahtar, getirilen K chunk içinde mi |
| Cevap isabeti | Beklenen anahtar, modelin **ürettiği** cevapta mı |
| Yanlış reddetme | Cevaplanabilir soruda gereksiz "bilmiyorum" |
| Doğru reddetme | Kapsam dışı soruda reddedildi mi |
| Atıf uyumu | Cevap `[Kaynak: ...]` bloğu içeriyor mu |

Test paketi 51 vakadan oluşur: 33 cevaplanabilir, 12 cevaplanamaz, 6 kenar
durum. Cevaplanamaz soruların 8'i **near-miss**'tir — belgelerde geçen bir
kavrama yakın ama cevabı belgelerde bulunmayan sorular (örneğin FAISS adı
geçiyor ama kurulum adımları yok). Eşiğin gerçek ayırt etme gücünü ölçen
kısım budur; korpustan çok uzak sorular kolay vakalardır.

Kenar durumlar: boş girdi, yalnızca boşluk, tek karakter, selamlama, aşırı
genel soru, sınırı aşan uzunlukta girdi. Beklenen davranış çökmeden reddetmek.

### Korpus bileşimi

`data/` klasörü 16 belge / 49 chunk içerir ve dört gruba ayrılır:

| Grup | Belge | Amaç |
| --- | --- | --- |
| Ders notları | 6 | Projenin kendi konuları; model bunları kısmen ön-eğitimden bilebilir |
| Kurgusal kurum belgeleri | 2 | Program rehberi ve laboratuvar bilgileri — sayılar kasten uydurulmuştur |
| Teknik SSS | 1 | Bu projeye özgü hata mesajları ve çözümleri |
| Özgün örnek belgeler | 7 | İlk sürümden gelen belgeler (MCP/agentic AI ve kurgusal kuantum metinleri) |

Program planı başlangıç bilgi tabanı için 5–10 belge öneriyor. Bu sayı
aşılmıştır çünkü hit@k metriği yalnızca `TOP_K / toplam_chunk` oranı küçükse
bilgi taşır. 10 kısa belgeyle korpus ~15 chunk'ta kalır ve `TOP_K = 3` ile
sorgu başına %20'si getirilir; bu koşulda yüksek isabet sistemin değil
korpusun ölçüsüdür. 49 chunk ile oran %6,1'e iner.

Groundedness'in en saf kanıtı kurgusal belgelere dayanan sorulardır: model
bunları hiçbir şekilde bilemez, doğru cevap verirse bilgi retrieval'dan
gelmiştir.

### Korpus yoğunluğu — metriğin geçerlilik koşulu

hit@k yalnızca `TOP_K / toplam_chunk` oranı küçükse bilgi taşır. 8 chunk'lık
bir korpusta `TOP_K = 3` seçmek, her sorguda korpusun %37,5'ini getirmek
demektir; bu koşulda rastgele seçim bile yüksek isabet üretir ve %100 sonucu
sistemin kalitesini değil korpusun küçüklüğünü gösterir.

Bu depodaki `data/` klasörü 16 belge / 49 chunk içerir, yani `TOP_K = 3` ile
sorgu başına korpusun **%6,1'i** getirilir. `data_ingestion.py` bu oranı her
koşumda ekrana basar; ölçüm raporlanırken birlikte verilmelidir.

### Ölçümü yeniden üretme

Tek komutla, model çağırmadan:

```bash
python data_ingestion.py --reset
python sweep.py
```

`sweep.py` her test sorusunun top-K skorunu bir kez hesaplar, ardından tüm eşik
değerlerini aynı skorlar üzerinde değerlendirir. Çıktı iki tablodur: sorgu
talimat öneki ablasyonu ve `MIN_SCORE` eşik eğrisi. Sonuçları doğrudan aşağıdaki
"Ölçüm sonuçları" bölümüne, işaretli bloğun içine yazar.

Uçtan uca ölçüm (cevap isabeti, atıf uyumu ve gecikme için) ayrıca gerekir:

```bash
python evaluate.py                 # reports/eval_prefix-on.md
python evaluate.py --no-prefix     # reports/eval_prefix-off.md
```

Bu koşum her cevaplanabilir soru için model çağırır; CPU'da on dakikaları
bulabilir. Rapor için bir kez koşmak yeterlidir.

## Ölçüm sonuçları

**Koşum ortamı:** 13th Gen Intel Core i7-13620H (10 çekirdek / 16 iş parçacığı),
15,7 GB RAM, Windows 11 Pro 10.0.26200. Hızlandırma varyantı **kurulu değil**:
`foundry-local-sdk` 1.2.4 (`foundry-local-core` 1.2.4, `onnxruntime-core` 1.26.0),
yani tüm çıkarım CPU üzerinde koşuyor — yüklenen model kimliği
`qwen3-embedding-0.6b-generic-cpu`. `foundry-local-sdk-winml` kurulu değildir.

Aşağıdaki iki tablo `python sweep.py` tarafından otomatik üretilir. Tarama
model çağırmaz, yalnızca embedding hesaplar; bu yüzden tam koşumun çok altında
sürede biter ve eşik seçimini deneysel olarak gerekçelendirir.

<!-- OLCUM:BASLA -->

**Korpus:** 49 chunk - `TOP_K=3` ile sorgu basina korpusun %6.1'i getiriliyor.

### Sorgu talimat oneki ablasyonu

| Olcum | Onek acik | Onek kapali |
| --- | --- | --- |
| Retrieval hit@3 | 30/33 (%91) | 26/33 (%79) |
| Cevaplanabilir ort. en yuksek skor | 0.589 | 0.530 |
| Cevaplanamaz ort. en yuksek skor | 0.460 | 0.433 |
| **Ayrim araligi** | **0.129** | **0.097** |
| Cevaplanabilirlerin en dusugu | 0.416 | 0.341 |
| Cevaplanamazlarin en yuksegi | 0.709 | 0.597 |

Ayrim araligi buyudukce esik secimi kolaylasir: iki dagilim birbirinden uzaksa genis bir esik araligi hem yanlis reddetmeyi hem halusinasyonu dusuk tutar. Daraldikca esik bir odunlesme haline gelir.

### Esik taramasi (onek acik)

| MIN_SCORE | Yanlis reddetme | Dogru reddetme |
| --- | --- | --- |
| 0.25 | 0/33 (%0) | 1/12 (%8) |
| 0.30 | 0/33 (%0) | 2/12 (%17) |
| 0.35 | 0/33 (%0) | 3/12 (%25) **<- varsayilan** |
| 0.40 | 0/33 (%0) | 4/12 (%33) |
| 0.45 | 3/33 (%9) | 5/12 (%42) |
| 0.50 | 8/33 (%24) | 8/12 (%67) |

Iki sutun zit yonde hareket eder. Esik yukseldikce sistem daha cok kapsam disi soruyu bloklar (iyi) ama cevaplayabilecegi sorulari da reddetmeye baslar (kotu). Secilen deger bu odunlesmenin bilincli olarak verilmis halidir.

> Bu tablolar `python sweep.py` tarafindan uretilir; elle duzenlenmez.

<!-- OLCUM:BITTI -->

### Uçtan uca sonuçlar

`python evaluate.py` çıktısındaki özet buraya girilir. Tam koşum her
cevaplanabilir soru için model çağırdığı için CPU'da on dakikaları bulur;
rapor için bir kez koşmak yeterlidir.

| Metrik | Sonuç |
| --- | --- |
| Retrieval hit@3 | 30/33 (%91) |
| Cevap isabeti | 24/33 (%73) |
| Yanlış reddetme | 0/33 (%0) |
| Doğru reddetme | 3/12 (%25) |
| Kenar durum | 5/6 (%83) |
| Atıf uyumu | 33/43 (%77) |
| Gecikme p50 / p90 | 23,2 / 32,2 sn |

Ortalama en yüksek skor 0,511; üretim yapılan sorgularda p50 23,5 sn, eşik
altında kalıp modeli hiç çağırmayan sorgularda p50 0,5 sn. Beklenmeyen hata
sayısı 0. Koşum 49 chunk'lık korpus ve `MIN_SCORE = 0.35` ile alınmıştır.

Ayrıntılı vaka listesi `reports/eval_prefix-on.md` dosyasındadır.

### Bulgular

**Reddetme, bu kurulumun en zayıf noktası.** Doğru reddetme 3/12 çıktı. İlk
sürümdeki test paketi 4 kapsam dışı soru içeriyordu ve hepsi korpustan çok uzaktı;
o pakette oran %100'dü. Near-miss soruları (belgelerde geçen bir kavrama yakın ama
cevabı belgelerde olmayan sorular) eklenince oran çöktü. İlk ölçüm sistemin
kalitesini değil test setinin kolaylığını ölçüyormuş.

**İkinci koruma katmanı çalışmıyor.** Mimari iki katman öngörüyordu: skor eşiği ve
sistem prompt'undaki "bağlamda yoksa reddet" talimatı. Ölçüm gösteriyor ki eşiği
geçen 9 sorunun tamamında model yine de cevap üretti — sistem prompt'u tek bir
vakayı bile durduramadı. `phi-3.5-mini` bu talimatı Türkçe bağlamda uygulamıyor.
Dolayısıyla pratikte tek katman vardır: eşik.

**Bazı near-miss sorular eşikle ayrılamaz.** `Kedilerin kuantum dolanıklığıyla
ilişkisi nedir?` sorusu 0,709 skor aldı — birçok gerçek cevaplanabilir sorudan yüksek.
Korpusta süperpozisyon belgesi var ve soru sözcüksel olarak ona çok yakın. Kosinüs
benzerliği "konu aynı" ile "cevap burada" arasındaki farkı göremez. Bu, eşik tabanlı
reddetmenin mimari sınırıdır, ayar hatası değildir.

**Eşik seçimi ücretsiz kazanç sunmuyor.** Eşik taraması, doğru reddetmeyi anlamlı
şekilde artıran her değerin yanlış reddetmeyi de belirgin şekilde artırdığını
gösteriyor; ayrım aralığı 0,129 olduğu için iki dağılım yeterince ayrışmıyor.
Varsayılan 0.35 korunmuştur çünkü hiçbir eşik değeri iki metriği aynı anda kabul
edilebilir seviyede tutmuyor. Tercih bilinçlidir: bu kurulum yanlış reddetmeyi
düşük tutup halüsinasyon riskini kabul ediyor.

**Beklenmedik bulgu: atıf uyumu retrieval kalitesiyle ters yönde hareket ediyor.**
Sorgu öneki kapalıyken atıf uyumu 38/44 (%86) iken açıkken 33/43'e (%77) düşüyor.
Daha alakalı bağlam gelmesi, modelin biçim talimatına uyumunu artırmıyor. Bu,
`phi-3.5-mini`'nin Türkçe zayıflığıyla tutarlı.

**Ne yapılmalıydı?** Eşik tek başına yetmiyorsa doğru çözüm ikinci bir doğrulama
adımıdır: üretimden önce modele "bu pasajlar bu soruyu cevaplıyor mu? sadece
EVET/HAYIR" diye sorup HAYIR gelirse reddetmek. Bu ek bir model çağrısı demek,
gecikmeyi iki katına çıkarır. Bu programın kapsamı dışındadır ama ölçüm bu adımın
gerekli olduğunu gösteriyor.

### Gecikme hakkında not

Program planı yanıt süresi için ~1–3 saniyelik bir beklenti koyuyor. Bu
beklenti donanım hızlandırmalı bir kurulum veya daha küçük bir model varsayar.
`phi-3.5-mini` ile saf CPU üzerinde gerçekçi aralık **10–20 saniyedir** ve
gecikmenin neredeyse tamamı token üretiminden gelir; retrieval tarafı
(embedding + 49×1024 matris çarpımı) milisaniyeler mertebesindedir.

Gecikmeyi düşürmek için sırasıyla: `MAX_ANSWER_TOKENS` değerini 128'e indirmek,
`TOP_K` değerini 2'ye düşürmek (bağlam kısalır, prefill hızlanır) ve donanım
hızlandırmalı `foundry-local-sdk-winml` varyantına geçmek.

Eşik altında kalan sorgular modeli hiç çağırmadığı için yaklaşık yarım saniyede
döner. Bu yüzden `evaluate.py` gecikmeyi üretim yapılan ve yapılmayan sorgular
için ayrı raporlar — tek bir ortalama, reddetme oranı yükseldikçe yanıltıcı
şekilde iyileşir.

## Öğrenilenler

**Ölçüm, korpus olmadan anlamsızdır.** İlk sürümde 8 chunk üzerinde %100
retrieval isabeti alınmıştı. Sayı doğruydu ama hiçbir şey kanıtlamıyordu:
`TOP_K=3` ile korpusun üçte biri zaten getiriliyordu. Bir metrik raporlanırken
geçerlilik koşulunun da raporlanması gerekiyor.

**Aynı hatanın iki kez uygulanması sessizce geçebilir.** Chunking'de overlap
hem bölme hem birleştirme adımında uygulanıyordu. Sistem çalışıyordu, testler
geçiyordu, sadece chunk'lar gereksiz yere şişiyor ve sınır aşılıyordu. Hatayı
gösteren şey veritabanına bakıp bir chunk'ın cümle ortasından başladığını
görmek oldu — çıktıya değil, ara veriye bakmak gerekiyordu.

**Embedding modelinin kullanım sözleşmesi okunmalı.** Sorgu ve belge tarafının
simetrik olduğunu varsaymak sessiz bir kalite kaybıdır; hata vermez, sadece
skorlar düşer. Bu tür varsayımları yakalamanın tek yolu ablasyon koşmaktır.

**Hızlı test, yavaş testten önce gelmeli.** Her regresyonu 20 saniyelik model
çağrılarının ardından fark etmek geliştirmeyi durduruyordu. `smoke_test.py`
saf mantığı saniyeler içinde doğruluyor; atıf regex'indeki bir hata da ilk
koşumda böyle yakalandı.

## Kaynaklar

Proje aşağıdaki resmî kaynaklar izlenerek geliştirilmiştir:

- Microsoft Learn — [What is Foundry Local?](https://learn.microsoft.com/azure/foundry-local/what-is-foundry-local)
- Microsoft Learn — [Get started with Foundry Local](https://learn.microsoft.com/azure/foundry-local/get-started)
- Microsoft Learn — [Tutorial: Build a RAG application](https://learn.microsoft.com/azure/foundry-local/tutorials/tutorial-build-rag-app)
- Microsoft Tech Community — [Building Your First Local RAG Application with Foundry Local](https://techcommunity.microsoft.com/blog/azuredevcommunityblog/building-your-first-local-rag-application-with-foundry-local/4501968) (topluluk içeriği)
- SQLite — [About SQLite](https://sqlite.org/about.html)

Retrieval mantığı Microsoft eğitim materyalindeki `find_relevant()` örneğinden
yola çıkılarak geliştirilmiş, ardından Top-K + eşik, batch embedding ve
float32 BLOB depolama ile genişletilmiştir.

## Bilinen sınırlar

- Retrieval brute-force: tüm vektörler belleğe alınır. ~10k chunk'a kadar sorunsuz;
  ötesinde `sqlite-vec` ya da FAISS gerekir.
- Yalnızca `.txt` / `.md`. PDF/DOCX için ayrı parser gerekir.
- Tek turlu Q&A; konuşma geçmişi tutulmuyor.
- `phi-3.5-mini` çok dilli değildir. Türkçe sorularda cevap kalitesi ve atıf
  biçimine uyum, İngilizce sorulara göre belirgin şekilde düşüktür. Cevap
  isabeti metriği bu farkı görünür kılar.
- Değerlendirme anahtar kelime eşleşmesine dayanır; anlamca doğru ama farklı
  kelimelerle yazılmış bir cevap MISS sayılabilir. Anlamsal değerlendirme için
  ikinci bir model gerekir, bu programın kapsamı dışındadır.
- Reddetme mekanizması pratikte tek katmanlıdır: sistem prompt'undaki reddetme
  talimatı `phi-3.5-mini` tarafından Türkçe bağlamda uygulanmamaktadır. Koruma
  yalnızca `MIN_SCORE` eşiğinden gelir.
- Sözcüksel olarak korpusa yakın ama cevabı korpusta olmayan sorular kosinüs
  benzerliğiyle ayrılamaz. Bu tür sorular için ikinci bir doğrulama adımı gerekir.
