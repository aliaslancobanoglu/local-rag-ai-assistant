# Ders Notu 04 — Soru-Cevap İçin Prompt Mühendisliği

## Rol ayrımı

Chat completion API'si mesajları rollere ayırır. `system` rolü modelin
davranış kurallarını, `user` rolü ise o anki isteği taşır. Küçük modellerde
sistem mesajının kısa, emir kipinde ve tekrarsız olması gerekir; uzun sistem
mesajları bağlam penceresini tüketir ve talimatların bir kısmı yok sayılır.

## Bu projedeki sistem prompt'u

Sistem prompt'u dört şeyi zorunlu kılar:

1. Yalnızca kullanıcı mesajındaki numaralı pasajları kullan.
2. Dış bilgi kullanma, tahmin etme.
3. Bağlamda cevap yoksa **tam olarak** sabit reddetme metnini döndür.
4. Kullandığın pasajları `[Kaynak: 1, 3]` biçiminde cevabın sonunda belirt.

Dördüncü madde ölçülebilir bir çıktı üretir. Cevapta bu biçimde bir atıf
bloğu var mı sorusu düzenli ifadeyle (regex) kontrol edilebilir; bu, prompt
uyumunu sayısallaştırmanın en ucuz yoludur.

## Neden "tam olarak" sabit metin

Modelden serbest biçimde "bilmiyorum" demesini istemek değerlendirmeyi
zorlaştırır; model her seferinde farklı cümle kurar ve otomatik test hangi
cevabın reddetme olduğunu anlayamaz. Sabit bir metin (`NO_ANSWER_TEXT`)
belirlemek reddetme oranını doğrudan ölçülebilir hale getirir.

## Sıcaklık (temperature) seçimi

Bu projede `TEMPERATURE = 0.2` kullanılır. Düşük sıcaklık, olasılık dağılımını
sivrileştirir: model en olası tokeni seçmeye eğilim gösterir. Belgeye sadık ve
tekrarlanabilir cevaplar için istenen budur. Yüksek sıcaklık yaratıcı yazımda
işe yarar ama soru-cevapta uydurmayı artırır. Değerlendirme koşumlarının
karşılaştırılabilir olması için sıcaklığın sabit tutulması şarttır.

## Token sınırı

`MAX_ANSWER_TOKENS = 256` iki nedenle konulmuştur. Birincisi gecikme: CPU
üzerinde her token yaklaşık sabit süre alır, sınırsız üretim koşum süresini
öngörülemez yapar. İkincisi kararlılık: uzun üretimler yerel çalışma zamanında
zaman zaman "Operation was cancelled" hatası üretir. Token sınırı bu hatanın
görülme sıklığını belirgin şekilde düşürür.

## Bağlam sırası etkisi

Modeller bağlamın başındaki ve sonundaki bilgiyi ortasındakinden daha iyi
kullanır; buna "lost in the middle" denir. Bu projede pasajlar benzerlik
skoruna göre azalan sırada yerleştirilir, yani en alakalı pasaj her zaman
`[1]` numaralı ve en başta olur.
