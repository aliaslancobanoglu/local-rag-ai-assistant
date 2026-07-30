# Laboratuvar Bilgileri ve Kurallar

> **Not:** Bu belgedeki sayılar ve kurallar test amaçlı kurgulanmıştır; gerçek
> program verisi değildir. Kasten uydurulmuş olmaları bilinçlidir — dil modeli
> bu bilgileri ön-eğitimden bilemeyeceği için, doğru cevap verdiğinde bunun
> yalnızca retrieval'dan geldiği kesinleşir.

## Donanım

Laboratuvarda **24 adet** iş istasyonu bulunur. Her makinenin özellikleri:

- İşlemci: 8 çekirdek / 16 iş parçacığı
- Bellek: 32 GB RAM
- Disk: 512 GB NVMe SSD
- Ayrılmış ekran kartı **yoktur**; tüm çıkarım CPU üzerinde yapılır

Ölçüm sonuçları raporlanırken hangi donanımda alındığı mutlaka belirtilmelidir.
Kişisel dizüstü bilgisayarlarda alınan sayılar laboratuvar makineleriyle
karşılaştırılabilir değildir.

## Disk kotası

Her öğrenciye **20 GB** kullanıcı kotası tanımlıdır. Foundry Local model önbelleği
ortalama 2-3 GB tutar. Kota dolduğunda model indirmesi sessizce başarısız olur;
`df -h` veya Windows'ta disk yönetimi ile kontrol edin.

Model önbelleği varsayılan olarak kullanıcı dizini altında tutulur ve
takımlar arasında paylaşılmaz.

## Ağ

Laboratuvar ağı **08:00 - 18:00** arasında açıktır. Çevrimdışı çalışma testi
yapmak isteyenler ağ kablosunu fiziksel olarak çıkarabilir; kablosuz bağlantı
bu makinelerde etkin değildir.

## Yedekleme

Makineler her gece **02:00**'de sıfırlanır. Yerel diskte bırakılan hiçbir dosya
ertesi gün bulunmaz. Tüm çalışmanın gün sonunda uzak depoya gönderilmesi
zorunludur. Model önbelleği bu sıfırlamadan muaftır ve korunur.

## Depo kuralları

Her takım kendi Git deposunu açar. Depoya **kesinlikle konulmaması** gerekenler:

- Veritabanı dosyaları (`*.db`) — her kullanıcı kendi üretir
- Sanal ortam dizini (`.venv/`)
- Model önbelleği
- Kişisel yol veya kimlik bilgisi içeren yerel editör ayarları

Depoya **mutlaka konulması** gerekenler:

- Tüm kaynak kod dosyaları
- `requirements.txt`
- `data/` klasörü ve içindeki örnek belgeler — ölçümlerin yeniden
  üretilebilmesi bunun tek koşuludur
- README ve değerlendirme raporu

## Destek saatleri

Asistan destek saatleri Salı ve Perşembe **14:00 - 16:00** arasındadır.
Bu saatler dışında sorular takım kanalından iletilir; yanıt süresi bir iş
günüdür.
