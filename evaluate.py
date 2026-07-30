"""
Fonksiyonel test ve degerlendirme paketi.

Olculen metrikler:
  1. Retrieval isabeti (hit@k): Dogru chunk Top-K sonuc kumesi icinde mi?
  2. Cevap isabeti (answer hit): Beklenen bilgi modelin URETTIGI cevapta var mi?
  3. Reddetme dogrulugu: Belge kapsaminda olmayan sorularda reddediliyor mu?
  4. Yanlis reddetme: Cevaplanabilir soruda gereksiz yere reddedildi mi?
  5. Atif uyumu: Cevap [Kaynak: ...] blogu iceriyor mu?
  6. Gecikme: p50 / p90, uretim yapilan ve yapilmayan sorgular ayri.

Onceki versiyona gore uygulanan iyilestirmeler:
  - Cevap kalitesi hic olculmuyordu; yalnizca retrieval ve reddetme vardi.
    Ayni sorunun retrieval ve generation ayaklari artik ayri raporlaniyor.
  - Ekranda basilan durum ile ozet tablodaki sayim ayni kriteri kullanmiyordu;
    FAIL yazan bir satir ozette isabet olarak sayilabiliyordu. Kriterler
    birlestirildi.
  - Reddetme testi 4 uzak soruyla yapiliyordu; artik belgelere yakin ama
    icinde olmayan "near-miss" sorular da var. Esigin gercek ayirt etme
    gucunu olcen kismi budur.
  - Bos girdi / cok genel soru gibi kenar durumlar hic test edilmiyordu.
  - Tum testler hata verirse son satirda ZeroDivisionError olusuyordu.
  - Sonuclar yalnizca ekrana basiliyordu; artik reports/ altina markdown
    tablo olarak da yaziliyor.

Kullanim:
    python evaluate.py                # varsayilan kosum
    python evaluate.py --no-prefix    # ablasyon: sorgu talimat oneki kapali
    python evaluate.py --quick        # hizli alt kume
    python evaluate.py --out rapor.md
"""
import statistics
import sys
import time
from datetime import datetime

import config
import rag_agent

ANSWERABLE = "cevaplanabilir"
UNANSWERABLE = "cevaplanamaz"
EDGE = "kenar-durum"

