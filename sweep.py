"""
Esik taramasi ve sorgu oneki ablasyonu.

evaluate.py uctan uca kosar ve her cevaplanabilir soru icin model cagirir; tam
kosum CPU'da on dakikalari bulur. Oysa MIN_SCORE esigi yalnizca retrieval
katmanini etkiler: skorlar esikten bagimsizdir, esik sadece hangi chunk'in
gecip gecmedigine karar verir. Bu nedenle tarama, her soru icin skorlari BIR KEZ
hesaplayip tum esik degerlerini ayni skorlar uzerinde degerlendirir. Sonuc, tam
kosumun onda biri surede alinan bir esik/ayirt-etme egrisidir.

Olculenler:
  - Retrieval hit@k (esikten bagimsiz, yalnizca TOP_K'ya bagli)
  - Cevaplanabilir ve cevaplanamaz sorularin ortalama en yuksek skoru
  - Ayrim araligi: iki grubun skor dagilimlarinin arasindaki mesafe
  - Her esik degeri icin yanlis reddetme ve dogru reddetme sayilari
  - Sorgu talimat onegi acik/kapali karsilastirmasi

Kullanim:
    python sweep.py                 # tarama + README'ye yaz
    python sweep.py --no-readme     # yalnizca ekrana bas
"""
import statistics
import sys

import config
import rag_agent
from evaluate import ANSWERABLE, EDGE, TEST_CASES, UNANSWERABLE, contains

THRESHOLDS = [0.25, 0.30, 0.35, 0.40, 0.45, 0.50]

README_START = "<!-- OLCUM:BASLA -->"
README_END = "<!-- OLCUM:BITTI -->"


def collect(use_prefix: bool) -> list[dict]:
    """
    Her test sorusu icin top-K skorlarini toplar.

    Esik 0.0 verilir; filtreleme burada degil, sonradan analitik olarak yapilir.
    """
    results = []
    cases = [c for c in TEST_CASES if c[1] != EDGE]

    for n, (question, category, retrieval_key, _) in enumerate(cases, start=1):
        hits = rag_agent.get_top_chunks(question, min_score=0.0,
                                        use_prefix=use_prefix)
        context = " ".join(h.text for h in hits)
        results.append({
            "question": question,
            "category": category,
            "top": hits[0].score if hits else 0.0,
            "hit": contains(context, retrieval_key) if retrieval_key else None,
        })
        print(f"\r  {n}/{len(cases)} soru islendi", end="", flush=True)
    print()
    return results


def analyse(results: list[dict]) -> dict:
    answerable = [r for r in results if r["category"] == ANSWERABLE]
    unanswerable = [r for r in results if r["category"] == UNANSWERABLE]

    hits = [r["hit"] for r in answerable if r["hit"] is not None]
    mean_yes = statistics.fmean([r["top"] for r in answerable]) if answerable else 0.0
    mean_no = statistics.fmean([r["top"] for r in unanswerable]) if unanswerable else 0.0

    curve = []
    for threshold in THRESHOLDS:
        false_refusal = sum(1 for r in answerable if r["top"] < threshold)
        correct_block = sum(1 for r in unanswerable if r["top"] < threshold)
        curve.append({
            "threshold": threshold,
            "false_refusal": false_refusal,
            "answerable": len(answerable),
            "correct_block": correct_block,
            "unanswerable": len(unanswerable),
        })

    return {
        "hit": sum(hits), "hit_total": len(hits),
        "mean_yes": mean_yes, "mean_no": mean_no,
        "separation": mean_yes - mean_no,
        "min_yes": min((r["top"] for r in answerable), default=0.0),
        "max_no": max((r["top"] for r in unanswerable), default=0.0),
        "curve": curve,
    }


def _pct(part: int, whole: int) -> str:
    return f"{part}/{whole} (%{100 * part / whole:.0f})" if whole else "-"


