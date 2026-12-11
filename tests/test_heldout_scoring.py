"""Scoring of the team-labelled extraction set, on a synthetic CSV."""
from app.services import eval_service

HEADER = ",".join(eval_service.HELDOUT_COLS)
ROWS = [
    # linked, right structure, right value
    "H001,Minor bridge,10+500,2 × 6 m,Sch B p.1,Cost estimate,2 × 6 m,Bridge!B2:H2,Y,Y,",
    # linked, right structure, value misread
    "H002,Minor bridge,11+000,1 × 12 m,Sch B p.1,Cost estimate,1 × 21 m,Bridge!B3:H3,Y,N,",
    # linked to the wrong structure
    "H003,Minor bridge,12+000,1 × 10 m,Sch B p.1,Cost estimate,1 × 10 m,Bridge!B9:H9,N,N,",
    # tool found nothing, but the structure is there (a miss)
    "H004,Minor bridge,13+000,1 × 8 m,Sch B p.1,Cost estimate,not found,,N,,",
    # tool found nothing, and it truly is absent
    "H005,Minor bridge,14+000,1 × 8 m,Sch B p.1,Cost estimate,not found,,Y,,",
    # not labelled yet: ignored
    "H006,Minor bridge,15+000,1 × 8 m,Sch B p.1,Cost estimate,1 × 8 m,Bridge!B5:H5,,,",
]


def test_scoring(tmp_path, monkeypatch):
    path = tmp_path / "heldout.csv"
    path.write_text("# frozen 2026-01-01; synthetic\n" + HEADER + "\n" + "\n".join(ROWS) + "\n", encoding="utf-8-sig")
    monkeypatch.setattr(eval_service, "heldout_path", lambda: path)
    assert eval_service.heldout_status() == {"frozen_on": "2026-01-01", "rows": 6, "labelled": 5}
    s = eval_service.score_heldout()
    (row,) = s["rows"]
    assert row["precision"] == {"n": 1, "d": 3}  # 3 linked; 1 with the right structure and value
    assert row["recall"] == {"n": 2, "d": 3}  # 2 right links; 1 present but missed
    assert s["false_alerts"] == {"n": 1, "d": 3}


def test_unlabelled_set_is_not_scored(tmp_path, monkeypatch):
    path = tmp_path / "heldout.csv"
    path.write_text("# frozen 2026-01-01\n" + HEADER + "\n" + ROWS[-1] + "\n", encoding="utf-8-sig")
    monkeypatch.setattr(eval_service, "heldout_path", lambda: path)
    assert eval_service.score_heldout() is None
