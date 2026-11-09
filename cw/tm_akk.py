"""Template memory for Neo-Assyrian archival Akkadian (ATAE backlog), built from the Akkademia parallel lines.

Akkadian legal/administrative lines are formulaic ("NA₄.KIŠIB PN", "IGI PN", "kas-pu ga-mur ta-din", dates), and names
carry determinatives ({1} {m} {f} {MI₂} {d} {URU} {KUR} {ID₂}), so masking is deterministic. Levels as in cw/tm.py:
L0 verbatim copy, L1 numbers substituted, L2 numbers and names substituted (only when every name in the line has a
rendering learned from the translated pairs). Lines that match nothing go to the model.
"""
from __future__ import annotations

import re
from collections import Counter, defaultdict
from dataclasses import dataclass

SUB = str.maketrans("₀₁₂₃₄₅₆₇₈₉", "0123456789")
NAME_DET = ("{1}-", "{m}-", "{f}-", "{MI₂}-", "{MI2}-", "{URU}-", "{KUR}-", "{ID₂}-", "{ID2}-", "{d}-")
NUM_TOK = re.compile(r"^\d+(?:/\d+)?$")
ENG_NUM = re.compile(r"(?<![\w/])(\d+/\d+|\d+)(st|nd|rd|th)?(?![\w/])")


def clean(s: str) -> str:
    s = re.sub(r"^P\d+\.\S+:\s*", "", s)
    s = s.translate(SUB)
    s = re.sub(r"\s+", " ", s).strip()
    return s


def is_name(tok: str) -> bool:
    return tok.startswith(NAME_DET)


def number_groups(toks: list[str]) -> tuple[list[str], list[str]]:
    """Collapse digit runs with 'me' (hundred) / 'lim' (thousand) into one value; return (skeleton tokens, values)."""
    out, vals = [], []
    i = 0
    while i < len(toks):
        t = toks[i]
        m = re.fullmatch(r"(\d+)-me-(\d+)", t)
        if m:
            out.append("N"); vals.append(str(int(m.group(1)) * 100 + int(m.group(2)))); i += 1
            continue
        if NUM_TOK.match(t):
            if "/" in t:
                out.append("N"); vals.append(t); i += 1
                continue
            v = int(t)
            j = i + 1
            while j + 1 < len(toks) and toks[j] in ("me", "lim") and NUM_TOK.match(toks[j + 1]) and "/" not in toks[j + 1]:
                v = v * (100 if toks[j] == "me" else 1000) + int(toks[j + 1]); j += 2
            if j < len(toks) and toks[j] in ("me", "lim"):
                v = v * (100 if toks[j] == "me" else 1000); j += 1
            out.append("N"); vals.append(str(v)); i = j
            continue
        out.append(t); i += 1
    return out, vals


@dataclass
class Template:
    text: str
    pid: str


