"""Contract tests for the mock API. Run: python -m pytest -q"""
import io
import json
import os
import tempfile

import pytest

_tmp = tempfile.mkdtemp()
os.environ["DATABASE_URL"] = f"sqlite:///{_tmp}/test.db"
os.environ["DATA_MODE"] = "mock"

from fastapi.testclient import TestClient  # noqa: E402

from app.main import app  # noqa: E402

R = {"reviewer": "Test Officer"}


@pytest.fixture(scope="module")
def client():
    with TestClient(app) as c:
        yield c


@pytest.mark.parametrize("path", ["/api/project", "/api/files", "/api/deliverables", "/api/observations", "/api/housekeeping", "/api/corridor",
                                  "/api/matches", "/api/coverage", "/api/revisions", "/api/register", "/api/criteria", "/api/run", "/"])
def test_get_endpoints(client, path):
    assert client.get(path).status_code == 200


def test_uncertain_matches_not_in_queue(client):
    ids = {o["id"] for o in client.get("/api/observations").json()}
    assert "OBS-121" not in ids and "OBS-122" not in ids
    assert "OBS-101" in ids


def test_accept_dismiss_and_audit(client):
    o = client.post("/api/observations/OBS-101/events", json={"action": "accept", **R}).json()
    assert o["state"]["status"] == "accepted" and o["state"]["audit"][-1]["reviewer"] == "Test Officer"
    assert any(r["id"] == "OBS-101" for r in client.get("/api/register").json())
    assert client.post("/api/observations/OBS-102/events", json={"action": "dismiss", **R}).status_code == 422
    o = client.post("/api/observations/OBS-102/events", json={"action": "dismiss", "reason": "Drawing superseded", **R}).json()
    assert o["state"]["status"] == "dismissed"
    o = client.post("/api/observations/OBS-106/events", json={"action": "set_severity", "value": "minor", **R}).json()
    assert o["state"]["severity_override"] == "minor"
    o = client.post("/api/observations/OBS-106/events", json={"action": "edit_request", "value": "Edited text", **R}).json()
    assert o["state"]["request_text"] == "Edited text" and len(o["state"]["audit"]) == 2


def test_match_same_reveals_observation(client):
    client.post("/api/matches/M-01/events", json={"decision": "same", **R})
    ids = {o["id"] for o in client.get("/api/observations").json()}
    assert "OBS-121" in ids and "OBS-122" not in ids
    client.post("/api/matches/M-01/events", json={"decision": "different", **R})
    ids = {o["id"] for o in client.get("/api/observations").json()}
    assert "OBS-122" in ids and "OBS-121" not in ids
    client.post("/api/matches/M-01/events", json={"decision": "clear", **R})


def test_evidence(client):
    o = client.get("/api/observations/OBS-101").json()
    page = client.get(f"/api/evidence/{o['evidence_ids'][0]}").json()
    assert page["kind"] == "page" and len(page["bbox"]) == 4
    png = client.get(page["image_url"])
    assert png.status_code == 200 and png.content[:8] == b"\x89PNG\r\n\x1a\n"
    cells = client.get(f"/api/evidence/{o['evidence_ids'][3]}").json()
    assert cells["kind"] == "cells" and cells["grid"]
    assert client.get("/api/evidence/NOPE.r0").status_code == 404


def test_exports(client):
    from openpyxl import load_workbook
    import pymupdf

    x = client.get("/api/export/xlsx", params=R)
    assert load_workbook(io.BytesIO(x.content)).active["A5"].value == "OBS-101"
    j = json.loads(client.get("/api/export/json").content)
    assert j["rows"][0]["id"] == "OBS-101"
    p = pymupdf.open(stream=client.get("/api/export/pdf").content, filetype="pdf")
    assert p.page_count >= 1


def test_no_fake_evaluation(client):
    assert client.get("/api/coverage").json()["evaluation"] is None


def test_revision_close_only_resolved(client):
    assert client.post("/api/revisions/OBS-R0-004/events", json={"action": "close", **R}).status_code == 200
    assert client.post("/api/revisions/OBS-R0-008/events", json={"action": "close", **R}).status_code == 409


def test_scope_and_deliverable(client):
    assert client.post("/api/project/scope", json={"action": "confirm", **R}).json()["scope_confirmed_by"] == "Test Officer"
    d = client.post("/api/deliverables/DL-08/events", json={"action": "add_to_register", **R}).json()
    assert d["in_register"] is True
