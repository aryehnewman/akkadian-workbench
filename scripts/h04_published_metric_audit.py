"""H4 — Were the NMT model and the translation-memory baseline of Gutherz et al. 2023 scored with the same metric?

The paper (PNAS Nexus 2(5) pgad096, Table 3) reports BLEU4 37.47 for its transliteration-to-English NMT model and 23.51 for a
translation-memory (TM) baseline, a gap of 13.96, and does not say how either number was computed. The public repository
(github.com/gaigutherz/Akkademia, MIT) contains (a) the fairseq generate log of the best run, with every hypothesis (H-) and
reference (T-) in SentencePiece tokens and the line "BLEU4 = 37.47 …", and (b) akkadian/translation_memory.py, which scores
the TM baseline as the MEAN OF UNSMOOTHED NLTK SENTENCE-LEVEL BLEU, plus its output file t2e_translation_memory.en.

This script re-computes both published numbers from those files (to the second decimal), then scores both systems with each
metric, and with word-level sacreBLEU-13a BLEU / chrF against the raw references, so the comparison is like for like.

Usage: PYTHONPATH=. python3 scripts/h04_published_metric_audit.py
"""
from __future__ import annotations

import ast
import json
import math
import re
from collections import Counter
from pathlib import Path

from cw.metrics import corpus_bleu, chrf

ROOT = Path(__file__).resolve().parent.parent
PUB = ROOT / "data" / "akkadian" / "published"
RAW_REF = ROOT / "data" / "akkadian" / "test.en"


def sent_bleu_unsmoothed(h: str, r: str) -> float:
    """nltk.translate.bleu_score.sentence_bleu with default weights and no smoothing (0 when any n-gram order has no match)."""
    hw, rw = h.split(), r.split()
    if not hw:
        return 0.0
    ps = []
    for k in range(1, 5):
        hn = Counter(tuple(hw[i:i + k]) for i in range(len(hw) - k + 1))
        rn = Counter(tuple(rw[i:i + k]) for i in range(len(rw) - k + 1))
        t = max(0, len(hw) - k + 1)
        m = sum(min(c, rn[g]) for g, c in hn.items())
        if t == 0 or m == 0:
            return 0.0
        ps.append(m / t)
    bp = 1.0 if len(hw) > len(rw) else math.exp(1 - len(rw) / len(hw))
    return bp * math.exp(sum(math.log(p) for p in ps) / 4)


def corpus_bleu_ws(hyps, refs):
    """fairseq-style corpus BLEU on whitespace tokens (here: SentencePiece pieces)."""
    match = [0] * 4; total = [0] * 4; hl = rl = 0
    for h, r in zip(hyps, refs):
        hw, rw = h.split(), r.split(); hl += len(hw); rl += len(rw)
        for k in range(1, 5):
            hn = Counter(tuple(hw[i:i + k]) for i in range(len(hw) - k + 1))
            rn = Counter(tuple(rw[i:i + k]) for i in range(len(rw) - k + 1))
            match[k - 1] += sum(min(c, rn[g]) for g, c in hn.items()); total[k - 1] += max(0, len(hw) - k + 1)
    p = [m / t for m, t in zip(match, total)]
    bp = 1.0 if hl > rl else math.exp(1 - rl / hl)
    return 100 * bp * math.exp(sum(math.log(x) for x in p) / 4), [100 * x for x in p], hl, rl


def detok(s: str) -> str:
    return s.replace(" ", "").replace("▁", " ").strip()


