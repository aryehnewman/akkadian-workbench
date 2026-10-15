"""H3 — How much of the Akkademia (Gutherz et al. 2023) Akkadian test set is recoverable by retrieval from its training set?

The parallel corpus is built from ORACC royal inscriptions and SAAo letters. Royal inscriptions survive in many exemplars
and SAA letters share formulae, so the published test BLEU (≈37) may partly measure memorisation. This script computes,
for every test line, the nearest training line by token Jaccard (inverted index + exact Jaccard on candidates) and
scores the copied training translation as a system: the "copy-nearest-neighbour" BLEU/chrF on the FULL test set. It also
reports the distribution of nearest-neighbour similarity (how many test lines have a ≥ 0.8-Jaccard near-duplicate in
train) and the BLEU of the copy system on the near-duplicate and non-duplicate halves separately.

Usage: PYTHONPATH=. python3 scripts/h03_akkadian_test_leakage.py [--split test|valid]
"""
from __future__ import annotations

import json
import sys
from collections import Counter, defaultdict
from pathlib import Path

from cw.metrics import corpus_bleu, chrf

ROOT = Path(__file__).resolve().parent.parent
NMT = ROOT / "data" / "akkadian"
SPLIT = sys.argv[sys.argv.index("--split") + 1] if "--split" in sys.argv else "test"


def jaccard(a: set, b: set) -> float:
    return len(a & b) / len(a | b) if a or b else 0.0


def main():
    tr_src = NMT.joinpath("train.tr").read_text(encoding="utf-8").splitlines()
    tr_ref = NMT.joinpath("train.en").read_text(encoding="utf-8").splitlines()
    te_src = NMT.joinpath(f"{SPLIT}.tr").read_text(encoding="utf-8").splitlines()
    te_ref = NMT.joinpath(f"{SPLIT}.en").read_text(encoding="utf-8").splitlines()
    assert len(tr_src) == len(tr_ref) and len(te_src) == len(te_ref)
    tr_sets = [set(s.split()) for s in tr_src]
    df = Counter(w for s in tr_sets for w in s)
    index: dict[str, list[int]] = defaultdict(list)
    for j, s in enumerate(tr_sets):
        for w in s:
            if df[w] <= 2000:          # skip near-stopwords (LUGAL, ša, a-na …) for candidate generation only
                index[w].append(j)
    exact_train = {s: j for j, s in enumerate(tr_src)}
    sims, hyps, kinds = [], [], []
    for s in te_src:
        if s in exact_train:
            j, sim = exact_train[s], 1.0
        else:
            q = set(s.split())
            cand = Counter()
            for w in sorted(q):
                for j in index.get(w, ()):
                    cand[j] += 1
            if cand:
                top = [j for j, _ in sorted(cand.items(), key=lambda x: (-x[1], x[0]))[:300]]   # deterministic ties
                j = max(top, key=lambda j: (jaccard(q, tr_sets[j]), -j))
                sim = jaccard(q, tr_sets[j])
            else:
                j, sim = -1, 0.0
        sims.append(sim)
        hyps.append(tr_ref[j] if j >= 0 else "")
        kinds.append("exact" if sim == 1.0 else "near" if sim >= 0.8 else "partial" if sim >= 0.5 else "far")
    n = len(te_src)
    dist = Counter(kinds)
    print(f"{SPLIT}: {n} lines; nearest-train-line similarity: exact {dist['exact']} ({dist['exact']/n:.1%}), Jaccard>=0.8 {dist['near']} ({dist['near']/n:.1%}), 0.5-0.8 {dist['partial']} ({dist['partial']/n:.1%}), <0.5 {dist['far']} ({dist['far']/n:.1%})")
    res = {"split": SPLIT, "n": n, "nn_similarity": dict(dist), "copy_nn_bleu": corpus_bleu(hyps, te_ref), "copy_nn_chrf": chrf(hyps, te_ref)}
    print(f"copy-nearest-neighbour system on full {SPLIT}: BLEU {res['copy_nn_bleu']:.1f}  chrF {res['copy_nn_chrf']:.1f}")
    for name, pred in (("exact+near (>=0.8)", lambda k: k in ("exact", "near")), ("partial (0.5-0.8)", lambda k: k == "partial"), ("far (<0.5)", lambda k: k == "far")):
        idx = [i for i, k in enumerate(kinds) if pred(k)]
        if idx:
            b = corpus_bleu([hyps[i] for i in idx], [te_ref[i] for i in idx]); c = chrf([hyps[i] for i in idx], [te_ref[i] for i in idx])
            res[f"copy_nn_bleu_{name}"] = b; res[f"copy_nn_chrf_{name}"] = c
            print(f"  subset {name:20s} n={len(idx):5d}  BLEU {b:.1f}  chrF {c:.1f}")
    # the published NMT output on the same subsets (written by scripts/h04_published_metric_audit.py)
    pub = ROOT / "results" / "h04_published_nmt_test_output.txt"
    if SPLIT == "test" and pub.exists():
        nmt = pub.read_text(encoding="utf-8").splitlines()
        if len(nmt) == n:
            res["published_nmt_bleu_full"] = corpus_bleu(nmt, te_ref); res["published_nmt_chrf_full"] = chrf(nmt, te_ref)
            print(f"published NMT (Gutherz et al. 2023) on full test, word-level 13a: BLEU {res['published_nmt_bleu_full']:.1f}  chrF {res['published_nmt_chrf_full']:.1f}")
            for name, pred in (("exact+near (>=0.8)", lambda k: k in ("exact", "near")), ("partial (0.5-0.8)", lambda k: k == "partial"), ("far (<0.5)", lambda k: k == "far")):
                idx = [i for i, k in enumerate(kinds) if pred(k)]
                b = corpus_bleu([nmt[i] for i in idx], [te_ref[i] for i in idx]); c = chrf([nmt[i] for i in idx], [te_ref[i] for i in idx])
                res[f"published_nmt_bleu_{name}"] = b; res[f"published_nmt_chrf_{name}"] = c
                print(f"  subset {name:20s} n={len(idx):5d}  BLEU {b:.1f}  chrF {c:.1f}")
    # how often is the copied translation IDENTICAL to the reference (verbatim leakage of the English side)?
    ident = sum(1 for h, r in zip(hyps, te_ref) if h.strip() == r.strip())
    res["identical_translation"] = ident
    print(f"test lines whose nearest train neighbour carries the IDENTICAL English reference: {ident} ({ident/n:.1%})")
    (ROOT / "results" / f"h03_akkadian_{SPLIT}_leakage.json").write_text(json.dumps(res, indent=1))
    with (ROOT / "results" / f"h03_akkadian_{SPLIT}_nn_sims.txt").open("w") as fh:
        for s, k in zip(sims, kinds):
            fh.write(f"{s:.3f}\t{k}\n")


if __name__ == "__main__":
    main()
