"""CDLI ATF reader (Sumerian Ur III corpus as distributed by MTAAC: one &P-number per file, '#tr.en:' translation lines).

Yields texts as lists of (line_label, transliteration, translation or None). Comments, structure lines (@obverse …),
'$' state lines and '#'-notes other than translations are skipped.
"""
from __future__ import annotations

import re
from dataclasses import dataclass, field
from pathlib import Path
from typing import Iterator

LINE_RE = re.compile(r"^(\d+[a-z]?(?:'|\.)?[\d\.a-z']*)\.\s+(.*)$")


@dataclass
class Text:
    pid: str
    lang: str
    lines: list[tuple[str, str, str | None]] = field(default_factory=list)   # (label, translit, translation)

    @property
    def translated(self) -> bool:
        return any(t for _, _, t in self.lines)


PLACEHOLDER_RE = re.compile(r"^(?:x+|[\.…,;:\s]*)$", re.I)


def _translation_or_none(s: str) -> str | None:
    """CDLI marks an untranslated line inside a translated text as '#tr.en: xxx' (2,567 such lines in the Ur III corpus)
    or with bare dots; those are not translations and are returned as None."""
    s = s.strip()
    return None if PLACEHOLDER_RE.match(s) else s


def parse_atf(path: Path) -> Text | None:
    pid, lang = path.stem, ""
    lines: list[tuple[str, str, str | None]] = []
    cur: tuple[str, str] | None = None
    for raw in path.read_text(encoding="utf-8", errors="replace").splitlines():
        if raw.startswith("&"):
            pid = raw[1:].split("=")[0].strip()
            continue
        if raw.startswith("#atf: lang"):
            lang = raw.split()[-1]
            continue
        if raw.startswith("#tr.en:"):
            if cur is not None:
                lines.append((cur[0], cur[1], _translation_or_none(raw[len("#tr.en:"):])))
                cur = None
            continue
        if raw.startswith(("#", "$", "@", "=")) or not raw.strip():
            if cur is not None:
                lines.append((cur[0], cur[1], None))
                cur = None
            continue
        m = LINE_RE.match(raw)
        if m:
            if cur is not None:
                lines.append((cur[0], cur[1], None))
            cur = (m.group(1), m.group(2).strip())
    if cur is not None:
        lines.append((cur[0], cur[1], None))
    if not lines:
        return None
    return Text(pid, lang, lines)


def iter_corpus(atf_dir: Path) -> Iterator[Text]:
    for p in sorted(atf_dir.glob("*.atf")):
        t = parse_atf(p)
        if t:
            yield t


# ---- normalisation for matching --------------------------------------------------------------
NUM_RE = re.compile(r"(?:\d+(?:/\d+)?\((?:disz|u|gesz2|gesz'u|szar2|szar'u|asz|ban2|barig|bur3|esze3|iku|sar|asz@c|disz@t|u@c|gesz2@c|ban2@c|disz@f|u@v)\)|\d+/\d+|n\(\w+\))")


def normalise(translit: str, numbers: bool = True) -> str:
    """Strip editorial marks (#, !, ?, [], <>, x), lower-case, and optionally collapse numerals to NUM."""
    s = translit
    s = re.sub(r"\[\.\.\.\]|\.\.\.", " ... ", s)
    s = re.sub(r"[\[\]<>#!?\*]", "", s)
    s = re.sub(r"\(\$.*?\$\)", "", s)
    s = s.lower()
    if numbers:
        s = NUM_RE.sub("NUM", s)
        s = re.sub(r"(NUM\s*)+", "NUM ", s)
    s = re.sub(r"\s+", " ", s).strip()
    return s


def tokens(translit: str) -> list[str]:
    return normalise(translit, numbers=False).split()
