"""
RAG cekirdegi: retrieval + augmentation + generation.

Onceki versiyona gore uygulanan iyilestirmeler:
  - Hardcoded soru yerine parametrik answer_query(question) fonksiyonu
  - Top-1 yerine Top-K retrieval (tek chunk cogu soruya yeterli bilgi icermez)
  - MIN_SCORE esigi: alakasiz chunk'lar baglama dahil edilmez, reddetme mumkun olur
  - Saf Python dongusu yerine tek numpy matris carpimi ile benzerlik hesabi
  - Vektorler L2-normalize edilmis durumda (norm = 1.0); bu kosulda
    cosine similarity = dot product oldugu icin tekrarlanan norm hesabi atlanmistir
  - Kaynak adi takibi ile modelin atif uretebilmesi saglanmistir

Bu surumde giderilen hatalar:
  1. build_prompt icinde ilk baglam blogu MAX_CONTEXT_CHARS'i asarsa dongu
     hemen kiriliyor ve baglam BOS kaliyordu; model bagsamsiz cagriliyor ama
     sonuc yine grounded=True olarak raporlaniyordu. Artik en az bir pasaj
     her zaman (gerekirse kirpilarak) baglama giriyor.
  2. Bos veya asiri uzun soru dogrudan embedding cagrisina gidiyordu. Artik
     girdi dogrulamasi retrieval oncesinde yapiliyor.
  3. Indeks modul seviyesinde cache'leniyor ama gecersiz kilinamiyordu; ayni
     surecte ingest yapilirsa bayat indeks kullaniliyordu. reload_index()
     eklendi.
  4. Farkli boyutta embedding barindiran tabloda np.vstack anlasilmaz bir
     hata uretiyordu; artik acik mesajla durduruluyor.
"""
from dataclasses import dataclass

import numpy as np

import config
import foundry_client
from setup_database import connect, distinct_dims, from_blob


@dataclass
class Hit:
    source: str
    chunk_index: int
    text: str
    score: float


_cache: dict = {}


def reload_index() -> None:
    """Bellekteki indeksi gecersiz kilar. Ingest sonrasi ayni surecte cagrilmali."""
    _cache.clear()


def _load_index():
    """Tum vektorleri tek matris olarak bellege alir (kucuk veri seti icin uygundur)."""
    if "matrix" in _cache:
        return _cache["matrix"], _cache["rows"]

    conn = connect()
    try:
        dims = distinct_dims(conn)
        if len(dims) > 1:
            raise RuntimeError(
                f"Veritabaninda birden fazla embedding boyutu var: {dims}. "
                f"`python data_ingestion.py --reset` calistirin."
            )
        rows = conn.execute(
            "SELECT source, chunk_index, text_chunk, embedding FROM documents "
            "ORDER BY source, chunk_index"
        ).fetchall()
    finally:
        conn.close()

    if not rows:
        raise RuntimeError(
            "Veritabani bos. Once `python data_ingestion.py` calistir."
        )

    matrix = np.vstack([from_blob(r["embedding"]) for r in rows])
    # Guvenlik icin L2 normalizasyonu uygulanir; zaten normalize ise etki yok.
    norms = np.linalg.norm(matrix, axis=1, keepdims=True)
    matrix = matrix / np.clip(norms, 1e-12, None)

    _cache["matrix"] = matrix
    _cache["rows"] = rows
    return matrix, rows


def index_size() -> int:
    """Indeksteki toplam chunk sayisi. Retrieval yogunlugu raporlamasi icin."""
    _, rows = _load_index()
    return len(rows)


def normalize_question(question: str) -> str:
    """
    Girdiyi retrieval oncesinde dogrular.

    Bos girdi anlamsiz bir vektor uretir ve rastgele bir chunk esigi gecebilir.
    Asiri uzun girdi ise embedding cagrisini sisirir ve sorunun asil konusu
    gurultu icinde kaybolur.
    """
    cleaned = " ".join(question.split())
    if not cleaned:
        raise ValueError("Soru bos olamaz.")
    if len(cleaned) > config.MAX_QUESTION_CHARS:
        raise ValueError(
            f"Soru cok uzun ({len(cleaned)} karakter). "
            f"Sinir: {config.MAX_QUESTION_CHARS}."
        )
    return cleaned