def main():
    log = PUB.joinpath("fairseq_generate_log_best_run.txt").read_text(encoding="utf-8", errors="replace").splitlines()
    H, T = {}, {}
    for l in log:
        m = re.match(r"^([HT])-(\d+)\t(?:(-?[\d\.]+)\t)?(.*)$", l)
        if m:
            kind, i, _, body = m.groups()
            try:
                body = ast.literal_eval(body).decode("utf-8", "replace")
            except Exception:
                pass
            {"H": H, "T": T}[kind][int(i)] = body.replace("_", " ▁").strip()
    n = max(H) + 1
    nmt_spm = [H[i] for i in range(n)]
    ref_spm_log = [T[i] for i in range(n)]
    published_line = next(l for l in log if "BLEU4 = " in l)
    tm_spm = PUB.joinpath("t2e_translation_memory.spm.en").read_text(encoding="utf-8").splitlines()
    ref_spm = PUB.joinpath("test.spm.en").read_text(encoding="utf-8").splitlines()
    raw = RAW_REF.read_text(encoding="utf-8").splitlines()
    assert len(tm_spm) == len(ref_spm) == len(raw) == n, (len(tm_spm), len(ref_spm), len(raw), n)

    out = {"n_test_lines": n, "published_log_line": published_line.strip()}
    b, p, hl, rl = corpus_bleu_ws(nmt_spm, ref_spm_log)
    out["nmt_corpus_bleu_spm"] = b; out["nmt_precisions"] = p; out["nmt_syslen"] = hl; out["nmt_reflen"] = rl
    print(f"published log: {published_line.strip()[:120]}")
    print(f"reproduced   : BLEU4 = {b:.2f}, {p[0]:.1f}/{p[1]:.1f}/{p[2]:.1f}/{p[3]:.1f} (syslen={hl}, reflen={rl})")
    out["tm_mean_sentence_bleu_spm"] = 100 * sum(sent_bleu_unsmoothed(h, r) for h, r in zip(tm_spm, ref_spm)) / n
    print(f"TM baseline, the repository's own metric (mean unsmoothed sentence BLEU on SentencePiece tokens): {out['tm_mean_sentence_bleu_spm']:.2f}   (paper: 23.51)")
    out["nmt_mean_sentence_bleu_spm"] = 100 * sum(sent_bleu_unsmoothed(h, r) for h, r in zip(nmt_spm, ref_spm_log)) / n
    out["tm_corpus_bleu_spm"] = corpus_bleu_ws(tm_spm, ref_spm)[0]
    print("\nsame metric for both systems:")
    print(f"  corpus BLEU on SentencePiece tokens (the NMT's metric): NMT {out['nmt_corpus_bleu_spm']:.2f}   TM {out['tm_corpus_bleu_spm']:.2f}")
    print(f"  mean unsmoothed sentence BLEU (the TM's metric):        NMT {out['nmt_mean_sentence_bleu_spm']:.2f}   TM {out['tm_mean_sentence_bleu_spm']:.2f}")
    nmt_txt, tm_txt = [detok(s) for s in nmt_spm], [detok(s) for s in tm_spm]
    out["nmt_bleu_13a"] = corpus_bleu(nmt_txt, raw); out["nmt_chrf"] = chrf(nmt_txt, raw)
    out["tm_bleu_13a"] = corpus_bleu(tm_txt, raw); out["tm_chrf"] = chrf(tm_txt, raw)
    print(f"  word-level 13a corpus BLEU / chrF2 vs raw references:   NMT {out['nmt_bleu_13a']:.2f} / {out['nmt_chrf']:.1f}   TM {out['tm_bleu_13a']:.2f} / {out['tm_chrf']:.1f}")
    # sanity: the detokenised T- lines of the log are the raw references
    same = sum(1 for a, b in zip((detok(s) for s in ref_spm_log), raw) if re.sub(r"\s+", "", a) == re.sub(r"\s+", "", b))
    out["log_refs_identical_to_raw"] = same
    print(f"\n(log references identical to data/akkadian/test.en after whitespace removal: {same}/{n}; the rest differ only by <<unk>> tokens)")
    (ROOT / "results" / "h04_published_metric_audit.json").write_text(json.dumps(out, indent=1))
    (ROOT / "results" / "h04_published_nmt_test_output.txt").write_text("\n".join(nmt_txt) + "\n", encoding="utf-8")


if __name__ == "__main__":
    main()