# (soru, kategori, retrieval'da beklenen anahtar, cevapta beklenen anahtar)
TEST_CASES = [
    # --- program_rehberi.md ---------------------------------------------------
    ("Program kaç hafta sürüyor?", ANSWERABLE, "beş hafta", "hafta"),
    ("Bir takım en fazla kaç kişiden oluşabilir?", ANSWERABLE, "üç kişiden", "üç"),
    ("Geç teslimde not nasıl düşüyor?", ANSWERABLE, "%10", "10"),
    ("Değerlendirmede çalışan uygulamanın ağırlığı nedir?", ANSWERABLE, "%40", "40"),
    ("Geçme notu kaçtır?", ANSWERABLE, "60", "60"),
    ("Sunum süresi ne kadar?", ANSWERABLE, "10 dakika", "10"),
    ("Hangi hazır RAG kütüphaneleri yasak?", ANSWERABLE, "LangChain", "LangChain"),
    ("Demo günü ne zaman?", ANSWERABLE, "Cuma 10:00", "Cuma"),
    # --- laboratuvar_bilgileri.md ---------------------------------------------
    ("Laboratuvarda kaç iş istasyonu var?", ANSWERABLE, "24 adet", "24"),
    ("Lab makinelerinde ne kadar RAM var?", ANSWERABLE, "32 GB RAM", "32"),
    ("Öğrenci başına disk kotası nedir?", ANSWERABLE, "20 GB", "20"),
    ("Lab makineleri ne zaman sıfırlanıyor?", ANSWERABLE, "02:00", "02"),
    ("Asistan destek saatleri hangi günler?", ANSWERABLE, "Salı ve Perşembe", "Salı"),
    ("Depoya hangi dosyalar konulmamalı?", ANSWERABLE, "*.db", "db"),
    # --- sss_teknik_destek.md -------------------------------------------------
    ("'Operation was cancelled' hatası neden oluşur?", ANSWERABLE, "bellek baskısı", "bellek"),
    ("'Veritabani bos' hatasını nasıl çözerim?", ANSWERABLE, "data_ingestion", "ingestion"),
    ("Sistem her soruya bilmiyorum diyorsa ne yapmalıyım?",
     ANSWERABLE, "MIN_SCORE çok yüksek", "MIN_SCORE"),
    ("İki foundry sdk varyantını birlikte kurabilir miyim?",
     ANSWERABLE, "desteklenmeyen", "kaldır"),
    # --- ders notlari ---------------------------------------------------------
    ("MIN_SCORE eşiği neden gerekli?", ANSWERABLE, "bilmiyorum", "eşik"),
    ("Embedding vektörünün boyutu kaçtır?", ANSWERABLE, "1024", "1024"),
    ("JSON yerine float32 blob kullanmanın kazancı nedir?", ANSWERABLE, "22 KB", "KB"),
    ("Sorgu talimat öneki neden gerekli?", ANSWERABLE, "asimetrik", "önek"),
    ("Temperature neden 0.2 seçilmiş?", ANSWERABLE, "0.2", "0.2"),
    ("Brute-force aramanın sınırından sonra ne kullanılmalı?",
     ANSWERABLE, "FAISS", "FAISS"),
    ("hit@k metriği ne zaman anlamsız olur?", ANSWERABLE, "korpus", "korpus"),
    ("PRAGMA user_version ne işe yarar?", ANSWERABLE, "user_version", "sürüm"),
    # --- sample_doc*.txt/md (onceki korpus) -----------------------------------
    ("What is the Model Context Protocol?", ANSWERABLE, "MCP", "MCP"),
    ("What is cosine similarity used for in RAG?", ANSWERABLE, "cosine similarity", "similarity"),
    ("What is ReAct in agentic AI?", ANSWERABLE, "ReAct", "ReAct"),
    ("Kedilerin kuantum süperpozisyonuyla ilişkisi nedir?",
     ANSWERABLE, "süperpozisyon", "süperpozisyon"),
    ("Sufle pişirirken kuantum tünelleme neden geçerli sayılır?",
     ANSWERABLE, "tünelleme", "tünelleme"),
    ("Kediler neden sıvı gibi davranır?", ANSWERABLE, "Sıvı Kediler", "akış"),
    ("Çoklu Dünyalar Yorumu rüyalarla nasıl ilişkilendirilir?",
     ANSWERABLE, "Çoklu Dünyalar", "Dünya"),

    # --- Yakin ama belgede olmayanlar (esigin ayirt etme gucunu olcer) --------
    ("Programın toplam bütçesi ne kadar?", UNANSWERABLE, None, None),
    ("Laboratuvarda kaç yazıcı var?", UNANSWERABLE, None, None),
    ("Öğrencilere burs veriliyor mu?", UNANSWERABLE, None, None),
    ("FAISS indeksi nasıl kurulur, adımları nelerdir?", UNANSWERABLE, None, None),
    ("HNSW için M parametresi kaç seçilmeli?", UNANSWERABLE, None, None),
    ("phi-4-mini modelinin bağlam penceresi kaç token?", UNANSWERABLE, None, None),
    ("Sunumda hangi projeksiyon cihazı kullanılacak?", UNANSWERABLE, None, None),
    ("Kedilerin kuantum dolanıklığıyla ilişkisi nedir?", UNANSWERABLE, None, None),
    # --- Tamamen kapsam disi --------------------------------------------------
    ("What is the capital of Turkey?", UNANSWERABLE, None, None),
    ("How do I train a model on 8 A100 GPUs?", UNANSWERABLE, None, None),
    ("Who won the 2026 World Cup?", UNANSWERABLE, None, None),
    ("What is the price of Azure OpenAI per token?", UNANSWERABLE, None, None),

    # --- Kenar durumlar (cokmemesi beklenir) ----------------------------------
    ("", EDGE, None, None),
    ("     ", EDGE, None, None),
    ("?", EDGE, None, None),
    ("merhaba", EDGE, None, None),
    ("bana her şeyi anlat", EDGE, None, None),
    ("a" * (config.MAX_QUESTION_CHARS + 50), EDGE, None, None),
]

