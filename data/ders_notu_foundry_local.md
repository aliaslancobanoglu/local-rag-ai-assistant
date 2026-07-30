# Ders Notu 05 — Microsoft Foundry Local

## Ne işe yarar

Foundry Local, dil modellerini tamamen cihaz üzerinde çalıştıran bir çalışma
zamanı ve SDK'dır. Bulut hesabı, API anahtarı veya ayrılmış GPU gerektirmez.
Model kataloğundan seçilen model bir kez indirilir, sonrasında tüm çıkarım
çevrimdışı yapılır. Bu projenin "sıfır ağ çağrısı" hedefi buna dayanır.

## Bu projede kullanılan modeller

| Rol | Model alias | Not |
| --- | --- | --- |
| Üretim (generation) | `phi-3.5-mini` | ~3.8B parametre, CPU'da makul hızda |
| Vektörleştirme | `qwen3-embedding-0.6b` | 1024 boyutlu çıktı, L2-normalize |

İki model birlikte yaklaşık 2-3 GB disk alanı kaplar. İlk çalıştırmada indirme
için internet gerekir; sonrasında bağlantı kesilebilir.

## Singleton yönetici

`FoundryLocalManager.initialize()` süreç başına bir kez çağrılmalıdır. Bu
projenin ilk versiyonunda her modül yöneticiyi ayrı ayrı başlatıyordu ve
modeller her çalıştırmada yeniden yükleniyordu. `foundry_client.py` modülü tek
giriş noktası sunarak model nesnelerini süreç yaşam döngüsü boyunca bellekte
tutar. Bu değişiklik ilk sorgu dışındaki gecikmeleri belirgin şekilde düşürür.

## complete_chat ve chat.completions.create farkı

Yerel (native) SDK istemcisi OpenAI arayüzünü **taşımaz**.
`chat.completions.create()` çağrısı OpenAI uyumlu REST sunucusuna aittir ve
yerel istemcide `AttributeError` üretir. Yerel yolda doğru çağrı
`complete_chat()` şeklindedir. Bu ayrımı bilmemek, her istekte gereksiz bir
istisna oluşup yedek (fallback) dala düşülmesine yol açar.

## Donanım hızlandırma varyantı

Windows üzerinde donanım hızlandırma için `foundry-local-sdk` yerine
`foundry-local-sdk-winml` paketi kurulur. **İki varyant aynı sanal ortama
birlikte kurulmamalıdır**; modül adları çakışır ve içe aktarma sırası
belirsizleşir. Varyant değiştirilecekse önce mevcut paket kaldırılmalıdır.

## Geçici hatalar

Yerel çalışma zamanı yoğun bellek kullanımı altında ara sıra geçici
`FoundryLocalException` üretir; en sık görüleni "Operation was cancelled"
mesajıdır. Bu projede sohbet çağrısı kısa bir bekleme ile en fazla iki kez
yeniden denenir. Üçüncü denemede hata çağırana yükseltilir, çünkü kalıcı bir
sorunu sessizce gizlemek hata ayıklamayı imkânsızlaştırır.
