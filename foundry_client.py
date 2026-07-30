"""
Foundry Local SDK sarmalayicisi.

FoundryLocalManager.initialize() bir Singleton yapidir. Birden fazla modul
tarafindan ayri ayri cagirildiginda her calistirmada modellerin yeniden
yuklenmesine neden oluyordu. Bu modul tek bir giris noktasi sunarak
model instance'larini process yasamdongusu boyunca bellekte cache'ler.

Onceki versiyona gore uygulanan iyilestirmeler:
  - Belge ve sorgu vektorlestirmesi ayri fonksiyonlara bolundu. qwen3-embedding
    ailesi asimetrik kullanim icin egitilmistir; sorgu tarafinda talimat oneki
    beklenir, belge tarafinda beklenmez. Onceki surumde iki taraf da duz metin
    gonderildigi icin skorlar sistematik olarak dusuk cikiyordu.
  - Tek dev batch yerine EMBED_BATCH_SIZE'lik alt gruplar. Buyuk korpuslarda
    tek istek bellek tuketiyor ve zaman asimina yol aciyordu.
  - Sohbet cagrisindaki sinirsiz olmayan tek retry, bekleme sureli ve ust
    sinirli bir donguye cevrildi. Kalici hata artik sessizce yutulmuyor.
  - Embedding batch'leri de yeniden denemeli hale getirildi. Yerel runtime
    bellek baskisi altinda gecici "Operation was cancelled" hatasi
    dondurdugunde tek bir batch tum ingest kosumunu dusuruyordu; ust sinirli
    ve bekleme sureli dongu bu durumlarin cogunu telafi eder. Kalici hatada
    mesaj hangi batch'te dusuldugunu de bildirir.
"""
import time

import config

_initialized = False
_models: dict = {}
_clients: dict = {}


def _sdk():
    """
    SDK'yi cagri aninda ice aktarir.

    Modul seviyesinde import edilseydi, SDK kurulu olmayan bir ortamda
    chunk_text gibi saf fonksiyonlari test etmek imkansiz olurdu; import
    zinciri data_ingestion -> foundry_client -> SDK seklinde ilerliyor.
    Tembel import bu bagimliligi yalnizca gercekten model gerektiren
    cagrilarla sinirlar.
    """
    from foundry_local_sdk import Configuration, FoundryLocalManager
    from foundry_local_sdk.exception import FoundryLocalException
    return Configuration, FoundryLocalManager, FoundryLocalException


def get_manager():
    """SDK'yi tek seferlik baslatir ve Singleton manager instance'ini dondurur."""
    global _initialized
    Configuration, FoundryLocalManager, _ = _sdk()
    if not _initialized:
        cfg = Configuration(app_name=config.APP_NAME)
        FoundryLocalManager.initialize(cfg)
        _initialized = True
    return FoundryLocalManager.instance


def _progress(alias):
    def cb(p):
        print(f"\r   {alias} indiriliyor: {p:.1f}%", end="", flush=True)
    return cb


def load_model(alias: str):
    """Modeli indirir (cache'de yoksa) ve yukler. Ayni alias tekrar yuklenmez."""
    if alias in _models:
        return _models[alias]

    manager = get_manager()
    model = manager.catalog.get_model(alias)

    if not getattr(model, "is_cached", False):
        model.download(_progress(alias))
        print()
    if not getattr(model, "is_loaded", False):
        model.load()

    _models[alias] = model
    return model


def get_embedding_client():
    if "embed" not in _clients:
        model = load_model(config.EMBED_MODEL_ALIAS)
        _clients["embed"] = model.get_embedding_client()
    return _clients["embed"]


def get_chat_client():
    if "chat" not in _clients:
        model = load_model(config.CHAT_MODEL_ALIAS)
        client = model.get_chat_client()
        # Uzun uretimler CPU'da hem gecikmeyi artirir hem de native runtime'da
        # "Operation was cancelled" hatasina yol acabilir; token siniri bunu onler.
        client.settings.max_tokens = config.MAX_ANSWER_TOKENS
        client.settings.temperature = config.TEMPERATURE
        _clients["chat"] = client
    return _clients["chat"]


# --- Embedding ---------------------------------------------------------------

