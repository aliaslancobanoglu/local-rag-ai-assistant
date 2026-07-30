"""
CLI giris noktasi.

Modelleri tek seferlik yukleyerek interaktif bir soru-cevap dongusu baslatir.

Onceki versiyona gore uygulanan iyilestirmeler:
  - warm_up yalnizca RuntimeError yakaliyordu; model indirme/yukleme sirasinda
    gelen SDK istisnalari kullaniciya ham traceback olarak yansiyordu.
  - Indeks bellekte cache'lendigi icin ayni oturumda yeni belge eklendiginde
    bayat kaliyordu; /reload komutu eklendi.
  - Aktif ayarlarin gorulebilmesi icin /config, komut listesi icin /help.
"""
import sys
import time

import config
import foundry_client
import rag_agent

BANNER = """
  Yerel RAG Asistani  (Foundry Local)
  Model: {chat} | Embedding: {embed}
  Komutlar icin /help, cikis icin /q
"""

HELP = """
  /help    bu listeyi gosterir
  /v       retrieval skorlarini acar/kapatir
  /config  aktif ayarlari ve korpus boyutunu gosterir
  /reload  indeksi bellekten atar (yeni ingest sonrasi)
  /q       cikis
"""


def warm_up() -> None:
    """Modelleri onceden yukleyerek ilk sorgu gecikmesini ortadan kaldirir."""
    print("Modeller yukleniyor (ilk calistirmada indirme surebilir)...")
    start = time.time()
    foundry_client.get_embedding_client()
    foundry_client.get_chat_client()
    size = rag_agent.index_size()
    print(f"Hazir ({time.time() - start:.1f} sn) | indekste {size} chunk.")


def show_config() -> None:
    try:
        size = rag_agent.index_size()
    except RuntimeError as exc:
        print(f"Indeks yuklenemedi: {exc}")
        return
    density = 100 * config.TOP_K / size if size else 0.0
    print(f"  korpus        : {size} chunk")
    print(f"  TOP_K         : {config.TOP_K} (korpusun %{density:.1f}'i)")
    print(f"  MIN_SCORE     : {config.MIN_SCORE}")
    print(f"  CHUNK_SIZE    : {config.CHUNK_SIZE} / overlap {config.CHUNK_OVERLAP}")
    print(f"  TEMPERATURE   : {config.TEMPERATURE}")
    print(f"  sorgu oneki   : {'acik' if config.USE_QUERY_PREFIX else 'kapali'}")


def main() -> None:
    print(BANNER.format(chat=config.CHAT_MODEL_ALIAS, embed=config.EMBED_MODEL_ALIAS))

    try:
        warm_up()
    except RuntimeError as exc:
        print(f"\nHata: {exc}")
        sys.exit(1)
    except Exception as exc:  # noqa: BLE001 - SDK istisnalari da anlasilir sekilde bassin
        print(f"\nModeller yuklenemedi: {exc}")
        print("Kurulum icin README'deki adimlari kontrol edin.")
        sys.exit(1)

    verbose = False

    while True:
        try:
            question = input("\nSoru> ").strip()
        except (EOFError, KeyboardInterrupt):
            print("\nGorusuruz.")
            break

        if not question:
            continue
        if question in ("/q", "/quit", "/exit"):
            print("Gorusuruz.")
            break
        if question == "/help":
            print(HELP)
            continue
        if question == "/config":
            show_config()
            continue
        if question == "/reload":
            rag_agent.reload_index()
            print(f"Indeks yeniden yuklendi: {rag_agent.index_size()} chunk.")
            continue
        if question == "/v":
            verbose = not verbose
            print(f"Kaynak gosterimi: {'acik' if verbose else 'kapali'}")
            continue

        start = time.time()
        try:
            result = rag_agent.answer_query(question, verbose=verbose)
        except ValueError as exc:
            print(f"Girdi hatasi: {exc}")
            continue
        except Exception as exc:  # noqa: BLE001
            print(f"Hata: {exc}")
            continue

        print(f"\n{result['answer']}")

        elapsed = time.time() - start
        if result["grounded"]:
            sources = sorted({h.source for h in result["hits"]})
            citation = "atif var" if result["cited"] else "atif yok"
            print(f"\n(Kaynak: {', '.join(sources)} | top_skor "
                  f"{result['top_score']:.3f} | {citation} | {elapsed:.1f} sn)")
        else:
            print(f"\n(Esik ustu chunk yok, model cagrilmadi | "
                  f"en yuksek skor {result['top_score']:.3f} | {elapsed:.1f} sn)")


if __name__ == "__main__":
    main()
