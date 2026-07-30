# Ders Notu 02 — Embedding ve Vektör Arama

## Embedding nedir

Embedding, bir metni sabit boyutlu bir sayı dizisine çeviren fonksiyondur.
Bu projede kullanılan `qwen3-embedding-0.6b` modeli her metni **1024 boyutlu**
bir vektöre dönüştürür. Metnin uzunluğu ne olursa olsun çıktı boyutu değişmez.

Kritik özellik şudur: anlamca yakın metinler vektör uzayında birbirine yakın
noktalara düşer. "Kedi mırlıyor" ile "Kedinin çıkardığı ses" cümleleri farklı
kelimeler içerse de vektörleri birbirine yakındır. Anahtar kelime aramasının
yakalayamadığı şey budur.

## Kosinüs benzerliği

İki vektör arasındaki benzerlik kosinüs benzerliğiyle ölçülür:

```
similarity(a, b) = (a · b) / (||a|| * ||b||)
```

Değer -1 ile 1 arasındadır; 1 tam aynı yön, 0 ilgisiz, -1 zıt anlamdır.
Pratikte metin embedding'lerinde negatif değer nadiren görülür; ilgisiz
metinler genellikle 0.1 - 0.3 bandındadır.

## Neden norm hesabı atlanabilir

`qwen3-embedding-0.6b` vektörleri zaten L2-normalize edilmiş olarak döndürür,
yani her vektörün uzunluğu 1.0'dır. Payda `1 * 1 = 1` olduğu için kosinüs
benzerliği doğrudan nokta çarpımına eşitlenir. Bu, her karşılaştırmada norm
hesaplama maliyetini ortadan kaldırır.

Bu projede yine de bir güvenlik normalizasyonu uygulanır. Sebep basittir:
model sürümü değişirse veya farklı bir embedding modeline geçilirse normalize
olmayan vektörler gelebilir ve skorlar sessizce bozulur. Zaten normalize olan
vektörlerde bu işlem hiçbir şeyi değiştirmez, maliyeti de indeks yüklenirken
bir kez ödenir.

## Asimetrik embedding: sorgu ve belge farkı

Qwen3 embedding ailesi **asimetrik** kullanım için eğitilmiştir. Belgeler düz
metin olarak vektörleştirilir, ancak sorgular bir talimat öneki ile
verilmelidir:

```
Instruct: Given a search query, retrieve relevant passages that answer the query
Query: {kullanicinin sorusu}
```

Bu önek olmadan sorgu ve belge vektörleri farklı dağılımlardan gelir ve
benzerlik skorları sistematik olarak düşer. Bu projede önek `config.py`
içindeki `EMBED_QUERY_PREFIX` sabitiyle tanımlanmıştır ve
`--no-prefix` bayrağıyla kapatılıp etkisi ölçülebilir.

## Toplu (batch) vektörleştirme

Chunk başına ayrı bir istek göndermek yerine `generate_embeddings` API'si ile
toplu çağrı yapılır. Her istek model yükleme, tokenizasyon kurulumu ve
çıkarım kuyruğu gibi sabit bir maliyet taşır; batch bu maliyeti tek seferde
öder. Ancak batch boyutu sınırsız değildir — çok büyük batch'ler bellek
tüketir ve zaman aşımına yol açar. Bu projede `EMBED_BATCH_SIZE` sabiti ile
64'lük gruplar halinde gönderilir.

## Brute-force aramanın sınırı

Bu projede tüm vektörler tek bir NumPy matrisine alınır ve sorgu vektörüyle
tek matris çarpımı yapılır. 1024 boyutta 10.000 chunk için matris yaklaşık
40 MB tutar ve çarpım milisaniyeler sürer. Bu ölçeğin ötesinde yaklaşık en
yakın komşu (ANN) indeksleri gerekir: `sqlite-vec`, FAISS veya HNSW.
