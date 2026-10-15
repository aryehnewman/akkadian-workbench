"""H2 — How well does a general language model read Akkadian and Sumerian zero-shot, against a retrieval baseline and the
published neural system?

Design. 40 held-out lines per language. Three systems on the SAME lines: (a) a translation-memory baseline (nearest training
line by masked exact match, else token Jaccard; copy its English); (b) the model (me), translating from the transliteration
alone with no lookup, written into results/h02_model_{akk,sux}.txt line by line; (c) the published figures of Gutherz et al.
2023 (BLEU4 ≈ 37 on their full test set) for context. Metrics: BLEU-4 and chrF2 (cw/metrics.py).

Usage:
  PYTHONPATH=. python3 scripts/h02_translate_eval.py prepare    # writes the 2x40 source lines + references + baseline
  PYTHONPATH=. python3 scripts/h02_translate_eval.py score      # scores results/h02_model_*.txt
"""
from __future__ import annotations

import json
import os
import random
import re
import sys
from collections import Counter
from pathlib import Path

from cw.atf import iter_corpus, normalise
from cw.metrics import corpus_bleu, chrf

ROOT = Path(__file__).resolve().parent.parent
AKK = ROOT / "data" / "akkadian"
AKK_TRAIN = AKK
ATF = Path(os.environ.get("UR3_ATF", "/home/claude/cdli-gh/mtaac_cdli_ur3_corpus/ur3_corpus_data/atf"))
N = 40


def jaccard(a: set, b: set) -> float:
    return len(a & b) / len(a | b) if a or b else 0.0


def prepare():
    rng = random.Random(11)
    # ---- Akkadian: held-out test lines, 12-60 tokens, no lacuna-heavy lines
    src = AKK.joinpath("test.tr").read_text(encoding="utf-8").splitlines()
    ref = AKK.joinpath("test.en").read_text(encoding="utf-8").splitlines()
    cand = [i for i, (s, r) in enumerate(zip(src, ref)) if 12 <= len(s.split()) <= 60 and s.count("...") <= 2 and len(r.split()) >= 8]
    pick = sorted(rng.sample(cand, N))
    tr_src = AKK_TRAIN.joinpath("train.tr").read_text(encoding="utf-8").splitlines()
    tr_ref = AKK_TRAIN.joinpath("train.en").read_text(encoding="utf-8").splitlines()
    tr_sets = [set(s.split()) for s in tr_src]
    base = []
    for i in pick:
        q = set(src[i].split())
        best = max(range(len(tr_src)), key=lambda j: jaccard(q, tr_sets[j]))
        base.append(tr_ref[best])
    akk = [{"id": i, "src": src[i], "ref": ref[i], "baseline": b} for i, b in zip(pick, base)]
    # ---- Sumerian: lines from translated ATF texts; memory = all OTHER translated texts
    texts = [t for t in iter_corpus(ATF) if t.translated and (not t.lang or t.lang == "sux")]
    rng.shuffle(texts)
    chosen = []
    for t in texts:
        ls = [(src_, tgt) for _, src_, tgt in t.lines if tgt and 2 <= len(src_.split()) <= 12 and "..." not in src_ and "x" not in src_.split()]
        if ls:
            chosen.append((t.pid, rng.choice(ls)))
        if len(chosen) == N:
            break
    memory: dict[str, list[tuple[str, str, str]]] = {}
    all_pairs = []
    for t in texts:
        for _, s, g in t.lines:
            if g:
                all_pairs.append((t.pid, normalise(s), g))
    vocab = Counter(w for _, s, _ in all_pairs for w in s.split())
    common = {w for w, n in vocab.items() if n >= 20}
    def mask(l):
        return " ".join(w if (w in common or w in ("NUM", "...")) else "PN" for w in l.split())
    sux = []
    for pid, (s, g) in chosen:
        ns = normalise(s)
        exact = [p for p in all_pairs if p[0] != pid and p[1] == ns]
        if exact:
            b, how = exact[0][2], "exact"
        else:
            masked = [p for p in all_pairs if p[0] != pid and mask(p[1]) == mask(ns)]
            if masked:
                b, how = masked[0][2], "masked"
            else:
                q = set(ns.split())
                best = max((p for p in all_pairs if p[0] != pid), key=lambda p: jaccard(q, set(p[1].split())))
                b, how = best[2], "jaccard"
        sux.append({"pid": pid, "src": s, "ref": g, "baseline": b, "baseline_how": how})
    (ROOT / "results" / "h02_sample.json").write_text(json.dumps({"akkadian": akk, "sumerian": sux}, indent=1, ensure_ascii=False))
    with (ROOT / "results" / "h02_sources_akk.txt").open("w", encoding="utf-8") as fh:
        for k, r in enumerate(akk):
            fh.write(f"{k+1}\t{r['src']}\n")
    with (ROOT / "results" / "h02_sources_sux.txt").open("w", encoding="utf-8") as fh:
        for k, r in enumerate(sux):
            fh.write(f"{k+1}\t{r['src']}\n")
    print(f"wrote {N} Akkadian and {N} Sumerian source lines to results/h02_sources_*.txt; translate them into results/h02_model_akk.txt / h02_model_sux.txt (one line each, same order)")
    print("Sumerian baseline methods:", Counter(r["baseline_how"] for r in sux))