class MemoryAkk:
    def __init__(self):
        self.verbatim: dict[str, list[tuple[str, str]]] = defaultdict(list)
        self.l1: dict[str, list[Template]] = defaultdict(list)
        self.l2: dict[str, list[Template]] = defaultdict(list)
        self.name_dict: dict[str, Counter] = defaultdict(Counter)
        self.stats = Counter()

    @staticmethod
    def _simplify(s: str) -> str:
        import unicodedata
        s = unicodedata.normalize("NFKD", s)
        s = "".join(c for c in s if not unicodedata.combining(c)).lower()
        return re.sub(r"[^a-z0-9]", "", s.replace("š", "s").replace("ṣ", "s").replace("ṭ", "t").replace("ḫ", "h"))

    @staticmethod
    def _name_core(tok: str) -> str:
        """{1}-{d}-PA—še-zib -> 'PA—še-zib' pieces used for fuzzy matching against English words."""
        t = re.sub(r"\{[^}]*\}-?", "", tok)
        return t

    def _find_name(self, text: str, tok: str, used: set):
        core = self._name_core(tok)
        parts = [p for p in re.split(r"[—\-]", core) if p]
        if not parts:
            return None
        # candidate English words: capitalised words (names) not yet used; match on the syllabic parts of the name
        best = None
        for m in re.finditer(r"[A-ZŠṢṬḪ][\w'’ʾ\-—]*", text):
            if any(a <= m.start() < b for a, b in used):
                continue
            w = m.group(0).rstrip(",;.:")
            sw = self._simplify(w)
            score = sum(1 for p in parts if len(self._simplify(p)) >= 2 and self._simplify(p) in sw)
            if score and (best is None or score > best[0]):
                best = (score, m.start(), w)
        if best and best[0] >= max(1, len(parts) // 2):
            return best[1], best[2]
        return None

    def add(self, pid: str, src: str, eng: str):
        c = clean(src)
        self.verbatim[c].append((pid, eng))
        toks = c.split()
        sk, vals = number_groups(toks)
        en = [n for n, _ in ENG_NUM.findall(eng)] if False else [m.group(1) for m in ENG_NUM.finditer(eng)]
        if en != vals:
            self.stats["num_misaligned"] += 1
            return
        out, i, pos = [], 0, 0
        for m in ENG_NUM.finditer(eng):
            i += 1
            out.append(eng[pos:m.start()]); out.append(f"{{O{i}}}" if m.group(2) else f"{{N{i}}}"); pos = m.end()
        out.append(eng[pos:])
        tmpl = "".join(out)
        key1 = " ".join(sk)
        self.l1[key1].append(Template(tmpl, pid))
        names = [t for t in toks if is_name(t)]
        if not names:
            return
        text, used, ok = tmpl, set(), True
        for j, tok in enumerate(names, 1):
            hit = self._find_name(text, tok, used)
            if hit is None:
                ok = False
                break
            s0, w = hit
            ph = f"{{P{j}}}"
            text = text[:s0] + ph + text[s0 + len(w):]
            used.add((s0, s0 + len(ph)))
            self.name_dict[tok][w] += 1
        if ok:
            key2 = " ".join("PN" if is_name(t) else t for t in sk)
            self.l2[key2].append(Template(text, pid))
        else:
            self.stats["name_misaligned"] += 1

    @staticmethod
    def _vote(entries, exclude=None):
        c = Counter(t.text for t in entries if t.pid != exclude)
        if not c:
            return None, 0, 0
        text, n = c.most_common(1)[0]
        return text, n, sum(c.values())

    def translate(self, src: str, exclude: str | None = None) -> dict:
        c = clean(src)
        v = [(p, e) for p, e in self.verbatim.get(c, []) if p != exclude]
        if v:
            cnt = Counter(e for _, e in v)
            e, n = cnt.most_common(1)[0]
            return {"translation": e, "level": "L0", "support": n, "agree": n / len(v)}
        toks = c.split()
        sk, vals = number_groups(toks)
        text, n, total = self._vote(self.l1.get(" ".join(sk), []), exclude)
        if text is not None:
            return {"translation": self._fill(text, vals, {}), "level": "L1", "support": n, "agree": n / total}
        names = [t for t in toks if is_name(t)]
        if names and all(t in self.name_dict for t in names):
            key2 = " ".join("PN" if is_name(t) else t for t in sk)
            text, n, total = self._vote(self.l2.get(key2, []), exclude)
            if text is not None:
                ren = {f"P{j}": self.name_dict[t].most_common(1)[0][0] for j, t in enumerate(names, 1)}
                return {"translation": self._fill(text, vals, ren), "level": "L2", "support": n, "agree": n / total}
        return {"translation": None, "level": None}

    @staticmethod
    def _fill(text, vals, names):
        def ordinal(n):
            k = int(n) if n.isdigit() else None
            if k is None:
                return n
            if 10 <= k % 100 <= 20:
                return f"{k}th"
            return f"{k}{ {1: 'st', 2: 'nd', 3: 'rd'}.get(k % 10, 'th') }"
        def rep(m):
            kind, i = m.group(1), int(m.group(2))
            if kind == "N":
                return vals[i - 1] if i <= len(vals) else m.group(0)
            if kind == "O":
                return ordinal(vals[i - 1]) if i <= len(vals) else m.group(0)
            return names.get(f"P{i}", m.group(0))
        return re.sub(r"\{([NOP])(\d+)\}", rep, text)
