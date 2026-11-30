"""H2 — How well does a general language model read Akkadian zero-shot, against a retrieval baseline and the published
neural system?

Design. 40 held-out lines. Three systems on the SAME lines: (a) a translation-memory baseline (nearest training line by
token Jaccard; copy its English); (b) the model (me), translating from the transliteration alone with no lookup, written
into results/h02_model_akk.txt line by line; (c) the published figures of Gutherz et al. 2023 (BLEU4 ≈ 37 on their full
test set) for context. Metrics: BLEU-4 and chrF2 (cw/metrics.py).

This is the Akkadian half of the two-language H2 of cuneiform-workbench. The Sumerian half (40 Ur III lines, drawn from
the same random stream after the Akkadian sample) is in the sibling repository sumerian-workbench.

Usage:
  PYTHONPATH=. python3 scripts/h02_translate_eval.py prepare    # writes the 40 source lines + references + baseline
  PYTHONPATH=. python3 scripts/h02_translate_eval.py score      # scores results/h02_model_akk.txt
"""
from __future__ import annotations

import json
import random
import re
import sys
from pathlib import Path

from cw.metrics import corpus_bleu, chrf

ROOT = Path(__file__).resolve().parent.parent
AKK = ROOT / "data" / "akkadian"
AKK_TRAIN = AKK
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
    (ROOT / "results" / "h02_sample.json").write_text(json.dumps({"akkadian": akk}, indent=1, ensure_ascii=False))
    with (ROOT / "results" / "h02_sources_akk.txt").open("w", encoding="utf-8") as fh:
        for k, r in enumerate(akk):
            fh.write(f"{k+1}\t{r['src']}\n")
    print(f"wrote {N} Akkadian source lines to results/h02_sources_akk.txt; translate them into results/h02_model_akk.txt (one line each, same order)")


def score():
    d = json.loads((ROOT / "results" / "h02_sample.json").read_text(encoding="utf-8"))
    out = {}
    for lang, key in (("akkadian", "akk"),):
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
    {"prepare": prepare, "score": score}[sys.argv[1]]()
