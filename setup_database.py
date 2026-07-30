"""
SQLite semasi ve yardimci fonksiyonlar.

Onceki versiyonda tespit edilen sorunlar ve uygulanan duzeltmeler:
  1. Embedding sutunu BLOB olarak tanimlanmis ancak icerik JSON string olarak
     saklaniyordu. SQLite dinamik tipli oldugu icin hata uretmemistir; ancak
     satir basina ~22 KB yer tuketiliyordu. float32 blob formatina gecisle
     ayni veri ~4 KB'a dusurulmus ve JSON deserialization maliyeti ortadan
     kaldirilmistir.
  2. UNIQUE kisiti bulunmuyordu; tekrarlanan calistirmalarda birebir kopya
     satirlar olusuyordu. content_hash UNIQUE kisiti ile bu durum engellenmistir.
  3. SCHEMA_VERSION sabiti PRAGMA user_version alanina yaziliyor ama hicbir
     yerde okunmuyordu; goc karari yalnizca kolon kumesi karsilastirmasina
     dayaniyordu. Artik surum alani da okunuyor ve iki kontrol birlikte
     calisiyor (surum eskiyse veya kolonlar farkliysa tablo yeniden kurulur).
  4. Farkli boyutta embedding barindiran bir tablo, sorgu asamasinda numpy
     tarafinda anlasilmaz bir hata uretiyordu. distinct_dims() ile bu durum
     kaynaginda tespit edilebilir hale getirilmistir.
"""
import hashlib
import sqlite3

import numpy as np

import config

SCHEMA_VERSION = 3

SCHEMA = """
CREATE TABLE IF NOT EXISTS documents (
    id           INTEGER PRIMARY KEY AUTOINCREMENT,
    source       TEXT    NOT NULL,
    chunk_index  INTEGER NOT NULL,
    text_chunk   TEXT    NOT NULL,
    embedding    BLOB    NOT NULL,
    dim          INTEGER NOT NULL,
    content_hash TEXT    NOT NULL UNIQUE,
    created_at   TEXT    NOT NULL DEFAULT (datetime('now'))
);
CREATE INDEX IF NOT EXISTS idx_documents_source ON documents(source);
"""

EXPECTED_COLUMNS = {
    "id", "source", "chunk_index", "text_chunk",
    "embedding", "dim", "content_hash", "created_at",
}


def connect() -> sqlite3.Connection:
    conn = sqlite3.connect(config.DB_PATH)
    conn.row_factory = sqlite3.Row
    return conn


def content_hash(source: str, chunk_index: int, text: str) -> str:
    raw = f"{source}::{chunk_index}::{text}".encode("utf-8")
    return hashlib.sha256(raw).hexdigest()


def to_blob(vector) -> bytes:
    """Vektoru kompakt float32 blob'a cevirir."""
    return np.asarray(vector, dtype=np.float32).tobytes()


def from_blob(blob: bytes) -> np.ndarray:
    return np.frombuffer(blob, dtype=np.float32)


def _current_columns(conn) -> set:
    rows = conn.execute("PRAGMA table_info(documents)").fetchall()
    return {r["name"] for r in rows}


def _user_version(conn) -> int:
    return conn.execute("PRAGMA user_version").fetchone()[0]


def distinct_dims(conn) -> list[int]:
    """Tablodaki farkli embedding boyutlarini dondurur. Saglikli durumda tek eleman."""
    return [r["dim"] for r in conn.execute("SELECT DISTINCT dim FROM documents")]


def delete_source(conn, source: str) -> int:
    """Bir kaynagin tum chunk'larini siler; belge guncellendiginde oksuz satir kalmasin diye."""
    cursor = conn.execute("DELETE FROM documents WHERE source = ?", (source,))
    return cursor.rowcount


def setup_database(reset: bool = False) -> None:
    conn = connect()
    try:
        table_exists = conn.execute(
            "SELECT name FROM sqlite_master WHERE type='table' AND name='documents'"
        ).fetchone() is not None

        if table_exists:
            cols = _current_columns(conn)
            version = _user_version(conn)
            outdated = version < SCHEMA_VERSION
            mismatched = cols != EXPECTED_COLUMNS

            if reset or outdated or mismatched:
                if not reset:
                    reason = "sema surumu eski" if outdated else "kolon kumesi farkli"
                    print(f"Goc gerekli ({reason}) -> tablo yeniden olusturuluyor.")
                    print("(Belgelerin yeniden ingest edilmesi gereklidir.)")
                conn.execute("DROP TABLE documents")
                conn.commit()

        conn.executescript(SCHEMA)
        conn.execute(f"PRAGMA user_version = {SCHEMA_VERSION}")
        conn.commit()

        count = conn.execute("SELECT COUNT(*) AS c FROM documents").fetchone()["c"]
        print(f"Hazir: {config.DB_PATH.name} | 'documents' tablosu "
              f"| sema v{SCHEMA_VERSION} | {count} kayit")
    finally:
        conn.close()


if __name__ == "__main__":
    import sys
    setup_database(reset="--reset" in sys.argv)
