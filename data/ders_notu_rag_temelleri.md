# Ders Notu 01 — RAG Temelleri ve Program Tasarım Kararları

## RAG neden gerekli

Bir dil modeli yalnızca eğitim verisinde gördüğü bilgiyi hatırlar. Kurum içi
belgeler, ders notları veya eğitim kesim tarihinden sonraki olaylar modelin
parametrelerinde bulunmaz. Model bu durumda ya "bilmiyorum" der ya da —
çok daha sık olarak — makul görünen ama yanlış bir cevap uydurur. Buna
halüsinasyon denir.

Retrieval-Augmented Generation (RAG) bu boşluğu üç adımda kapatır:

1. **Retrieve (Getir):** Kullanıcının sorusuna anlamsal olarak en yakın belge
   parçaları yerel bir veri kümesinden bulunur.
2. **Augment (Zenginleştir):** Bulunan parçalar prompt'un içine bağlam olarak
   yerleştirilir.
3. **Generate (Üret):** Model cevabı yalnızca bu bağlamdan üretir.

Sonuç: cevap kaynağa dayanır, atıf verilebilir ve modelin bilmediği konuda
susması mümkün hale gelir.

## RAG ile basit bağlam enjeksiyonu farkı

Küçük bir metni doğrudan prompt'a yapıştırmak da bir tür bağlam enjeksiyonudur.
Fark ölçekte ortaya çıkar. 40 sayfalık bir belge kümesi hiçbir küçük modelin
bağlam penceresine sığmaz. RAG, her soru için o soruya *ilgili* olan küçük bir
alt kümeyi seçerek bağlam penceresini ekonomik kullanır.

## Bu programdaki tasarım kararları

Program boyunca aşağıdaki değerler varsayılan olarak kullanılır. Bu değerler
keyfi değildir; her biri `evaluate.py` ile ölçülerek seçilmiştir.

| Parametre | Değer | Gerekçe |
| --- | --- | --- |
| `CHUNK_SIZE` | 900 karakter | Yaklaşık 200-250 token; küçük modelin penceresini zorlamaz |
| `CHUNK_OVERLAP` | 150 karakter | Sınırda kalan cümlelerin kaybolmasını önler |
| `TOP_K` | 3 | Tek chunk çoğu soruya yetmez, 5 ve üzeri gürültü getirir |
| `MIN_SCORE` | 0.35 | Bu eşiğin altındaki chunk bağlama hiç girmez |
| `MAX_CONTEXT_CHARS` | 4000 | Üç chunk overlap ile birlikte bu sınırın altında kalır |

`MIN_SCORE` eşiği bu mimarinin en kritik parçasıdır. Eşik olmadan sistem her
zaman "en yakın" chunk'ı bulur — soru tamamen alakasız olsa bile. Model o
alakasız bağlamı görünce cevap uydurur. Eşik, sistemin "bilmiyorum" demesini
*mümkün kılan* tek mekanizmadır.

## İki katmanlı halüsinasyon koruması

Bu projede reddetme iki ayrı katmanda uygulanır:

- **Birinci katman (eşik):** Hiçbir chunk `MIN_SCORE` eşiğini geçemezse model
  hiç çağrılmaz, sabit reddetme metni döner. Bu yol yaklaşık yarım saniye
  sürer çünkü sadece bir embedding hesabı içerir.
- **İkinci katman (sistem prompt'u):** Eşik geçilse bile sistem prompt'u modele
  yalnızca verilen pasajları kullanmasını, bulamazsa sabit metni döndürmesini
  söyler.

Tek katman yeterli değildir. Eşik çok düşükse alakasız bağlam geçer; sistem
prompt'u tek başına ise küçük modellerde güvenilir şekilde uygulanmaz.
