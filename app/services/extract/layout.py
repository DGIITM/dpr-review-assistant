"""The layout profile (app/criteria/layouts.yaml): phrases that identify sections, sheets, slides and columns.

Extractors ask this module instead of hard-coding one consultant's wording, so supporting a new layout is a
configuration change. Matching is case-insensitive; when no pattern matches a header, a close-spelling match
(difflib ratio >= 0.85 on the whole cell) is accepted as a fallback, which absorbs typos such as "Chainge"."""
import difflib
import re
from functools import lru_cache
from pathlib import Path

import yaml

from app.core.config import ROOT_DIR

PROFILE_FILE = ROOT_DIR / "app" / "criteria" / "layouts.yaml"


@lru_cache(maxsize=1)
def profile() -> dict:
    return yaml.safe_load(Path(PROFILE_FILE).read_text(encoding="utf-8"))


def section(*keys: str):
    node = profile()
    for k in keys:
        node = node[k]
    return node


def matches(text: str, patterns) -> bool:
    pats = [patterns] if isinstance(patterns, str) else patterns
    return any(re.search(p, text or "", re.I) for p in pats)


def _plain(p: str) -> str:
    """A readable phrase from a simple pattern ("design\\s+chainage" → "design chainage"), for fuzzy matching."""
    s = re.sub(r"\\s[+*]?|\\.", " ", p)
    s = re.sub(r"\(\?:?|[()^$?+*\[\]|\\]", " ", s)
    return " ".join(s.split()).lower()


def find_col(header: list[str], patterns, avoid: str | None = None, used=()) -> int | None:
    """First header cell matching a pattern (patterns in priority order); then a close-spelling match."""
    pats = [patterns] if isinstance(patterns, str) else list(patterns)
    for p in pats:
        for i, h in enumerate(header):
            if i in used or not h:
                continue
            if re.search(p, h, re.I) and not (avoid and re.search(avoid, h, re.I)):
                return i
    for p in pats:
        target = _plain(p)
        if len(target) < 5:
            continue
        for i, h in enumerate(header):
            if i in used or not h or (avoid and re.search(avoid, h, re.I)):
                continue
            if difflib.SequenceMatcher(None, " ".join(h.lower().split()), target).ratio() >= 0.85:
                return i
    return None


def schedule_b_rule(heading: str, number: str | None):
    """(class or None, proposal) for a Schedule B section heading, 'summary', or None when the section is not read."""
    sb = profile()["schedule_b"]
    body = re.sub(r"^\s*\d{1,2}(?:\.\d{1,2}){0,2}\s*", "", heading or "")
    if re.search(sb["summary"], body, re.I) or (number and number == sb.get("summary_number")):
        return "summary"
    for r in sb["sections"]:
        if re.search(r["pattern"], body, re.I):
            return (r["cls"], r["proposal"])
    hint = sb.get("section_numbers", {}).get(number or "")
    return tuple(hint) if hint else None
