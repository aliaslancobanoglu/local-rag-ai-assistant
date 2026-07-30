# Ders Notu 03 — SQLite ile Yerel Vektör Depolama

## Neden SQLite

SQLite sunucusuz, tek dosyalı bir SQL veritabanıdır. Bu proje için üç nedenle
seçilmiştir: kurulum gerektirmez (Python'un standart kütüphanesinde gelir),
tüm veri tek bir `.db` dosyasında taşınabilir, ve çevrimdışı çalışma
hedefiyle tam uyumludur.

## Şema

```sql
CREATE TABLE documents (
    id           INTEGER PRIMARY KEY AUTOINCREMENT,
    source       TEXT    NOT NULL,
    chunk_index  INTEGER NOT NULL,
    text_chunk   TEXT    NOT NULL,
    embedding    BLOB    NOT NULL,
    dim          INTEGER NOT NULL,
    content_hash TEXT    NOT NULL UNIQUE,
    created_at   TEXT    NOT NULL DEFAULT (datetime('now'))
);
```

`source` ve `chunk_index` birlikte chunk'ın hangi belgenin kaçıncı parçası
olduğunu belirtir; atıf üretimi buna dayanır.

## float32 BLOB, JSON değil

Embedding'i JSON metni olarak saklamak ilk bakışta kolaydır ama pahalıdır.
1024 boyutlu bir vektör JSON'da yaklaşık **22 KB** yer tutar çünkü her sayı
ondalık metin olarak yazılır. Aynı vektör float32 ikili formatta
`1024 * 4 = 4096 bayt`, yani yaklaşık **4 KB**'dır. Beş kat tasarruf.

Asıl kazanç okuma tarafındadır. JSON her sorguda `json.loads` ile ayrıştırılmak
zorundadır. float32 blob ise `numpy.frombuffer` ile **sıfır kopya** okunur —
bellek kopyalanmaz, sadece mevcut bayt dizisi üzerine bir görünüm açılır.

SQLite dinamik tipli olduğu için sütun BLOB tanımlanmış olsa bile metin
yazıldığında hata vermez. Bu, ilk versiyonda fark edilmeyen sessiz bir
performans kaybına yol açmıştır.

## content_hash ve idempotent ingest

`content_hash`, `source::chunk_index::text` üçlüsünün SHA-256 özetidir ve
UNIQUE kısıtı taşır. `INSERT OR IGNORE` ile birlikte kullanıldığında ingest
betiği kaç kez çalıştırılırsa çalıştırılsın kopya kayıt oluşmaz. Buna
**idempotent** işlem denir.

Bu tasarımın bilinen bir sınırı vardır: bir belge düzenlenirse eski chunk'lar
veritabanında öksüz kalır, çünkü hash değişen metin için yeni bir satır
üretir ama eskisini silmez. Bu projede çözüm, ingest sırasında o kaynağa ait
eski satırların silinmesidir (`--refresh` davranışı); tam sıfırlama için
`--reset` kullanılır.

## Şema sürümü ve göç

`PRAGMA user_version` SQLite'ın her veritabanı dosyasında tuttuğu bir tamsayı
alanıdır. Bu projede `SCHEMA_VERSION` sabiti buraya yazılır ve açılışta
okunur. Dosyadaki sürüm koddaki sürümden küçükse tablo yeniden oluşturulur ve
kullanıcı yeniden ingest gerektiği konusunda uyarılır. Ek güvenlik olarak
kolon kümesi de karşılaştırılır; elle değiştirilmiş şemalar bu şekilde
yakalanır.
