"""
Merkezi yapilandirma. Tum sabitler bu moduldedir; diger modullerde hardcoded deger bulunmaz.
"""
import re
from pathlib import Path

# --- Foundry Local ---
APP_NAME = "yerel-rag-asistani"
CHAT_MODEL_ALIAS = "phi-3.5-mini"
EMBED_MODEL_ALIAS = "qwen3-embedding-0.6b"
EMBED_DIM = 1024  # qwen3-embedding-0.6b -> 1024 boyut

# --- Yollar ---
BASE_DIR = Path(__file__).resolve().parent
DOCS_DIR = BASE_DIR / "data"
DB_PATH = BASE_DIR / "knowledge_base.db"
REPORT_DIR = BASE_DIR / "reports"
SUPPORTED_SUFFIXES = {".txt", ".md"}

# --- Chunking ---
CHUNK_SIZE = 900       # karakter (yaklasik 200-250 token) - overlap dahil ust sinir
CHUNK_OVERLAP = 150    # ardisik chunk'lar arasi ortusme

# --- Embedding ---
EMBED_BATCH_SIZE = 64  # tek istekte gonderilen chunk sayisi; buyuk batch bellek/timeout riski
EMBED_MAX_ATTEMPTS = 3  # batch basina toplam deneme sayisi
EMBED_RETRY_DELAY = 2.0  # denemeler arasi bekleme (saniye); runtime'in bellek bosaltmasina izin verir

# qwen3-embedding ailesi asimetrik kullanim icin egitilmistir: belgeler duz metin,
# sorgular talimat onekiyle vektorlestirilir. Onek olmadan sorgu ve belge vektorleri
# farkli dagilimlardan gelir ve benzerlik skorlari sistematik olarak duser.
USE_QUERY_PREFIX = True
EMBED_QUERY_PREFIX = (
    "Instruct: Given a search query, retrieve relevant passages that answer the query\n"
    "Query: "
)

# --- Retrieval ---
TOP_K = 3
MIN_SCORE = 0.35           # bu esigin altindaki chunk baglama girmez
MAX_CONTEXT_CHARS = 4000   # kucuk modelin context penceresini korumak icin
MAX_QUESTION_CHARS = 2000  # asiri uzun girdi embedding cagrisini sisirir

# --- Generation ---
MAX_ANSWER_TOKENS = 256   # cevap uzunlugu siniri; CPU'da gecikmeyi kontrol altinda tutar
TEMPERATURE = 0.2         # dusuk sicaklik: belgeye sadik, tekrarlanabilir cevaplar
CHAT_MAX_ATTEMPTS = 3     # gecici runtime hatalari icin toplam deneme sayisi
CHAT_RETRY_DELAY = 1.0    # denemeler arasi bekleme (saniye)

NO_ANSWER_TEXT = "Bu bilgi elimdeki belgelerde yok."

SYSTEM_PROMPT = (
    "You are a document question-answering assistant. "
    "Answer ONLY using the numbered context passages provided by the user. "
    "Never use outside knowledge and never guess. "
    f"If the context does not contain the answer, reply with exactly: {NO_ANSWER_TEXT} "
    "Cite the passages you used at the end of your answer, like [Kaynak: 1, 3]. "
    "Keep answers concise (max 4 sentences)."
)

# Sistem prompt'u atif bicimini zorunlu kildigi icin uyum orani olculebilir.
# En az bir rakam sart; aksi halde bos "[Kaynak: ]" blogu da uyumlu sayilirdi.
CITATION_PATTERN = re.compile(r"\[\s*Kaynak\s*:\s*\d[\d\s,]*\]", re.IGNORECASE)