def _sux_memory(texts):
    all_pairs = []
    for t in texts:
        for _, s, g in t.lines:
            if g:
                all_pairs.append((t.pid, normalise(s), g))
    vocab = Counter(w for _, s, _ in all_pairs for w in s.split())
    common = {w for w, n in vocab.items() if n >= 20}
    def mask(l):
        return " ".join(w if (w in common or w in ("NUM", "...")) else "PN" for w in l.split())
    return all_pairs, mask


def _sux_baseline(pid, s, all_pairs, mask):
    ns = normalise(s)
    exact = [p for p in all_pairs if p[0] != pid and p[1] == ns]
    if exact:
        return exact[0][2], "exact"
    masked = [p for p in all_pairs if p[0] != pid and mask(p[1]) == mask(ns)]
    if masked:
        return masked[0][2], "masked"
    q = set(ns.split())
    best = max((p for p in all_pairs if p[0] != pid), key=lambda p: jaccard(q, set(p[1].split())))
    return best[2], "jaccard"


def repair():
    """The first sample was drawn before '#tr.en: xxx' placeholders were recognised as non-translations (cw/atf.py now
    returns None for them). Replace every Sumerian row whose reference was a placeholder with a fresh line from a text not
    yet in the sample, recompute all Sumerian baselines against the cleaned memory, and print the new rows so they can be
    translated blind. Rows already translated keep their index; the model file is edited only at the printed indices."""
    from cw.atf import PLACEHOLDER_RE
    rng = random.Random(12)
    d = json.loads((ROOT / "results" / "h02_sample.json").read_text(encoding="utf-8"))
    sux = d["sumerian"]
    bad = [k for k, r in enumerate(sux) if PLACEHOLDER_RE.match(r["ref"].strip())]
    texts = [t for t in iter_corpus(ATF) if t.translated and (not t.lang or t.lang == "sux")]
    used = {r["pid"] for r in sux}
    pool = [t for t in texts if t.pid not in used]
    rng.shuffle(pool)
    all_pairs, mask = _sux_memory(texts)
    new_rows = []
    for t in pool:
        ls = [(src_, tgt) for _, src_, tgt in t.lines if tgt and 2 <= len(src_.split()) <= 12 and "..." not in src_ and "x" not in src_.split()]
        if ls:
            s, g = rng.choice(ls)
            new_rows.append({"pid": t.pid, "src": s, "ref": g})
        if len(new_rows) == len(bad):
            break
    for k, row in zip(bad, new_rows):
        sux[k] = row
    for r in sux:
        r["baseline"], r["baseline_how"] = _sux_baseline(r["pid"], r["src"], all_pairs, mask)
    d["sumerian"] = sux
    d["sumerian_repair_note"] = f"rows {[k+1 for k in bad]} replaced on 2026-10-15 because their CDLI reference was a placeholder ('xxx'); baselines recomputed against the placeholder-free memory"
    (ROOT / "results" / "h02_sample.json").write_text(json.dumps(d, indent=1, ensure_ascii=False))
    with (ROOT / "results" / "h02_sources_sux.txt").open("w", encoding="utf-8") as fh:
        for k, r in enumerate(sux):
            fh.write(f"{k+1}\t{r['src']}\n")
    print("replaced rows (translate these blind, same index in results/h02_model_sux.txt):")
    for k in bad:
        print(f"{k+1}\t{sux[k]['src']}")
    print("Sumerian baseline methods:", Counter(r["baseline_how"] for r in sux))


def score():
    d = json.loads((ROOT / "results" / "h02_sample.json").read_text(encoding="utf-8"))
    out = {}
    for lang, key in (("akkadian", "akk"), ("sumerian", "sux")):
        rows = d[lang]
        refs = [r["ref"] for r in rows]
        base = [r["baseline"] for r in rows]
        mp = ROOT / "results" / f"h02_model_{key}.txt"
        model = [l.rstrip("\n") for l in mp.open(encoding="utf-8")] if mp.exists() else []
        model = [re.sub(r"^\d+\t", "", l) for l in model if l.strip()]
        res = {"n": len(rows), "baseline_bleu": corpus_bleu(base, refs), "baseline_chrf": chrf(base, refs)}
        if len(model) == len(rows):
            res["model_bleu"] = corpus_bleu(model, refs); res["model_chrf"] = chrf(model, refs)
            # per-line chrF so the weak lines can be inspected
            per = [chrf([m], [r]) for m, r in zip(model, refs)]
            res["model_chrf_per_line"] = per
            res["model_lines_below_30"] = sum(1 for x in per if x < 30)
        else:
            res["model"] = f"missing or wrong length ({len(model)} lines)"
        out[lang] = res
        print(f"{lang:9s} n={len(rows)}  baseline BLEU {res['baseline_bleu']:.1f} chrF {res['baseline_chrf']:.1f}" + (f"  | model BLEU {res['model_bleu']:.1f} chrF {res['model_chrf']:.1f}  (lines with chrF<30: {res['model_lines_below_30']})" if "model_bleu" in res else "  | model: " + res["model"]))
    (ROOT / "results" / "h02_translate_eval.json").write_text(json.dumps(out, indent=1, ensure_ascii=False))


if __name__ == "__main__":
    {"prepare": prepare, "repair": repair, "score": score}[sys.argv[1]]()
