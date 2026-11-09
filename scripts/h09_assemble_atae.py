"""H9 — Assemble the model's translations of the ATAE backlog, validate them, and put them next to the published model's.

Inputs: data/akkadian/atae_batches/batch_NN.txt (the 21,592 untranslated lines of 1,311 Neo-Assyrian archival texts, grouped by
text), results/atae_model/batch_NN.tsv (one row per line: ID, translation, flag — written by model instances that read
each whole text; see data/akkadian/atae_batches/INSTRUCTIONS.md), data/akkadian/published/atae_nmt_output.txt (the output of
Gutherz et al.'s model on the same lines, from their repository's fairseq log).

Outputs: results/atae_draft_translations.tsv (ID, transliteration, model translation, flag, tier, published NMT output),
results/h09_summary.json, results/h09_check_sample.tsv (300 rows stratified by flag, with empty verdict columns).

Tiers: A = flag ok and the line is a recognised formula (seal / witness / date / penalty clause) — the model and the
formulae agree; B = flag ok, free text; C = damaged or uncertain.

Usage: PYTHONPATH=. python3 scripts/h09_assemble_atae.py [--check]   (--check only validates the batch files)
"""
from __future__ import annotations

import glob
import json
import random
import re
import sys
from collections import Counter
from pathlib import Path

from cw.metrics import chrf

ROOT = Path(__file__).resolve().parent.parent
FORMULA = re.compile(r"^(Seal of|Fingernail of|Witness:|Month |A total of|The money is paid|That .* (is|are) purchased|Any revocation|Whoever in the future|He shall contest|he shall return|eponym year|at the disposal of|belonging to)", re.I)


def load_batches():
    src_rows, out_rows, problems = [], {}, []
    for bf in sorted(glob.glob(str(ROOT / "data" / "akkadian" / "atae_batches" / "batch_*.txt"))):
        name = Path(bf).stem
        ids = []
        for line in open(bf, encoding="utf-8"):
            if line.startswith("#") or not line.strip():
                continue
            lid, body = line.rstrip("\n").split("\t", 1)
            ids.append(lid); src_rows.append((lid, body))
        of = ROOT / "results" / "atae_model" / f"{name}.tsv"
        if not of.exists():
            problems.append(f"{name}: missing output"); continue
        rows = [l.rstrip("\n").split("\t") for l in open(of, encoding="utf-8") if l.strip()]
        if [r[0] for r in rows] != ids:
            problems.append(f"{name}: id mismatch ({len(rows)} rows vs {len(ids)} ids)"); continue
        bad = [r[0] for r in rows if len(r) != 3 or not r[1].strip() or r[2] not in ("ok", "damaged", "uncertain")]
        if bad:
            problems.append(f"{name}: {len(bad)} malformed rows, e.g. {bad[:3]}")
        for r in rows:
            out_rows[r[0]] = (r[1].strip(), r[2] if len(r) > 2 else "")
    return src_rows, out_rows, problems


