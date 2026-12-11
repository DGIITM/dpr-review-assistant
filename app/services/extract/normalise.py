"""Normalisers shared by every extractor: chainage, span arrangement and structure class.

Kept free of package-specific values; unit tests use synthetic strings only."""
import re

# canonical structure classes → display label
CLASS_LABEL = {
    "MJB": "Major bridge",
    "MNB": "Minor bridge",
    "CSY": "Canal syphon",
    "BOX": "Box culvert",
    "HPC": "Pipe culvert",
    "VUP": "Vehicular underpass",
    "LVUP": "Light vehicular underpass",
    "SVUP": "Small vehicular underpass",
    "PUP": "Pedestrian underpass",
    "FOB": "Foot over bridge",
    "FLY": "Flyover",
    "ROB": "Road over bridge",
}

# ordered: the first pattern that matches wins, so specific names come before generic ones
_ALIASES: list[tuple[str, str]] = [
    (r"\bS\.?\s*V\.?\s*U\.?\s*P\b|small\s+vehicular", "SVUP"),
    (r"\bL\.?\s*V\.?\s*U\.?\s*P\b|light\s+vehicular", "LVUP"),
    (r"\bV\.?\s*U\.?\s*P\b|vehicular\s+under", "VUP"),
    (r"\bP\.?\s*U\.?\s*P\b|pedestrian\s+under|cattle\s+under", "PUP"),
    (r"\bF\.?\s*O\.?\s*B\b|foot\s*over", "FOB"),
    (r"fly\s*over", "FLY"),
    (r"\bR\.?\s*O\.?\s*B\b|road\s+over\s+(?:rail|bridge)", "ROB"),
    (r"canal\s+s[yh]{1,2}[iy]?ph?on|s[hy]{1,2}phone?", "CSY"),
    (r"\bM\.?\s*J\.?\s*B\b|major\s+bridge|viaduct", "MJB"),
    (r"\bM\.?\s*N\.?\s*B\b|minor\s+bridge", "MNB"),
    (r"box\s*culvert|^\s*box(\s+cu\w*)?\s*$|\bB\.?\s*C\b|slab\s+culvert", "BOX"),  # incl. callouts clipped at a sheet edge
    (r"pipe\s*culvert|\bH\.?\s*P\.?\s*C\b|hume\s+pipe\s+culvert", "HPC"),
]

_CH = re.compile(r"(?<![\d.])(\d{1,3})\s*\+\s*(\d{3})(?:\.\d+)?(?!\d)")
_SPAN = re.compile(r"(\d{1,2})\s*(?:nos?\.?\s*)?[x×*]\s*(\d{1,3}(?:\.\d{1,3})?)\s*(?:m\b)?", re.IGNORECASE)


def structure_class(text: str | None) -> str | None:
    """Map any spelling of a structure type to its canonical class code, or None."""
    if not text:
        return None
    t = str(text).strip()
    for pat, code in _ALIASES:
        if re.search(pat, t, re.IGNORECASE):
            return code
    return None


_KM = re.compile(r"\s*(?:km\.?|ch\.?)?\s*(\d{1,3}\.\d{3})\s*(?:km)?\s*", re.I)


def parse_chainage(value) -> float | None:
    """'31+240' → 31.24 km. Integers ≥ 1000 are metres (31240 → 31.24). Returns None if absent."""
    if value is None:
        return None
    if isinstance(value, (int, float)) and not isinstance(value, bool):
        return round(value / 1000, 3) if value >= 1000 else round(float(value), 3)
    m = _CH.search(str(value))
    if not m:
        # a cell that is only a kilometre value: "31.240", "Km 31.240", "31.240 km" (three decimals = metres)
        k = _KM.fullmatch(str(value))
        return round(float(k.group(1)), 3) if k else None
    return round(int(m.group(1)) + int(m.group(2)) / 1000, 3)


def find_chainages(text: str) -> list[float]:
    return [round(int(a) + int(b) / 1000, 3) for a, b in _CH.findall(text or "")]


Span = tuple[tuple[int, float], ...]


def parse_span(value, first_only: bool = False) -> Span | None:
    """'2X6m' → ((2, 6.0),); '4 x 30.00 + 4 x 35.00' → ((4, 30.0), (4, 35.0)). None if nothing is printed.

    first_only: take only the first arrangement in the text (used when later numbers in the same
    row are other columns, e.g. '2 x 7.0 14.0 33.0 2 x 11.1' where '2 x 11.1' is a width)."""
    if value is None:
        return None
    text = str(value)
    parts: list[tuple[int, float]] = []
    for i, m in enumerate(_SPAN.finditer(text)):
        if i and (first_only or not re.match(r"\s*\+\s*$", text[prev_end:m.start()])):
            break
        n, length = int(m.group(1)), float(m.group(2))
        if n == 0 or length == 0:
            break
        parts.append((n, length))
        prev_end = m.end()
    return tuple(parts) or None


def span_text(span: Span | None) -> str:
    if not span:
        return "not stated"
    return " + ".join(f"{n} × {length:g} m" for n, length in span)


def span_total(span: Span | None) -> float | None:
    return round(sum(n * length for n, length in span), 2) if span else None


def _multiset(span: Span, tol: float) -> list[tuple[float, int]]:
    """Spans as (length, count), lengths within tol merged: '4x30 + 4x35 + 4x30' == '4x35 + 8x30'."""
    out: list[list] = []
    for n, length in sorted(span, key=lambda x: x[1]):
        if out and abs(out[-1][0] - length) <= tol:
            out[-1][1] += n
        else:
            out.append([length, n])
    return [(length, n) for length, n in out]


def same_span(a: Span | None, b: Span | None, tol: float = 0.05) -> bool:
    if not (a and b):
        return False
    ma, mb = _multiset(a, tol), _multiset(b, tol)
    return len(ma) == len(mb) and all(x[1] == y[1] and abs(x[0] - y[0]) <= tol for x, y in zip(ma, mb))


def fmt_ch(c: float | None) -> str:
    """Chainage in km → '31+240'."""
    if c is None:
        return "—"
    km = int(c + 1e-6)
    m = round((c - km) * 1000)
    if m == 1000:
        km, m = km + 1, 0
    return f"{km}+{m:03d}"
