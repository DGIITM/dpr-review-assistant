"""Shared types of the API contract. Source codes: S Schedule B/A/D page, D drawing, P PATSC deck,
E cost estimate, C curve report, M main report."""
from typing import Literal

from pydantic import BaseModel

Severity = Literal["critical", "major", "minor", "advisory"]
Status = Literal["pending", "accepted", "dismissed", "evidence"]
SourceCode = Literal["S", "D", "P", "E", "C", "M"]
GapType = Literal["source_missing", "not_assessed", "identity_uncertain", "candidate_omission"]


class Locator(BaseModel):
    text: str  # human label, e.g. "Sch B p.22 · row 7" or "Bridge!B11:H11"
    evidence_id: str | None = None  # resolves via GET /api/evidence/{id}


class Ratio(BaseModel):
    """A count with its denominator. Never shown as a bare percentage."""

    n: int
    d: int


class AuditEntry(BaseModel):
    at: str  # ISO timestamp
    reviewer: str
    text: str
