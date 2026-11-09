"""H8 — A bigger blind test: 200 novel Akkadian test lines, stratified by genre, model vs published NMT.

H2 compared the model's blind translations with the published NMT on 22 lines that have no near-twin in training.
Here: all test lines with nearest-training Jaccard < 0.5 (from H3), ≥ 4 tokens, ≤ 2 lacunae, reference ≥ 3 words, are
bucketed by a cue-based genre heuristic (letter / query-omen / legal-admin / royal / other) and 40 are drawn from each
bucket (seed 8). The model translates results/h08_sources.txt blind into results/h08_model.txt; `score` reports
BLEU/chrF per genre for the copy baseline, the published NMT (results/h04_published_nmt_test_output.txt) and the model.

Usage: PYTHONPATH=. python3 scripts/h08_blind_akkadian_200.py prepare|score
"""
from __future__ import annotations

import json
import random
import re
import sys
from collections import Counter, defaultdict
from pathlib import Path

from cw.metrics import corpus_bleu, chrf

ROOT = Path(__file__).resolve().parent.parent
AKK = ROOT / "data" / "akkadian"
PER_GENRE = 40


def genre(s: str) -> str:
    if re.search(r"LUGAL (EN|be-li)|EN-ia|be-li₂-ia|ARAD-ka|lu DI-mu|a-na LUGAL|iš-pur|um-ma ", s):
        return "letter"
    if re.search(r"DINGIR-ti-ka|\{d\}-UTU EN GAL|e-zib|^DIŠ |^1 |MUL|AN\.MI|ina IGI \{d\}|BAL-qi₂|GAR-an|ŠUB-di", s):
        return "query-omen-ritual"
    if re.search(r"NA₄\.KIŠIB|IGI \{1\}|kas-pu|ta-dan|^PAP |SUM-ni|\{1\}-.*\{1\}-|LU₂\.|EN\.NAM|\{m\}-.*\{m\}-|GEME₂|ARAD-MEŠ|ANŠE\.KUR", s):
        return "legal-admin"
    if re.search(r"al-lik|ak-šud|aš₂-kun|KUR aš-šur|ma-da-at|ap-pul|aq-qur|ar-de|ú-še-|u₂-še-|ab-ni|e-pu-uš|URU\.MEŠ|\{URU\}-", s):
        return "royal"
    return "other"


def prepare():
    src = AKK.joinpath("test.tr").read_text(encoding="utf-8").splitlines()
    ref = AKK.joinpath("test.en").read_text(encoding="utf-8").splitlines()
    sims = [l.strip().split("\t") for l in (ROOT / "results" / "h03_akkadian_test_nn_sims.txt").open()]
    used = {r["id"] for r in json.loads((ROOT / "results" / "h02_sample.json").read_text())["akkadian"]}
    buckets = defaultdict(list)
    for i, (s, r) in enumerate(zip(src, ref)):
        if sims[i][1] != "far" or i in used:
            continue
        if not (4 <= len(s.split()) <= 60 and s.count("...") <= 2 and len(r.split()) >= 3):
            continue
        buckets[genre(s)].append(i)
    print({g: len(v) for g, v in buckets.items()})
    rng = random.Random(8)
    pick = []
    for g in ("letter", "query-omen-ritual", "legal-admin", "royal", "other"):
        ids = buckets[g]
        pick += [(i, g) for i in sorted(rng.sample(ids, min(PER_GENRE, len(ids))))]
    rows = [{"k": k + 1, "id": i, "genre": g, "src": src[i], "ref": ref[i]} for k, (i, g) in enumerate(pick)]
    (ROOT / "results" / "h08_sample.json").write_text(json.dumps(rows, indent=1, ensure_ascii=False))
    with (ROOT / "results" / "h08_sources.txt").open("w", encoding="utf-8") as fh:
        for r in rows:
            fh.write(f"{r['k']}\t{r['src']}\n")
    print(f"wrote {len(rows)} source lines to results/h08_sources.txt; translate blind into results/h08_model.txt as 'k<TAB>translation'")


def score():
    rows = json.loads((ROOT / "results" / "h08_sample.json").read_text(encoding="utf-8"))
    pub = (ROOT / "results" / "h04_published_nmt_test_output.txt").read_text(encoding="utf-8").splitlines()
    tr_src = AKK.joinpath("train.tr").read_text(encoding="utf-8").splitlines()
    tr_ref = AKK.joinpath("train.en").read_text(encoding="utf-8").splitlines()
    model = {}
    for l in (ROOT / "results" / "h08_model.txt").open(encoding="utf-8"):
        if l.strip():
            k, t = l.rstrip("\n").split("\t", 1)
            model[int(k)] = t
    assert len(model) == len(rows), (len(model), len(rows))
    # test ids 0-2 were printed (with their references) while debugging H4 before this sample was drawn: not blind
    rows = [r for r in rows if r["id"] not in (0, 1, 2)]
    print(f"scoring {len(rows)} lines (sample rows with a previously seen reference excluded)")
    # copy baseline: nearest training line by Jaccard (same as H3)
    tr_sets = [set(s.split()) for s in tr_src]
    df = Counter(w for s in tr_sets for w in s)
    index = defaultdict(list)
    for j, s in enumerate(tr_sets):
        for w in s:
            if df[w] <= 2000:
                index[w].append(j)
    def jac(a, b):
        return len(a & b) / len(a | b) if a or b else 0.0
    base = []
    for r in rows:
        q = set(r["src"].split()); cand = Counter()
        for w in sorted(q):
            for j in index.get(w, ()):
                cand[j] += 1
        top = [j for j, _ in sorted(cand.items(), key=lambda x: (-x[1], x[0]))[:300]]
        j = max(top, key=lambda j: (jac(q, tr_sets[j]), -j)) if top else 0
        base.append(tr_ref[j])
    out = {}
    print(f"{'genre':20s} n   copy BLEU/chrF   NMT BLEU/chrF   model BLEU/chrF")
    for g in ("letter", "query-omen-ritual", "legal-admin", "royal", "other", "ALL"):
        idx = [i for i, r in enumerate(rows) if g == "ALL" or r["genre"] == g]
        R = [rows[i]["ref"] for i in idx]
        res = {}
        for name, hyp in (("copy", [base[i] for i in idx]), ("nmt", [pub[rows[i]["id"]] for i in idx]), ("model", [model[rows[i]["k"]] for i in idx])):
            res[name] = {"bleu": corpus_bleu(hyp, R), "chrf": chrf(hyp, R)}
        res["n"] = len(idx)
        out[g] = res
        print(f"{g:20s} {len(idx):3d}   {res['copy']['bleu']:5.1f}/{res['copy']['chrf']:4.1f}      {res['nmt']['bleu']:5.1f}/{res['nmt']['chrf']:4.1f}       {res['model']['bleu']:5.1f}/{res['model']['chrf']:4.1f}")
    per = [chrf([model[r["k"]]], [r["ref"]]) for r in rows]
    out["model_lines_chrf_below_30"] = sum(1 for x in per if x < 30)
    (ROOT / "results" / "h08_blind_200.json").write_text(json.dumps(out, indent=1))
    print("weakest model lines:")
    for i in sorted(range(len(rows)), key=lambda i: per[i])[:8]:
        r = rows[i]
        print(f"  [{r['k']}] chrF {per[i]:.0f} {r['genre']}\n    SRC {r['src'][:150]}\n    REF {r['ref'][:150]}\n    MOD {model[r['k']][:150]}\n    NMT {pub[r['id']][:150]}")


if __name__ == "__main__":
    {"prepare": prepare, "score": score}[sys.argv[1]]()
