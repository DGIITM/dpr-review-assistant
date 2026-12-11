"""Project, run, files, deliverables, corridor, matches, coverage, revisions, criteria, register, evidence."""
from typing import Literal

from pydantic import BaseModel, Field

from app.schemas.common import Locator, Ratio, Severity, SourceCode


# ---- project / scope -------------------------------------------------------
class Revision(BaseModel):
    id: str
    label: str
    date: str


class Project(BaseModel):
    package_id: str
    name: str
    short_name: str
    mode: str
    stage: str
    design_from: float
    design_to: float
    length_km: float
    revision: str
    revisions: list[Revision]
    chainage_system: str
    criteria_pack_version: str
    synthetic: bool
    scope_confirmed_by: str | None = None


class ScopeEvent(BaseModel):
    action: Literal["confirm", "unconfirm"]
    reviewer: str = Field(min_length=1, max_length=120)


# ---- run -------------------------------------------------------------------
class RunFile(BaseModel):
    name: str
    state: Literal["queued", "reading", "read", "partial", "failed"]
    pct: int


class RunFacts(BaseModel):
    files: int
    pages: int
    sheets: int
    slides: int
    machine: str
    extractor_version: str
    request_drafter: str
    criteria_pack: str
    ocr: str = "not used"  # OCR engine and how many image-only pages it read


class Run(BaseModel):
    id: str
    status: Literal["complete", "running", "failed", "never"]
    started_at: str | None = None
    elapsed_s: float | None = None
    stage: int = 0
    stage_total: int = 5
    stage_label: str = ""
    message: str = ""
    files: list[RunFile] = []
    facts: RunFacts
    last_complete_run: str | None = None


# ---- submission ------------------------------------------------------------
class PackageFile(BaseModel):
    name: str
    type: str
    size: str
    text_layer: Literal["Yes", "Partial", "No", "Partial · OCR", "No · OCR"]
    hash: str
    status: Literal["read", "partial", "unreadable"]
    note: str = ""


class Deliverable(BaseModel):
    id: str
    name: str
    status: Literal["present", "missing", "unreadable", "uncertain"]
    referenced_by: str
    obs_id: str | None = None
    in_register: bool = False


class DeliverableEvent(BaseModel):
    action: Literal["add_to_register", "remove_from_register"]
    reviewer: str = Field(min_length=1, max_length=120)


# ---- corridor --------------------------------------------------------------
class Claim(BaseModel):
    state: Literal["agree", "conflict", "uncertain", "missing"]
    value: str
    locator: str


class CorridorAsset(BaseModel):
    id: str
    chainage: float
    asset_type: str
    claims: dict[str, Claim]  # keyed by lane source code
    obs_id: str | None = None
    position: tuple[float, float] | None = None  # (latitude, longitude) from the alignment KMZ, if the package has one


class CorridorCurve(BaseModel):
    id: str
    chainage: float
    curve_type: Literal["horizontal", "vertical"]
    v_tagged: int
    schedule_d_speed: int
    flagged: bool
    obs_id: str | None = None


class ChainageAnchor(BaseModel):
    design: float
    existing: float
    source: str


class Corridor(BaseModel):
    extent: tuple[float, float]
    lanes: list[SourceCode]
    asset_types: dict[str, str]  # code -> label
    assets: list[CorridorAsset]
    speed_sections: list[tuple[float, float, int]]
    curves: list[CorridorCurve]
    anchors: list[ChainageAnchor]  # empty => existing-chainage view disabled
    alignment: "AlignmentSummary | None" = None  # chainage markers read from the alignment KMZ


class AlignmentSummary(BaseModel):
    file: str
    markers: int
    interval_m: float
    start: float
    end: float
    length_m: float  # along the markers (straight segments)
    design_length_m: float
    agrees: bool  # extent within 20 m of the design extent, no gaps, length within 1 %
    note: str


Corridor.model_rebuild()


# ---- matches ---------------------------------------------------------------
class MatchSide(BaseModel):
    source: SourceCode
    chainage_text: str
    attrs: str
    locator: Locator


