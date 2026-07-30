# Ders Notu 06 — Değerlendirme Metrikleri

## Neden üç ayrı metrik

Bir RAG sistemi iki bağımsız yerde bozulabilir: yanlış belge getirilir ya da
doğru belge getirilip yanlış cevap üretilir. Tek bir "doğru cevap oranı"
metriği bu ikisini ayırt edemez, dolayısıyla hangi bileşenin düzeltilmesi
gerektiğini söylemez. Bu projede üç metrik ayrı ayrı raporlanır.

### 1. Retrieval isabeti — hit@k

Beklenen anahtar kelime, getirilen K chunk'ın birleşik metninde geçiyor mu?
Yalnızca getirme aşamasını ölçer, modeli hiç ilgilendirmez.

**Kritik uyarı:** hit@k yalnızca korpus yeterince büyükse anlamlıdır. Toplam
chunk sayısı 10 iken `TOP_K = 3` seçmek, her sorguda korpusun %30'unu
getirmek demektir; bu koşulda rastgele seçim bile yüksek isabet üretir.
Metriğin bilgi taşıması için `TOP_K / toplam_chunk` oranının küçük olması
gerekir. Bu projede oran %10'un altında tutulmuştur.

### 2. Cevap isabeti — answer hit

Beklenen anahtar kelime modelin **ürettiği cevapta** geçiyor mu? Doğru bağlam
geldiği halde modelin onu kullanamadığı durumları yakalar. Retrieval isabeti
yüksek ama cevap isabeti düşükse sorun prompt'ta veya model kapasitesindedir.

### 3. Reddetme doğruluğu — refusal rate

Belgelerde bulunmayan sorularda sistem reddetti mi? Bu metrik için negatif
örneklerin **belgelere yakın ama içinde olmayan** sorular olması gerekir.
Korpustan çok uzak sorular (örneğin "Türkiye'nin başkenti neresi") kolay
vakalardır ve eşiğin gerçek ayrım gücünü ölçmez.

## Atıf uyumu

Sistem prompt'u atıf biçimini zorunlu kıldığı için, cevaplarda
`[Kaynak: ...]` bloğunun bulunma oranı da ölçülür. Bu, modelin talimat
takip etme yeteneğinin doğrudan göstergesidir.

## Gecikme raporlaması

Ortalama gecikme tek başına yanıltıcıdır çünkü eşik altında kalan sorular
modeli hiç çağırmaz ve ortalamayı aşağı çeker. Bu projede gecikme, ortanca
(p50) ve %90'lık dilim (p90) olarak, ayrıca üretim yapılan ve yapılmayan
sorgular ayrıştırılarak raporlanır.

## Ablasyon koşumu

Tek bir sonuç tablosu "iyi mi kötü mü" sorusuna cevap vermez. Anlamlı olan,
bir parametreyi değiştirip farkı ölçmektir. Bu projede desteklenen ablasyon:
sorgu talimat önekinin açık ve kapalı hali (`--no-prefix`). İki koşumun
ortalama en yüksek skoru karşılaştırılarak öneğin katkısı sayısallaştırılır.