def main():
    src_rows, out_rows, problems = load_batches()
    print(f"{len(src_rows)} source lines; translated {len(out_rows)}; problems: {len(problems)}")
    for p in problems:
        print("  ", p)
    if "--check" in sys.argv:
        return
    nmt = (ROOT / "data" / "akkadian" / "published" / "atae_nmt_output.txt").read_text(encoding="utf-8").splitlines()
    src_all = (ROOT / "data" / "akkadian" / "published" / "atae_for_translation.tr").read_text(encoding="utf-8").splitlines()
    nmt_of = {re.match(r"^(\S+?):", s).group(1): nmt[i] for i, s in enumerate(src_all)}
    tiers, flags = Counter(), Counter()
    agree = []
    rows = []
    for lid, body in src_rows:
        if lid not in out_rows:
            continue
        tr, flag = out_rows[lid]
        flags[flag] += 1
        tier = "C" if flag != "ok" else ("A" if FORMULA.match(tr) else "B")
        tiers[tier] += 1
        n = nmt_of.get(lid, "")
        rows.append((lid, body, tr, flag, tier, n))
        if flag == "ok":
            agree.append(chrf([n], [tr]))
    with (ROOT / "results" / "atae_draft_translations.tsv").open("w", encoding="utf-8") as fh:
        fh.write("id\ttransliteration\tmodel_translation\tflag\ttier\tpublished_nmt_output\n")
        for r in rows:
            fh.write("\t".join(r) + "\n")
    deg = sum(1 for r in rows if not re.search(r"[A-Za-z]", r[5]))
    low = sum(1 for a in agree if a < 30)
    summary = {"lines": len(rows), "texts": len({r[0].rsplit('.', 1)[0] for r in rows}), "flags": dict(flags), "tiers": dict(tiers),
               "nmt_outputs_without_letters": deg, "nmt_vs_model_chrf_mean_on_ok_lines": sum(agree) / len(agree) if agree else None,
               "nmt_vs_model_chrf_below_30_on_ok_lines": low, "ok_lines": len(agree)}
    (ROOT / "results" / "h09_summary.json").write_text(json.dumps(summary, indent=1))
    print(json.dumps(summary, indent=1))
    # ---- two objective checks that need no judge ---------------------------------------------------------------
    # (1) formula recognition: a line that begins with a witness / seal / fingernail / month sign has one right opening
    import unicodedata
    sub = str.maketrans("₀₁₂₃₄₅₆₇₈₉", "0123456789")
    def simp(x):
        x = unicodedata.normalize("NFKD", x.translate(sub))
        x = "".join(c for c in x if not unicodedata.combining(c)).lower()
        x = x.replace("š", "s").replace("ṣ", "s").replace("ṭ", "t").replace("ḫ", "h").replace("ʾ", "").replace("'", "")
        x = re.sub(r"[^a-z]", "", x)
        return re.sub(r"(.)\1+", r"\1", x)           # collapse doubled letters (a-am -> am, long vowels, geminates)
    def lev(a, b):
        prev = list(range(len(b) + 1))
        for i, ca in enumerate(a, 1):
            cur = [i]
            for j, cb in enumerate(b, 1):
                cur.append(min(prev[j] + 1, cur[j - 1] + 1, prev[j - 1] + (ca != cb)))
            prev = cur
        return prev[-1]
    openers = [(r"^IGI \{", "witness"), (r"^(\{NA4\}-|NA4\.)KIŠIB ", "seal"), (r"^ṣu-pur ", "fingernail"), (r"^(\{ITI\}-|ITI\.)", "month")]
    form = {name: [0, 0, 0] for _, name in openers}          # n, model ok, nmt ok
    syl = [0, 0, 0]                                           # n, model ok, nmt ok
    for lid, body, tr, flag, tier, n in rows:
        b = body.translate(sub)
        for rx, name in openers:
            if re.search(rx, b):
                form[name][0] += 1
                form[name][1] += name in tr.lower()
                form[name][2] += name in n.lower()
        # (2) syllabic-name fidelity: 'IGI {m}-a-dir-ha-am' — a name spelled only with syllables must come out as those syllables
        m = re.fullmatch(r"IGI \{(?:m|1)\}-([a-zšṣṭḫʾ0-9\-]+)", b.strip())
        if m and "x" not in m.group(1).split("-"):
            target = simp(m.group(1))
            if len(target) >= 4:
                syl[0] += 1
                def name_of(t):
                    t = re.sub(r"^\s*Witness:?\s*", "", t.strip(), flags=re.I)
                    return simp(re.split(r"[,;.(]", t)[0])
                syl[1] += lev(name_of(tr), target) <= 1
                syl[2] += lev(name_of(n), target) <= 1
    # (3) self-consistency: identical source lines (>= 3 occurrences, flag ok) should receive the same translation
    from collections import defaultdict
    grp = defaultdict(list)
    for lid, body, tr, flag, tier, n in rows:
        if flag == "ok":
            grp[body.strip()].append(re.sub(r"[^a-z0-9]", "", tr.lower()))
    rep = {k: v for k, v in grp.items() if len(v) >= 3}
    tot = sum(len(v) for v in rep.values())
    summary["self_consistency"] = {"distinct_repeated_lines": len(rep), "lines": tot,
                                   "model_modal_share": (sum(Counter(v).most_common(1)[0][1] for v in rep.values()) / tot) if tot else None}
    summary["formula_opening_correct"] = {k: {"n": v[0], "model": v[1], "nmt": v[2]} for k, v in form.items()}
    summary["syllabic_witness_names"] = {"n": syl[0], "model_faithful": syl[1], "nmt_faithful": syl[2]}
    (ROOT / "results" / "h09_summary.json").write_text(json.dumps(summary, indent=1))
    print("formula openings (n, model, NMT):", {k: tuple(v) for k, v in form.items()})
    print(f"syllabically spelled witness names rendered faithfully: model {syl[1]}/{syl[0]}, NMT {syl[2]}/{syl[0]}")
    rng = random.Random(2027)
    with (ROOT / "results" / "h09_check_sample.tsv").open("w", encoding="utf-8") as fh:
        fh.write("id\ttransliteration\tmodel_translation\tflag\ttier\tpublished_nmt_output\tchecker_verdict\tchecker_note\n")
        for t, k in (("A", 100), ("B", 120), ("C", 80)):
            pool = [r for r in rows if r[4] == t]
            for r in rng.sample(pool, min(k, len(pool))):
                fh.write("\t".join(r) + "\t\t\n")
    print("wrote results/atae_draft_translations.tsv and results/h09_check_sample.tsv")


if __name__ == "__main__":
    main()