class MatchPair(BaseModel):
    id: str
    asset_class: str
    reason: str
    a: MatchSide
    b: MatchSide
    decision: Literal["same", "different", "unsure"] | None = None
    decided_by: str | None = None


class MatchEvent(BaseModel):
    decision: Literal["same", "different", "unsure", "clear"]
    reviewer: str = Field(min_length=1, max_length=120)


# ---- coverage --------------------------------------------------------------
class CoverageRow(BaseModel):
    asset_class: str
    eligible: int
    agree: int
    conflict: int
    uncertain: int
    not_assessed: int


class ExtractionFailure(BaseModel):
    file: str
    reason: str
    locator: str


class EvalRow(BaseModel):
    family: str
    precision: Ratio
    recall: Ratio


class EvalSet(BaseModel):
    name: str  # "Engineer-confirmed" or "Synthetic tests" — never merged
    description: str
    rows: list[EvalRow]
    false_alerts: Ratio
    locator_hits: Ratio
    false_alerts_label: str = "False alerts on clean controls"
    locator_label: str = "Evidence locator lands on correct region"


class Evaluation(BaseModel):
    run_on: str
    sets: list[EvalSet]


class OcrPage(BaseModel):
    file: str
    page: int  # 1-based
    chars: int  # characters recognised
    confidence: float | None = None  # mean Tesseract word confidence, 0-100


class Coverage(BaseModel):
    rows: list[CoverageRow]
    failures: list[ExtractionFailure]
    ocr_pages: list[OcrPage] = []  # pages without a text layer that were read by OCR
    evaluation: Evaluation | None = None  # None until a real evaluation run exists
    held_out_frozen_on: str | None = None
    held_out_labelled: Ratio | None = None  # held-out extraction set: rows labelled / rows frozen


# ---- revisions -------------------------------------------------------------
class RevisionItem(BaseModel):
    id: str
    kind: Literal["resolved", "persists", "new", "reopened", "cannot"]
    asset: str
    attribute: str
    before: str
    before_locator: str
    after: str
    after_locator: str
    earlier_decision: str
    note: str = ""
    closed_by: str | None = None


class RevisionDiff(BaseModel):
    from_rev: Revision
    to_rev: Revision
    items: list[RevisionItem]


class RevisionEvent(BaseModel):
    action: Literal["close", "reopen"]
    reviewer: str = Field(min_length=1, max_length=120)


# ---- criteria --------------------------------------------------------------
class Rule(BaseModel):
    id: str
    text: str
    clause: str
    edition: str
    effective: str
    wording: Literal["shall", "should"]
    version: str
    verified: str = ""  # where and how the clause was checked against the published text
    used_by: list[str] = []


class CriteriaPack(BaseModel):
    version: str
    review_status: str
    rules: list[Rule]


# ---- register --------------------------------------------------------------
class RegisterRow(BaseModel):
    id: str
    chainage_text: str
    asset: str
    request: str
    request_origin: Literal["ai_draft", "template", "officer_edited"]
    severity: Severity
    locators: list[str]
    status: str
    kind: Literal["observation", "deliverable"]


# ---- evidence --------------------------------------------------------------
class Evidence(BaseModel):
    id: str
    source: SourceCode
    source_name: str
    label: str  # the value as cited
    locator: str
    discrepant: bool = False
    kind: Literal["page", "cells"]
    # page evidence
    image_url: str | None = None
    page_size: tuple[float, float] | None = None
    bbox: tuple[float, float, float, float] | None = None  # [top, left, width, height] in % of page
    # cell evidence
    sheet: str | None = None
    grid: list[list[str]] | None = None
    highlight: tuple[int, int, int, int] | None = None  # [r0, c0, r1, c1] inclusive, into grid


class PackageEntry(BaseModel):
    """A DPR package the desk can review (package library). `location` is relative to the project folder."""
    id: str
    name: str
    location: str
    source: Literal["folder", "upload", "demo"]
    files: int
    size_mb: float
    active: bool
    analysed: bool


class PackageSelect(BaseModel):
    id: str
