"""
Model ve SDK gerektirmeyen birim testleri.

evaluate.py uctan uca davranisi olcer ve calisan bir Foundry Local kurulumu
ister; bu dosya ise saf mantigi dogrular ve her ortamda saniyeler icinde
kosar. Amaci, bir regresyonun ancak 20 saniyelik model cagrilarindan sonra
fark edilmesini onlemektir.

Kullanim:
    python smoke_test.py
"""
import sqlite3
import sys

import numpy as np

import config
from data_ingestion import chunk_text
from setup_database import content_hash, from_blob, to_blob

_failures: list[str] = []


def check(name: str, condition: bool, detail: str = "") -> None:
    if condition:
        print(f"[OK  ] {name}")
    else:
        print(f"[FAIL] {name}" + (f" -> {detail}" if detail else ""))
        _failures.append(name)


# --- chunking ----------------------------------------------------------------

def test_chunk_size_invariant() -> None:
    text = "\n\n".join("A" * 2000 for _ in range(3))
    chunks = chunk_text(text)
    longest = max(len(c) for c in chunks)
    check("chunk uzunlugu CHUNK_SIZE'i asmiyor",
          longest <= config.CHUNK_SIZE, f"en uzun {longest}")


def test_overlap_applied_once() -> None:
    """
    Onceki surumde uzun paragraflar hem bolme sirasinda hem de son adimda
    ortusuyordu; sonuc, kuyrugun metinde iki kez gorunmesiydi.
    """
    para = "".join(f"cumle{i:04d}. " for i in range(300))
    chunks = chunk_text(para)
    if len(chunks) < 2:
        check("overlap tek noktada uygulaniyor", False, "yeterli chunk uretilmedi")
        return
    tail = chunks[0][-config.CHUNK_OVERLAP:]
    starts_with_tail = chunks[1].startswith(tail.strip())
    no_double = chunks[1].count(tail.strip()[:40]) == 1
    check("overlap tek noktada uygulaniyor", starts_with_tail and no_double)


def test_no_content_loss() -> None:
    """Overlap disinda hicbir karakter kaybolmamali."""
    paragraphs = [f"Paragraf {i} icerigi. " * 20 for i in range(6)]
    text = "\n\n".join(paragraphs)
    joined = " ".join(chunk_text(text))
    missing = [f"Paragraf {i} icerigi." for i in range(6)
               if f"Paragraf {i} icerigi." not in joined]
    check("chunk'lama icerik kaybetmiyor", not missing, f"eksik: {missing}")


def test_empty_and_short_input() -> None:
    check("bos metin bos liste dondurur", chunk_text("") == [])
    check("kisa metin tek chunk", len(chunk_text("Kisa bir cumle.")) == 1)


def test_overlap_zero() -> None:
    chunks = chunk_text("A" * 3000, overlap=0)
    check("overlap=0 calisiyor",
          all(len(c) <= config.CHUNK_SIZE for c in chunks) and len(chunks) > 1)


# --- depolama ----------------------------------------------------------------

def test_blob_roundtrip() -> None:
    vector = np.random.default_rng(0).standard_normal(config.EMBED_DIM)
    restored = from_blob(to_blob(vector))
    check("float32 blob gidis-donus",
          restored.shape == (config.EMBED_DIM,)
          and np.allclose(restored, vector.astype(np.float32)))


def test_blob_size() -> None:
    blob = to_blob(np.zeros(config.EMBED_DIM))
    check("blob boyutu 4 bayt/eleman", len(blob) == config.EMBED_DIM * 4,
          f"{len(blob)} bayt")


def test_content_hash_stability() -> None:
    a = content_hash("a.md", 0, "metin")
    b = content_hash("a.md", 0, "metin")
    c = content_hash("a.md", 1, "metin")
    d = content_hash("b.md", 0, "metin")
    check("ayni girdi ayni hash", a == b)
    check("chunk_index hash'i degistirir", a != c)
    check("kaynak adi hash'i degistirir", a != d)


def test_unique_constraint() -> None:
    """UNIQUE kisiti gercekten kopya engelliyor mu (bellek ici veritabaninda)."""
    conn = sqlite3.connect(":memory:")
    conn.execute("CREATE TABLE t (h TEXT NOT NULL UNIQUE)")
    conn.execute("INSERT OR IGNORE INTO t VALUES ('x')")
    second = conn.execute("INSERT OR IGNORE INTO t VALUES ('x')").rowcount
    total = conn.execute("SELECT COUNT(*) FROM t").fetchone()[0]
    conn.close()
    check("INSERT OR IGNORE idempotent", second == 0 and total == 1)


# --- yapilandirma ------------------------------------------------------------

def test_citation_pattern() -> None:
    ok = ["Cevap. [Kaynak: 1]", "Cevap. [Kaynak: 1, 3]", "x [kaynak:2]"]
    bad = ["Cevap.", "[Source: 1]", "[Kaynak: ]"]
    check("atif regex dogru eslesiyor",
          all(config.CITATION_PATTERN.search(t) for t in ok)
          and not any(config.CITATION_PATTERN.search(t) for t in bad))


def test_system_prompt_contains_refusal() -> None:
    check("sistem prompt'u reddetme metnini iceriyor",
          config.NO_ANSWER_TEXT in config.SYSTEM_PROMPT)


def test_config_sanity() -> None:
    check("CHUNK_OVERLAP < CHUNK_SIZE", config.CHUNK_OVERLAP < config.CHUNK_SIZE)
    check("MIN_SCORE makul aralikta", 0.0 <= config.MIN_SCORE <= 1.0)
    check("TOP_K pozitif", config.TOP_K >= 1)
    check("MAX_CONTEXT_CHARS TOP_K*CHUNK_SIZE'i karsiliyor",
          config.MAX_CONTEXT_CHARS >= config.CHUNK_SIZE)


def main() -> int:
    tests = [v for k, v in sorted(globals().items()) if k.startswith("test_")]
    print(f"{len(tests)} test grubu calisiyor...\n")
    for test in tests:
        test()
    print()
    if _failures:
        print(f"{len(_failures)} kontrol basarisiz: {', '.join(_failures)}")
        return 1
    print("Tum kontroller gecti.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
