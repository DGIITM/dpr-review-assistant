"""Alignment KMZ (Google Earth export of the CAD alignment): the chainage markers.

The export carries one point per chainage label ("216+700", "216+800", …) plus the CAD linework. Only the
chainage markers are used:
- the alignment's chainage extent and marker continuity (cross-checked against Schedule B's design extent);
- the length along the markers (sum of straight segments, so slightly short on curves);
- a position (latitude, longitude) for any design chainage, interpolated between markers, so every
  structure in the exports can be placed on a map.

Marker labels are CAD text placed beside the centreline, so marker-to-marker distances are not used as a
check on their own (they scatter by several metres); only extent, continuity and overall length are."""
import math
import re
import zipfile
from dataclasses import dataclass
from pathlib import Path

from app.services.extract.normalise import parse_chainage

_PLACEMARK = re.compile(r"<Placemark>\s*<name>([^<]*)</name>.*?<Point>\s*<coordinates>\s*([-\d.]+),([-\d.]+)", re.S)


@dataclass
class Alignment:
    markers: list[tuple[float, float, float]]  # (chainage km, longitude, latitude), ascending chainage
    gaps: list[tuple[float, float]]  # marker pairs further apart than the usual interval
    interval_m: float
    length_m: float  # along the markers

    @property
    def start(self) -> float:
        return self.markers[0][0]

    @property
    def end(self) -> float:
        return self.markers[-1][0]

    def position(self, ch: float) -> tuple[float, float] | None:
        """(latitude, longitude) at design chainage `ch`, or None outside the markers."""
        m = self.markers
        if not m or ch < m[0][0] - 1e-6 or ch > m[-1][0] + 1e-6:
            return None
        lo, hi = 0, len(m) - 1
        while hi - lo > 1:
            mid = (lo + hi) // 2
            if m[mid][0] <= ch:
                lo = mid
            else:
                hi = mid
        a, b = m[lo], m[hi]
        t = 0.0 if b[0] == a[0] else (ch - a[0]) / (b[0] - a[0])
        return round(a[2] + t * (b[2] - a[2]), 6), round(a[1] + t * (b[1] - a[1]), 6)


def _metres(a, b) -> float:
    r = 6371008.8
    p1, p2 = math.radians(a[2]), math.radians(b[2])
    h = math.sin((p2 - p1) / 2) ** 2 + math.cos(p1) * math.cos(p2) * math.sin(math.radians(b[1] - a[1]) / 2) ** 2
    return 2 * r * math.asin(math.sqrt(h))


def extract(path: Path) -> Alignment | None:
    with zipfile.ZipFile(path) as z:
        kml_name = next((n for n in z.namelist() if n.lower().endswith(".kml")), None)
        if not kml_name:
            return None
        kml = z.read(kml_name).decode("utf-8", "replace")
    pts = {}
    for m in _PLACEMARK.finditer(kml):
        ch = parse_chainage(m.group(1))
        lon, lat = float(m.group(2)), float(m.group(3))
        if ch is not None and (lon or lat):
            pts.setdefault(round(ch, 3), (ch, lon, lat))
    markers = sorted(pts.values())
    if len(markers) < 2:
        return None
    steps = sorted(round((b[0] - a[0]) * 1000, 1) for a, b in zip(markers, markers[1:]))
    interval = steps[len(steps) // 2]
    gaps = [(a[0], b[0]) for a, b in zip(markers, markers[1:]) if (b[0] - a[0]) * 1000 > interval * 1.5 + 1]
    length = sum(_metres(a, b) for a, b in zip(markers, markers[1:]))
    return Alignment(markers=markers, gaps=gaps, interval_m=interval, length_m=round(length, 1))
