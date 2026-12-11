from typing import Literal

from pydantic import BaseModel, Field, model_validator

from app.schemas.common import AuditEntry, GapType, Locator, Severity, SourceCode, Status


class SourceRow(BaseModel):
    source: SourceCode
    value: str
    remark: str = ""
    locator: Locator
    discrepant: bool = False
    chainage_text: str | None = None  # only when this source states a different chainage


class MatchItem(BaseModel):
    mark: Literal["yes", "no", "partial", "na"]
    text: str


class Gap(BaseModel):
    gap_type: GapType
    item: str
    referenced_by: str
    searched: str
    action: str


class SpeedCurve(BaseModel):
    id: str
    locator: Locator
    v_tagged: int  # design speed the curve report assigns
    # horizontal
    start: float | None = None
    end: float | None = None
    radius_m: float | None = None
    r_min_tagged_m: float | None = None
    r_min_required_m: float | None = None  # at the Schedule D speed
    # vertical
    pvi: float | None = None
    crest_sag: Literal["crest", "sag"] | None = None
    k_value: float | None = None
    k_required: float | None = None  # at the Schedule D speed


class SpeedDetail(BaseModel):
    curve_type: Literal["horizontal", "vertical"]
    window: tuple[float, float]
    sections: list[tuple[float, float, int]]  # Schedule D [from, to, V]
    curves: list[SpeedCurve]
    schedule_ref: Locator  # the Schedule D row that sets the required speed
    required_speed: int


class ObservationState(BaseModel):
    status: Status = "pending"
    severity_override: Severity | None = None
    request_text: str | None = None  # officer-edited request; None = use draft
    audit: list[AuditEntry] = []


class Observation(BaseModel):
    id: str
    kind: Literal["compare", "speed", "gap"]
    severity: Severity  # machine-suggested
    severity_basis: str
    asset: str
    asset_type: str
    chainage: float | None = None
    chainage_text: str | None = None  # used when chainage is None ("Corridor", "—")
    position: tuple[float, float] | None = None  # (latitude, longitude) from the alignment KMZ, when the package has one
    title: str
    family: Literal["Cross-source", "Count", "Arithmetic", "Design speed", "Completeness", "Standards (IRC)"]
    sources: list[SourceCode]
    summary: str
    triggers_grouped: int | None = None
    match_basis: str
    attribute: str | None = None
    rows: list[SourceRow] = []
    match_items: list[MatchItem] = []
    requirement: str
    requirement_source: str
    rule_id: str | None = None
    request_draft: str | None = None  # AI-drafted text; None = template only
    request_template: str
    gap: Gap | None = None
    speed: SpeedDetail | None = None
    origin: Literal["auto", "officer_confirmed_match"] = "auto"
    related_match: str | None = None
    evidence_ids: list[str] = []
    state: ObservationState = Field(default_factory=ObservationState)

    @model_validator(mode="after")
    def _kind_payload(self):
        if self.kind == "gap" and self.gap is None:
            raise ValueError("gap observation needs a gap block")
        if self.kind == "speed" and self.speed is None:
            raise ValueError("speed observation needs a speed block")
        return self


class ObservationEvent(BaseModel):
    action: Literal["accept", "dismiss", "need_evidence", "reopen", "set_severity", "edit_request", "remark"]
    reviewer: str = Field(min_length=1, max_length=120)
    reason: str | None = None
    value: str | None = None
    remark: str | None = None

    @model_validator(mode="after")
    def _required_fields(self):
        if self.action == "dismiss" and not (self.reason and self.reason.strip()):
            raise ValueError("a dismissal needs a reason")
        if self.action == "set_severity" and self.value not in ("critical", "major", "minor", "advisory"):
            raise ValueError("severity must be critical, major, minor or advisory")
        if self.action == "edit_request" and not (self.value and self.value.strip()):
            raise ValueError("edited request text is empty")
        return self


class HousekeepingItem(BaseModel):
    id: str
    text: str
    locator: str