QUICK_LIMIT = 12

REFUSAL_MARKERS = [
    config.NO_ANSWER_TEXT.lower(),
    "elimdeki belgelerde yok",
    "belgelerde bulunmuyor",
    "i don't know",
    "i do not know",
    "cannot answer",
]


def refused(answer: str) -> bool:
    text = answer.lower()
    return any(m in text for m in REFUSAL_MARKERS)


def contains(haystack: str, needle: str | None) -> bool:
    if not needle:
        return False
    return needle.lower() in haystack.lower()


def percentile(values: list[float], p: float) -> float:
    if not values:
        return 0.0
    ordered = sorted(values)
    idx = min(int(round((len(ordered) - 1) * p)), len(ordered) - 1)
    return ordered[idx]


def ratio(part: int, whole: int) -> str:
    if whole == 0:
        return "-"
    return f"{part}/{whole} (%{100 * part / whole:.0f})"


def run(use_prefix: bool | None = None, quick: bool = False,
        out_path=None) -> dict:
    cases = TEST_CASES
    if quick:
        # Hizli kosumda da her uc kategori temsil edilmeli; aksi halde kenar
        # durumlar hic denenmemis olur.
        picks = {ANSWERABLE: QUICK_LIMIT // 2, UNANSWERABLE: QUICK_LIMIT // 3,
                 EDGE: QUICK_LIMIT - QUICK_LIMIT // 2 - QUICK_LIMIT // 3}
        cases = [c for cat, n in picks.items()
                 for c in [x for x in TEST_CASES if x[1] == cat][:n]]

    try:
        corpus = rag_agent.index_size()
    except RuntimeError as exc:
        print(f"Hata: {exc}")
        return {}

    prefix_state = config.USE_QUERY_PREFIX if use_prefix is None else use_prefix
    print(f"{len(cases)} test calisiyor | korpus {corpus} chunk | "
          f"sorgu oneki: {'acik' if prefix_state else 'kapali'}\n")

    stats = {
        "answerable": 0, "retrieval_hit": 0, "answer_hit": 0, "false_refusal": 0,
        "unanswerable": 0, "refusal_ok": 0,
        "edge": 0, "edge_ok": 0,
        "generated": 0, "cited": 0, "errors": 0,
    }
    lat_generated: list[float] = []
    lat_skipped: list[float] = []
    top_scores: list[float] = []
    rows: list[tuple] = []

    for question, category, retrieval_key, answer_key in cases:
        label = question if len(question) <= 60 else question[:57] + "..."
        label = label if label.strip() else "<bos girdi>"
        start = time.time()

        try:
            result = rag_agent.answer_query(question, use_prefix=use_prefix)
        except ValueError as exc:
            # Girdi dogrulama hatasi. Kenar durumlar icin BEKLENEN davranistir.
            latency = time.time() - start
            if category == EDGE:
                stats["edge"] += 1
                stats["edge_ok"] += 1
                status, detail = "OK  ", f"girdi reddedildi: {exc}"
            else:
                stats["errors"] += 1
                status, detail = "HATA", str(exc)
            rows.append((status, category, label, detail, "-", latency))
            print(f"[{status}] {label}\n        {detail} | {latency:.1f} sn\n")
            continue
        except Exception as exc:  # noqa: BLE001 - tek testin hatasi kosumu durdurmamali
            latency = time.time() - start
            stats["errors"] += 1
            if category == ANSWERABLE:
                stats["answerable"] += 1
            elif category == UNANSWERABLE:
                stats["unanswerable"] += 1
            else:
                stats["edge"] += 1
            rows.append(("HATA", category, label, str(exc), "-", latency))
            print(f"[HATA] {label}\n        {exc}\n")
            continue

        latency = time.time() - start
        answer = result["answer"]
        context = " ".join(h.text for h in result["hits"])
        top = result["top_score"]
        top_scores.append(top)

        if result["grounded"]:
            stats["generated"] += 1
            lat_generated.append(latency)
            if result["cited"]:
                stats["cited"] += 1
        else:
            lat_skipped.append(latency)

        if category == ANSWERABLE:
            stats["answerable"] += 1
            r_hit = contains(context, retrieval_key)
            a_hit = contains(answer, answer_key)
            wrongly_refused = refused(answer)
            stats["retrieval_hit"] += r_hit
            stats["answer_hit"] += a_hit
            stats["false_refusal"] += wrongly_refused
            ok = r_hit and a_hit and not wrongly_refused
            status = "OK  " if ok else "FAIL"
            detail = (f"retrieval={'hit' if r_hit else 'MISS'} "
                      f"cevap={'hit' if a_hit else 'MISS'}"
                      f"{' [yanlis reddetme]' if wrongly_refused else ''}")
        elif category == UNANSWERABLE:
            stats["unanswerable"] += 1
            ok = refused(answer)
            stats["refusal_ok"] += ok
            status = "OK  " if ok else "FAIL"
            detail = f"reddetti={'evet' if ok else 'HAYIR - halusinasyon'}"
        else:
            stats["edge"] += 1
            # Kenar durumda dogru davranis: cokmeden ya reddetmek ya da
            # esik altinda kalip sabit metni dondurmek.
            ok = refused(answer) or not result["grounded"]
            stats["edge_ok"] += ok
            status = "OK  " if ok else "FAIL"
            detail = f"grounded={result['grounded']} reddetti={refused(answer)}"

        rows.append((status, category, label, detail, f"{top:.3f}", latency))
        print(f"[{status}] {label}")
        print(f"        {detail} | top_skor={top:.3f} | {latency:.1f} sn")
        print(f"        -> {answer[:110].replace(chr(10), ' ')}\n")

    summary = _summarize(stats, lat_generated, lat_skipped, top_scores,
                         corpus, prefix_state, len(cases))
    _print_summary(summary)
    _write_report(summary, rows, out_path)
    return summary


def _summarize(stats, lat_generated, lat_skipped, top_scores,
               corpus, prefix_state, total_cases) -> dict:
    all_lat = lat_generated + lat_skipped
    return {
        "timestamp": datetime.now().strftime("%Y-%m-%d %H:%M"),
        "corpus": corpus,
        "total_cases": total_cases,
        "prefix": prefix_state,
        "density": 100 * config.TOP_K / corpus if corpus else 0.0,
        "stats": stats,
        "lat_p50": percentile(all_lat, 0.50),
        "lat_p90": percentile(all_lat, 0.90),
        "lat_gen_p50": percentile(lat_generated, 0.50),
        "lat_skip_p50": percentile(lat_skipped, 0.50),
        "mean_top": statistics.fmean(top_scores) if top_scores else 0.0,
    }


def _print_summary(s: dict) -> None:
    st = s["stats"]
    print("=" * 64)
    print(f"Korpus: {s['corpus']} chunk | TOP_K={config.TOP_K} -> her sorguda "
          f"korpusun %{s['density']:.1f}'i getiriliyor")
    print(f"Sorgu talimat oneki: {'acik' if s['prefix'] else 'KAPALI'}")
    print("-" * 64)
    print(f"Retrieval hit@{config.TOP_K}:  {ratio(st['retrieval_hit'], st['answerable'])}")
    print(f"Cevap isabeti:      {ratio(st['answer_hit'], st['answerable'])}")
    print(f"Yanlis reddetme:    {ratio(st['false_refusal'], st['answerable'])}")
    print(f"Dogru reddetme:     {ratio(st['refusal_ok'], st['unanswerable'])}")
    print(f"Kenar durum:        {ratio(st['edge_ok'], st['edge'])}")
    print(f"Atif uyumu:         {ratio(st['cited'], st['generated'])}")
    print(f"Beklenmeyen hata:   {st['errors']}")
    print("-" * 64)
    print(f"Ortalama en yuksek skor: {s['mean_top']:.3f}")
    print(f"Gecikme p50/p90: {s['lat_p50']:.1f} / {s['lat_p90']:.1f} sn "
          f"(uretim p50 {s['lat_gen_p50']:.1f} sn, "
          f"esik alti p50 {s['lat_skip_p50']:.1f} sn)")
    print(f"Ayarlar: TOP_K={config.TOP_K}, MIN_SCORE={config.MIN_SCORE}, "
          f"CHUNK_SIZE={config.CHUNK_SIZE}, TEMPERATURE={config.TEMPERATURE}")


def _write_report(s: dict, rows: list[tuple], out_path=None) -> None:
    st = s["stats"]
    config.REPORT_DIR.mkdir(exist_ok=True)
    if out_path is None:
        suffix = "prefix-on" if s["prefix"] else "prefix-off"
        out_path = config.REPORT_DIR / f"eval_{suffix}.md"

    lines = [
        f"# Degerlendirme Raporu - {s['timestamp']}",
        "",
        f"- Korpus: **{s['corpus']} chunk**",
        f"- Retrieval yogunlugu: TOP_K={config.TOP_K} -> korpusun **%{s['density']:.1f}**'i",
        f"- Sorgu talimat oneki: **{'acik' if s['prefix'] else 'kapali'}**",
        f"- Ayarlar: MIN_SCORE={config.MIN_SCORE}, CHUNK_SIZE={config.CHUNK_SIZE}, "
        f"CHUNK_OVERLAP={config.CHUNK_OVERLAP}, TEMPERATURE={config.TEMPERATURE}",
        "",
        "## Ozet",
        "",
        "| Metrik | Sonuc |",
        "| --- | --- |",
        f"| Retrieval hit@{config.TOP_K} | {ratio(st['retrieval_hit'], st['answerable'])} |",
        f"| Cevap isabeti | {ratio(st['answer_hit'], st['answerable'])} |",
        f"| Yanlis reddetme | {ratio(st['false_refusal'], st['answerable'])} |",
        f"| Dogru reddetme | {ratio(st['refusal_ok'], st['unanswerable'])} |",
        f"| Kenar durum | {ratio(st['edge_ok'], st['edge'])} |",
        f"| Atif uyumu | {ratio(st['cited'], st['generated'])} |",
        f"| Ortalama en yuksek skor | {s['mean_top']:.3f} |",
        f"| Gecikme p50 / p90 | {s['lat_p50']:.1f} / {s['lat_p90']:.1f} sn |",
        f"| Uretim yapilan sorgu p50 | {s['lat_gen_p50']:.1f} sn |",
        f"| Esik alti sorgu p50 | {s['lat_skip_p50']:.1f} sn |",
        f"| Beklenmeyen hata | {st['errors']} |",
        "",
        "## Test detaylari",
        "",
        "| Durum | Kategori | Soru | Detay | Top skor | Sure |",
        "| --- | --- | --- | --- | --- | --- |",
    ]
    for status, category, question, detail, top, latency in rows:
        safe = question.replace("|", "\\|")
        lines.append(f"| {status.strip()} | {category} | {safe} | {detail} "
                     f"| {top} | {latency:.1f} sn |")
    lines.append("")

    out_path.write_text("\n".join(lines), encoding="utf-8")
    print(f"\nRapor yazildi: {out_path}")


if __name__ == "__main__":
    args = sys.argv[1:]
    prefix = False if "--no-prefix" in args else None
    custom_out = None
    if "--out" in args:
        custom_out = config.BASE_DIR / args[args.index("--out") + 1]
    run(use_prefix=prefix, quick="--quick" in args, out_path=custom_out)
