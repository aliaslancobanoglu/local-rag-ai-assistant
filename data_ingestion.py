"""
Belge alimi: data/ altindaki dosyalar okunur -> chunk'lanir -> vektorlestirilir -> SQLite'a yazilir.

Onceki versiyona gore uygulanan iyilestirmeler:
  - Tek dosya yerine data/ klasorundeki tum desteklenen uzantilarin taranmasi
  - Bos satira gore kaba bolme yerine ortusmeli (overlap) chunking stratejisi
  - Chunk basina tekil istek yerine EMBED_BATCH_SIZE'lik gruplar halinde cagri
  - content_hash + INSERT OR IGNORE ile tekrarlanan calistirmalarda kopya onleme
  - Vektor depolamada JSON yerine float32 blob formati

Bu surumde giderilen hatalar:
  1. Overlap iki ayri noktada uygulaniyordu. Uzun paragraflar zaten ortusmeli
     bolunuyor, ardindan fonksiyonun sonundaki dongu ayni chunk'lara bir kez
     daha kuyruk ekliyordu. Sonuc: metin tekrari ve CHUNK_SIZE sinirinin
     asilmasi. Artik bolme ortusmesiz yapiliyor, overlap tek noktada ekleniyor
     ve chunk uzunlugu CHUNK_SIZE'i asamiyor.
  2. data/ icinde yalnizca bos dosyalar varsa records listesi bos kaliyor,
     ardindan vectors[0] erisimi IndexError uretiyordu.
  3. Boyut uyusmazliginda yalnizca uyari basiliyordu; hatali satirlar tabloya
     yazilip sorgu asamasinda numpy tarafinda anlasilmaz bir hata uretiyordu.
     Artik ingest asamasinda durduruluyor.
  4. Bir belge duzenlendiginde eski chunk'lari tabloda oksuz kaliyordu. Artik
     kaynak bazinda degisiklik tespiti yapiliyor: hash kumesi degisen belgenin
     eski satirlari silinip yeniden yaziliyor, degismeyen belge hic
     vektorlestirilmiyor.
"""
import sys

import config
import foundry_client
from setup_database import (connect, content_hash, delete_source,
                            distinct_dims, setup_database, to_blob)


def chunk_text(text: str, size: int = config.CHUNK_SIZE,
               overlap: int = config.CHUNK_OVERLAP) -> list[str]:
    """
    Once paragraflara boler, sonra paragraflari govde sinirina kadar paketler.
    Tek basina cok uzun paragraflar govde sinirinda parcalanir.

    Govde siniri `size - overlap` olarak alinir. Boylece son adimda onceki
    chunk'in kuyrugu eklendiginde toplam uzunluk `size` degerini asmaz.

    Overlap gerekliligi: Bir cumle chunk sinirinda kaldiginda, overlap olmadan
    bu bilgi her iki chunk'ta da eksik kalir ve retrieval asamasinda kacirilir.
    """
    if size <= 0:
        raise ValueError("CHUNK_SIZE pozitif olmali")
    overlap = max(0, min(overlap, size - 1))
    # Kuyruk ile govde arasina bir bosluk karakteri girdigi icin govde siniri
    # bir karakter daha dusuk alinir; aksi halde toplam uzunluk size + 1 olur.
    separator = 1 if overlap > 0 else 0
    body_size = max(size - overlap - separator, 1)

    paragraphs = [p.strip() for p in text.split("\n\n") if p.strip()]
    bodies: list[str] = []
    buffer = ""

    def flush():
        nonlocal buffer
        if buffer.strip():
            bodies.append(buffer.strip())
        buffer = ""

    for para in paragraphs:
        if len(para) > body_size:
            flush()
            for start in range(0, len(para), body_size):
                piece = para[start:start + body_size].strip()
                if piece:
                    bodies.append(piece)
            continue

        if len(buffer) + len(para) + 2 <= body_size:
            buffer = f"{buffer}\n\n{para}" if buffer else para
        else:
            flush()
            buffer = para

    flush()

    if overlap == 0 or len(bodies) < 2:
        return bodies

    # Overlap tek noktada uygulanir: her chunk, bir oncekinin son `overlap`
    # karakterini onune alir.
    chunks = [bodies[0]]
    for i in range(1, len(bodies)):
        tail = bodies[i - 1][-overlap:]
        chunks.append(f"{tail} {bodies[i]}".strip())
    return chunks