def get_top_chunks(question: str, top_k: int | None = None,
                   min_score: float | None = None,
                   use_prefix: bool | None = None) -> list[Hit]:
    """
    Soruya en yakin K chunk'i dondurur; esik altindaki sonuclar elenir.

    Varsayilanlar None birakilip fonksiyon icinde cozulur. Imzada dogrudan
    config.TOP_K yazilsaydi deger fonksiyon TANIMLANIRKEN baglanirdi ve
    calisma aninda config uzerinde yapilan degisiklikler (esik taramasi,
    ablasyon) sessizce yok sayilirdi.
    """
    top_k = config.TOP_K if top_k is None else top_k
    min_score = config.MIN_SCORE if min_score is None else min_score
    matrix, rows = _load_index()

    raw = foundry_client.embed_query(question, use_prefix=use_prefix)
    query_vector = np.asarray(raw, dtype=np.float32)
    query_vector /= max(float(np.linalg.norm(query_vector)), 1e-12)

    scores = matrix @ query_vector  # cosine similarity
    order = np.argsort(-scores)[:top_k]

    hits = []
    for i in order:
        score = float(scores[i])
        if score < min_score:
            continue
        row = rows[i]
        hits.append(Hit(row["source"], row["chunk_index"], row["text_chunk"], score))
    return hits


def build_prompt(question: str, hits: list[Hit]) -> list[dict]:
    """
    Numaralandirilmis baglam parcalari ve soruyu iceren prompt olusturur.

    Pasajlar skora gore azalan sirada yerlestirilir; modeller baglamin basindaki
    bilgiyi ortasindakinden daha iyi kullanir. Toplam uzunluk MAX_CONTEXT_CHARS
    ile sinirlidir, ancak en az bir pasaj her durumda baglama girer.
    """
    parts, used = [], 0
    for i, hit in enumerate(hits, start=1):
        block = f"[{i}] ({hit.source}) {hit.text}"
        if used + len(block) > config.MAX_CONTEXT_CHARS:
            if not parts:
                # Tek bir pasaj bile sinira sigmiyorsa bos baglam gondermek yerine kirp.
                parts.append(block[:config.MAX_CONTEXT_CHARS])
            break
        parts.append(block)
        used += len(block)

    context = "\n\n".join(parts)
    user_content = (
        f"Context passages:\n{context}\n\n"
        f"Question: {question}\n\n"
        f"Answer using only the passages above."
    )
    return [
        {"role": "system", "content": config.SYSTEM_PROMPT},
        {"role": "user", "content": user_content},
    ]


def answer_query(question: str, verbose: bool = False,
                 use_prefix: bool | None = None,
                 top_k: int | None = None,
                 min_score: float | None = None) -> dict:
    """
    Uctan uca RAG pipeline.

    Doner: {"answer", "hits", "grounded", "cited", "top_score"}
      grounded=False -> hicbir chunk esigi gecmedigi icin model cagrilmamistir.
      cited          -> cevap [Kaynak: ...] blogu iceriyor mu (prompt uyumu).
    """
    question = normalize_question(question)
    hits = get_top_chunks(question, top_k=top_k, min_score=min_score,
                          use_prefix=use_prefix)
    top_score = hits[0].score if hits else 0.0

    if not hits:
        return {"answer": config.NO_ANSWER_TEXT, "hits": [],
                "grounded": False, "cited": False, "top_score": top_score}

    if verbose:
        for i, hit in enumerate(hits, start=1):
            preview = hit.text[:70].replace("\n", " ")
            print(f"   [{i}] {hit.source}#{hit.chunk_index} "
                  f"skor={hit.score:.3f} | {preview}...")

    answer = foundry_client.chat(build_prompt(question, hits))
    return {"answer": answer, "hits": hits, "grounded": True,
            "cited": bool(config.CITATION_PATTERN.search(answer)),
            "top_score": top_score}


if __name__ == "__main__":
    result = answer_query("What is the Model Context Protocol (MCP)?", verbose=True)
    print("\n" + result["answer"])
