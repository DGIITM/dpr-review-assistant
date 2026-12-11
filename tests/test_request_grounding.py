"""The grounding check that decides whether an LLM draft may replace the template. Synthetic strings only."""
from app.services.request_service import _fact_sheet, grounded, required_values

FACTS = ("Finding: Minor bridge at design chainage 10+500: Span arrangement differs.\n"
         "- Schedule B [Sch B p.1]: 2 × 6 m\n- Cost estimate [Bridge!B2:H2]: 1 × 12 m (differs)\n"
         "Request must ask for: Please confirm the governing span arrangement.")
REQ = ["2 × 6 m", "1 × 12 m"]


def test_faithful_draft_passes():
    ok, why = grounded("At design chainage 10+500, Schedule B states 2 × 6 m while the cost estimate states 1 × 12 m. "
                       "Please confirm the governing span arrangement.", FACTS, REQ)
    assert ok, why


def test_invented_number_is_rejected():
    ok, why = grounded("Schedule B states 2 × 6 m and the estimate 1 × 12 m at 10+500; please confirm within 15 days.", FACTS, REQ)
    assert not ok and "15" in why


def test_dropped_value_is_rejected():
    ok, why = grounded("The span arrangement at 10+500 differs between the cost estimate and the other documents. "
                       "Please confirm the governing span arrangement.", FACTS, REQ)
    assert not ok and "drops" in why


def test_uncited_standard_is_rejected():
    ok, _ = grounded("Schedule B states 2 x 6 m and the estimate 1 x 12 m at 10+500, contrary to the IRC requirements. Please confirm.",
                     FACTS, REQ)
    assert not ok


def test_gap_fact_sheet_has_no_document_rows():
    o = {"asset": "Utility plan", "chainage": None, "chainage_text": "—", "title": "Referenced document not in the package", "kind": "gap",
         "rows": [{"source": "S", "value": "referenced as enclosed", "locator": {"text": "Sch A p.1"}}],
         "gap": {"item": "Utility plan", "referenced_by": "Sch A p.1", "searched": "3 file names"},
         "request_template": "Please submit it."}
    sheet = _fact_sheet(o)
    assert "Documents and what they state" not in sheet and "Referenced by: Sch A p.1" in sheet
    assert required_values(o) == []


def test_llm_offline_keeps_templates(monkeypatch, tmp_path):
    from app.core.config import settings
    from app.services import llm_service, request_service

    async def down(*_a, **_k):
        raise llm_service.LLMUnavailable("Ollama: ConnectError")

    monkeypatch.setattr(llm_service, "generate_response", down)
    monkeypatch.setattr(settings, "RUNTIME_DIR", tmp_path)  # analysis_dir → a scratch drafts cache
    (tmp_path / "analysis").mkdir()
    obs = [{"id": "OBS-1", "kind": "compare", "asset": "Minor bridge", "chainage": 10.5, "title": "Span arrangement differs",
            "rows": [], "request_template": "Please confirm the governing span arrangement."}]
    line = request_service.draft_all(obs, {})
    assert "not reachable" in line and "request_draft" not in obs[0]
