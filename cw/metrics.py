"""Translation metrics, standard library only.

corpus_bleu  — corpus BLEU-4 following sacreBLEU's defaults: the '13a' tokenizer (re-implemented below from sacreBLEU's
               TokenizerV13a/TokenizerRegexp), case-sensitive, brevity penalty, geometric mean of n-gram precisions.
               The add-one smoothing is only applied when a corpus-level n-gram match count is zero, which never happens
               for the corpora here, so corpus scores equal sacreBLEU 'exp'/'none' smoothing.
chrf         — corpus chrF2 as in Popović 2015 / sacreBLEU chrF (character n-grams 1..6, whitespace removed,
               beta = 2, case-sensitive; precision and recall averaged over orders before the F-score).

Both take lowercase=True to reproduce the case-insensitive variant used in the first run of this repo.
"""
from __future__ import annotations

import math
import re
from collections import Counter

_13A = [
    (re.compile(r"([\{-\~\[-\` -\&\(-\+\:-\@\/])"), r" \1 "),
    (re.compile(r"([^0-9])([\.,])"), r"\1 \2 "),
    (re.compile(r"([\.,])([^0-9])"), r" \1 \2"),
    (re.compile(r"([0-9])(-)"), r"\1 \2 "),
]


def tok(s: str, lowercase: bool = False) -> list[str]:
    """sacreBLEU 13a tokenisation."""
    line = s.replace("<skipped>", "").replace("-\n", "").replace("\n", " ")
    if "&" in line:
        line = line.replace("&quot;", '"').replace("&amp;", "&").replace("&lt;", "<").replace("&gt;", ">")
    line = f" {line} "
    for rx, repl in _13A:
        line = rx.sub(repl, line)
    if lowercase:
        line = line.lower()
    return line.split()


def _ngrams(ws, n):
    return Counter(tuple(ws[i:i + n]) for i in range(len(ws) - n + 1))


def corpus_bleu(hyps: list[str], refs: list[str], max_n: int = 4, lowercase: bool = False) -> float:
    match = [0] * max_n
    total = [0] * max_n
    hyp_len = ref_len = 0
    for h, r in zip(hyps, refs):
        hw, rw = tok(h, lowercase), tok(r, lowercase)
        hyp_len += len(hw); ref_len += len(rw)
        for n in range(1, max_n + 1):
            hn, rn = _ngrams(hw, n), _ngrams(rw, n)
            match[n - 1] += sum(min(c, rn[g]) for g, c in hn.items())
            total[n - 1] += max(0, len(hw) - n + 1)
    if hyp_len == 0:
        return 0.0
    logp = 0.0
    for n in range(max_n):
        m, t = match[n], total[n]
        if t == 0:
            return 0.0
        if m == 0:
            m, t = 1.0, t + 1.0
        logp += math.log(m / t)
    bp = 1.0 if hyp_len > ref_len else math.exp(1 - ref_len / hyp_len)
    return 100 * bp * math.exp(logp / max_n)


def chrf(hyps: list[str], refs: list[str], n: int = 6, beta: float = 2.0, lowercase: bool = False) -> float:
    prec = rec = 0.0
    cnt = 0
    for order in range(1, n + 1):
        m = th = tr = 0
        for h, r in zip(hyps, refs):
            hs, rs = h.replace(" ", ""), r.replace(" ", "")
            if lowercase:
                hs, rs = hs.lower(), rs.lower()
            hn = Counter(hs[i:i + order] for i in range(len(hs) - order + 1))
            rn = Counter(rs[i:i + order] for i in range(len(rs) - order + 1))
            m += sum(min(c, rn[g]) for g, c in hn.items())
            th += sum(hn.values()); tr += sum(rn.values())
        if th and tr:
            prec += m / th; rec += m / tr; cnt += 1
    if not cnt:
        return 0.0
    p, r = prec / cnt, rec / cnt
    if p + r == 0:
        return 0.0
    return 100 * (1 + beta ** 2) * p * r / (beta ** 2 * p + r)