def _embed_raw(texts: list[str]) -> list[list[float]]:
    """
    Metinleri hicbir donusum uygulamadan vektorlestirir.

    generate_embeddings API'si batch destekledigi icin chunk basina ayri istek
    gonderilmez. Ancak tek dev batch de gonderilmez: EMBED_BATCH_SIZE'lik
    gruplara bolunur, cunku buyuk istekler bellek tuketir ve yerel runtime'da
    zaman asimina yol acar.

    Her batch sohbet cagrisiyla ayni desende yeniden denenir. Bellek baskisi
    altinda runtime gecici olarak "Operation was cancelled" dondurur; retry
    olmadan bu tek hata tum ingest kosumunu dusurur ve tablo yarim kalir.
    """
    if not texts:
        return []

    client = get_embedding_client()
    _, _, FoundryLocalException = _sdk()
    vectors: list[list[float]] = []
    step = max(config.EMBED_BATCH_SIZE, 1)

    for start in range(0, len(texts), step):
        batch = texts[start:start + step]
        last_error = None

        for attempt in range(1, config.EMBED_MAX_ATTEMPTS + 1):
            try:
                response = client.generate_embeddings(batch)
                vectors.extend(item.embedding for item in response.data)
                break
            except FoundryLocalException as exc:
                last_error = exc
                if attempt < config.EMBED_MAX_ATTEMPTS:
                    time.sleep(config.EMBED_RETRY_DELAY)
        else:
            raise RuntimeError(
                f"Embedding cagrisi {config.EMBED_MAX_ATTEMPTS} denemede basarisiz "
                f"({start} indeksinden baslayan {len(batch)} elemanlik batch): "
                f"{last_error}"
            )

    if len(vectors) != len(texts):
        raise RuntimeError(
            f"Embedding sayisi girdi sayisiyla uyusmuyor: {len(vectors)} != {len(texts)}"
        )
    return vectors


def embed_documents(texts: list[str]) -> list[list[float]]:
    """Belge chunk'larini vektorlestirir. Belge tarafinda onek KULLANILMAZ."""
    return _embed_raw(texts)


def embed_query(text: str, use_prefix: bool | None = None) -> list[float]:
    """
    Sorguyu vektorlestirir. Talimat oneki varsayilan olarak eklenir.

    use_prefix parametresi ablasyon kosumu icindir: evaluate.py --no-prefix ile
    onek kapatilip skorlardaki fark olculur.
    """
    if use_prefix is None:
        use_prefix = config.USE_QUERY_PREFIX
    payload = f"{config.EMBED_QUERY_PREFIX}{text}" if use_prefix else text
    return _embed_raw([payload])[0]


# --- Chat --------------------------------------------------------------------

def _extract_text(response) -> str:
    """
    complete_chat() donus degerini duz metne cevirir.

    SDK surumleri arasinda yanit yapisinda farkliliklar gorulebilecegi icin
    savunmaci (defensive) bir yaklasimla uygulanmistir.
    """
    choices = getattr(response, "choices", None)
    if choices:
        message = getattr(choices[0], "message", None)
        if message is not None and getattr(message, "content", None) is not None:
            return message.content
    if isinstance(response, dict) and "choices" in response:
        return response["choices"][0]["message"]["content"]
    if getattr(response, "content", None) is not None:
        return response.content
    return str(response)


def chat(messages: list[dict]) -> str:
    """
    Native chat completions API.

    Not: Native client'ta ``chat.completions.create()`` metodu bulunmaz; bu
    metot OpenAI uyumlu REST sunucusuna aittir. Native SDK'da dogru cagrim
    ``complete_chat()`` seklindedir. ``create()`` kullanildiginda her istekte
    gereksiz bir AttributeError olusur ve fallback dalina dusulur.

    Native runtime bellek baskisi altinda gecici "Operation was cancelled"
    hatasi dondurebilir. Kisa beklemeli sinirli sayida yeniden deneme bu
    durumlarin cogunu telafi eder; son denemede hata cagirana yukseltilir
    cunku kalici bir sorunu gizlemek hata ayiklamayi imkansizlastirir.
    """
    client = get_chat_client()
    _, _, FoundryLocalException = _sdk()
    last_error = None

    for attempt in range(1, config.CHAT_MAX_ATTEMPTS + 1):
        try:
            response = client.complete_chat(messages)
            return _extract_text(response).strip()
        except FoundryLocalException as exc:
            last_error = exc
            if attempt < config.CHAT_MAX_ATTEMPTS:
                time.sleep(config.CHAT_RETRY_DELAY)

    raise RuntimeError(
        f"Sohbet cagrisi {config.CHAT_MAX_ATTEMPTS} denemede basarisiz: {last_error}"
    )