def collect_documents() -> list[tuple[str, str]]:
    """data/ altindaki desteklenen dosyalari (isim, icerik) olarak dondurur."""
    if not config.DOCS_DIR.exists():
        raise FileNotFoundError(f"Klasor yok: {config.DOCS_DIR}")

    docs = []
    for path in sorted(config.DOCS_DIR.iterdir()):
        if path.suffix.lower() in config.SUPPORTED_SUFFIXES:
            docs.append((path.name, path.read_text(encoding="utf-8")))
    return docs


def _plan(documents: list[tuple[str, str]]) -> dict[str, list[tuple[int, str, str]]]:
    """Her kaynak icin (chunk_index, metin, hash) uclulerini hazirlar."""
    plan: dict[str, list[tuple[int, str, str]]] = {}
    for source, text in documents:
        chunks = chunk_text(text)
        plan[source] = [
            (i, chunk, content_hash(source, i, chunk))
            for i, chunk in enumerate(chunks)
        ]
    return plan


def ingest_data(reset: bool = False) -> None:
    print("1. Veritabani hazirlaniyor...")
    setup_database(reset=reset)

    print("2. Belgeler okunuyor ve chunk'lara bolunuyor...")
    documents = collect_documents()
    if not documents:
        print(f"   Uyari: {config.DOCS_DIR} icinde .txt/.md dosyasi yok.")
        return

    plan = _plan(documents)
    plan = {s: rows for s, rows in plan.items() if rows}
    if not plan:
        print("   Uyari: dosyalar bulundu ama hepsi bos; islenecek chunk yok.")
        return

    for source, rows in plan.items():
        print(f"   - {source}: {len(rows)} chunk")

    conn = connect()
    try:
        # Kaynak bazinda degisiklik tespiti: hash kumesi ayni ise o belge
        # yeniden vektorlestirilmez.
        existing: dict[str, set[str]] = {}
        for row in conn.execute("SELECT source, content_hash FROM documents"):
            existing.setdefault(row["source"], set()).add(row["content_hash"])

        changed = [s for s, rows in plan.items()
                   if existing.get(s, set()) != {h for _, _, h in rows}]
        unchanged = [s for s in plan if s not in changed]
        orphans = [s for s in existing if s not in plan]

        for source in orphans:
            removed = delete_source(conn, source)
            print(f"   - {source}: data/ icinde yok, {removed} eski satir silindi")
        if orphans:
            conn.commit()

        if not changed:
            total = conn.execute("SELECT COUNT(*) AS c FROM documents").fetchone()["c"]
            print(f"\nDegisiklik yok, {len(unchanged)} belge atlandi. Toplam: {total}")
            return

        pending = [(s, i, text) for s in changed for i, text, _ in plan[s]]
        print(f"3. {len(pending)} chunk vektorlestiriliyor "
              f"({len(changed)} degisen belge, {len(unchanged)} atlandi)...")
        vectors = foundry_client.embed_documents([r[2] for r in pending])

        dim = len(vectors[0])
        if dim != config.EMBED_DIM:
            raise RuntimeError(
                f"Embedding boyutu beklenenden farkli: gelen {dim}, "
                f"config.EMBED_DIM {config.EMBED_DIM}. config guncellenmeli ve "
                f"tablo --reset ile yeniden doldurulmali."
            )

        print("4. SQLite'a yaziliyor...")
        inserted = 0
        for source in changed:
            delete_source(conn, source)

        hashes = {(s, i): h for s in changed for i, _, h in plan[s]}
        for (source, idx, text), vector in zip(pending, vectors):
            cursor = conn.execute(
                """INSERT OR IGNORE INTO documents
                   (source, chunk_index, text_chunk, embedding, dim, content_hash)
                   VALUES (?, ?, ?, ?, ?, ?)""",
                (source, idx, text, to_blob(vector), dim, hashes[(source, idx)]),
            )
            inserted += cursor.rowcount
        conn.commit()

        dims = distinct_dims(conn)
        if len(dims) > 1:
            raise RuntimeError(
                f"Tabloda birden fazla embedding boyutu var: {dims}. "
                f"`python data_ingestion.py --reset` ile sifirdan doldurun."
            )

        total = conn.execute("SELECT COUNT(*) AS c FROM documents").fetchone()["c"]
        sources = conn.execute(
            "SELECT COUNT(DISTINCT source) AS c FROM documents").fetchone()["c"]
    finally:
        conn.close()

    print(f"\nTamam. {inserted} kayit yazildi. "
          f"Toplam: {total} chunk / {sources} belge (boyut {dim}).")
    print(f"Retrieval yogunlugu: TOP_K={config.TOP_K} -> her sorguda korpusun "
          f"%{100 * config.TOP_K / max(total, 1):.1f}'i getiriliyor.")


if __name__ == "__main__":
    ingest_data(reset="--reset" in sys.argv)