def build_tables(on: dict, off: dict, corpus: int) -> list[str]:
    lines = [
        README_START,
        "",
        f"**Korpus:** {corpus} chunk - `TOP_K={config.TOP_K}` ile sorgu basina "
        f"korpusun %{100 * config.TOP_K / corpus:.1f}'i getiriliyor.",
        "",
        "### Sorgu talimat oneki ablasyonu",
        "",
        "| Olcum | Onek acik | Onek kapali |",
        "| --- | --- | --- |",
        f"| Retrieval hit@{config.TOP_K} | {_pct(on['hit'], on['hit_total'])} "
        f"| {_pct(off['hit'], off['hit_total'])} |",
        f"| Cevaplanabilir ort. en yuksek skor | {on['mean_yes']:.3f} "
        f"| {off['mean_yes']:.3f} |",
        f"| Cevaplanamaz ort. en yuksek skor | {on['mean_no']:.3f} "
        f"| {off['mean_no']:.3f} |",
        f"| **Ayrim araligi** | **{on['separation']:.3f}** "
        f"| **{off['separation']:.3f}** |",
        f"| Cevaplanabilirlerin en dusugu | {on['min_yes']:.3f} "
        f"| {off['min_yes']:.3f} |",
        f"| Cevaplanamazlarin en yuksegi | {on['max_no']:.3f} "
        f"| {off['max_no']:.3f} |",
        "",
        "Ayrim araligi buyudukce esik secimi kolaylasir: iki dagilim birbirinden "
        "uzaksa genis bir esik araligi hem yanlis reddetmeyi hem halusinasyonu "
        "dusuk tutar. Daraldikca esik bir odunlesme haline gelir.",
        "",
        "### Esik taramasi (onek acik)",
        "",
        "| MIN_SCORE | Yanlis reddetme | Dogru reddetme |",
        "| --- | --- | --- |",
    ]
    for row in on["curve"]:
        marker = " **<- varsayilan**" if abs(row["threshold"] - config.MIN_SCORE) < 1e-9 else ""
        lines.append(
            f"| {row['threshold']:.2f} "
            f"| {_pct(row['false_refusal'], row['answerable'])} "
            f"| {_pct(row['correct_block'], row['unanswerable'])}{marker} |"
        )
    lines += [
        "",
        "Iki sutun zit yonde hareket eder. Esik yukseldikce sistem daha cok "
        "kapsam disi soruyu bloklar (iyi) ama cevaplayabilecegi sorulari da "
        "reddetmeye baslar (kotu). Secilen deger bu odunlesmenin bilincli olarak "
        "verilmis halidir.",
        "",
        "> Bu tablolar `python sweep.py` tarafindan uretilir; elle duzenlenmez.",
        "",
        README_END,
    ]
    return lines


def write_readme(lines: list[str]) -> None:
    path = config.BASE_DIR / "README.md"
    text = path.read_text(encoding="utf-8")

    if text.count(README_START) != 1 or text.count(README_END) != 1:
        print(f"Uyari: README icinde {README_START} / {README_END} isaretleri "
              f"tam olarak birer kez bulunmali "
              f"({text.count(README_START)} / {text.count(README_END)} bulundu). "
              f"Yazilmadi.")
        return

    start = text.index(README_START)
    end = text.index(README_END) + len(README_END)
    path.write_text(text[:start] + "\n".join(lines) + text[end:], encoding="utf-8")
    print(f"README guncellendi: {path}")


def main() -> int:
    try:
        corpus = rag_agent.index_size()
    except RuntimeError as exc:
        print(f"Hata: {exc}")
        return 1

    print(f"Korpus {corpus} chunk. Tarama iki gecis halinde kosuyor "
          f"(model cagrisi yok, yalnizca embedding).\n")

    print("1/2 Sorgu oneki ACIK:")
    on = analyse(collect(use_prefix=True))
    print("2/2 Sorgu oneki KAPALI:")
    off = analyse(collect(use_prefix=False))

    lines = build_tables(on, off, corpus)
    print()
    print("\n".join(l for l in lines if l not in (README_START, README_END)))

    if "--no-readme" not in sys.argv:
        write_readme(lines)
    return 0


if __name__ == "__main__":
    sys.exit(main())
