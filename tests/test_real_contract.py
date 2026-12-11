"""Real-mode contract: the analysis the pipeline wrote for the package in DATA_DIR fits the API schemas and
every evidence locator resolves. Skipped when there is no real package or no analysis on this machine.

It asserts shapes and invariants only, never package values, so nothing from the confidential package
reaches the repository."""
import os
from pathlib import Path

import pytest

from app.core.config import settings

DATA = Path(os.environ.get("REAL_DATA_DIR") or settings.DATA_DIR)  # the package folder from .env
ANALYSIS = settings.analysis_dir / "analysis.json"

pytestmark = pytest.mark.skipif(not (DATA.exists() and ANALYSIS.exists()),
                                reason="no real package or analysis on this machine (run the pipeline with DATA_MODE=real)")


@pytest.fixture(scope="module")
def real(monkeypatch_module):
    from app.services import evidence_service, package_service as pkg
    monkeypatch_module.setattr(settings, "DATA_MODE", "real")
    monkeypatch_module.setattr(settings, "DATA_DIR", DATA)
    pkg.reload()
    evidence_service.clear_cache()
    yield pkg
    monkeypatch_module.undo()
    pkg.reload()
    evidence_service.clear_cache()


@pytest.fixture(scope="module")
def monkeypatch_module():
    mp = pytest.MonkeyPatch()
    yield mp
    mp.undo()


def test_every_section_fits_its_schema(real):
    real.files(), real.deliverables(), real.housekeeping(), real.corridor(), real.matches(), real.coverage(), real.criteria()
    obs = real.observations()
    assert obs, "a real package should produce observations"
    assert all(real.project_raw().get("synthetic") is False for _ in [0])


def test_every_evidence_id_resolves(real):
    from app.services import evidence_service
    ids = set()
    for o, _ in real.observations():
        ids.update(o.evidence_ids)
        # "(searched)" rows record where nothing was found: they carry no evidence by design
        ids.update(r.locator.evidence_id for r in o.rows if "(searched)" not in r.locator.text and "not found" not in r.value)
        if o.speed:
            ids.update(c.locator.evidence_id for c in o.speed.curves)
    for m in real.matches():
        ids.update(x.locator.evidence_id for x in (m.a, m.b) if x.locator.evidence_id)
    assert ids
    for eid in sorted(ids):
        ev = evidence_service.get_evidence(eid)
        if ev.kind == "page":
            assert evidence_service.render_png(eid)[:4] == b"\x89PNG", eid
            assert all(0 <= v <= 100 for v in ev.bbox), eid
        else:
            assert ev.grid and ev.highlight, eid


def test_uncertain_identities_never_reach_the_queue(real):
    gated = {o.id for o, show_when in real.observations() if show_when}
    for o, show_when in real.observations():
        if o.id in gated:
            assert show_when["match"] in {m.id for m in real.matches()}


def test_coverage_counts_add_up(real):
    for row in real.coverage().rows:
        assert row.agree + row.conflict + row.uncertain + row.not_assessed == row.eligible, row.asset_class


def test_housekeeping_is_not_in_the_queue(real):
    queue_ids = {o.id for o, _ in real.observations()}
    assert not any(h.id in queue_ids for h in real.housekeeping())
