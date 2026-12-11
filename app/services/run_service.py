"""Analysis runs. Real mode runs the pipeline over DATA_DIR in a background thread with true per-file
progress and a measured elapsed time. Mock mode replays per-file progress over the synthetic package so
the running/failed UI states can be shown. Machine facts are always read from this computer."""
import ctypes
import os
import platform
import threading
import time
from datetime import datetime, timezone

from app.schemas.package import Run, RunFacts, RunFile
from app.services import evidence_service, package_service as pkg

STAGES = ["Inventory & text layer", "Extraction", "Cross-source matching", "Checks", "Observations & drafting"]
_lock = threading.Lock()
_state: dict = {"seq": 0, "status": "complete", "started": None, "elapsed": None, "stage": 5, "files": [], "message": "", "last_complete": None}


def machine_summary() -> str:
    cpu = platform.processor() or platform.machine()
    ram = ""
    if os.name == "nt":
        class _MS(ctypes.Structure):
            _fields_ = [("dwLength", ctypes.c_ulong), ("dwMemoryLoad", ctypes.c_ulong), ("ullTotalPhys", ctypes.c_ulonglong),
                        ("ullAvailPhys", ctypes.c_ulonglong), ("ullTotalPageFile", ctypes.c_ulonglong), ("ullAvailPageFile", ctypes.c_ulonglong),
                        ("ullTotalVirtual", ctypes.c_ulonglong), ("ullAvailVirtual", ctypes.c_ulonglong), ("sullAvailExtendedVirtual", ctypes.c_ulonglong)]
        ms = _MS()
        ms.dwLength = ctypes.sizeof(_MS)
        if ctypes.windll.kernel32.GlobalMemoryStatusEx(ctypes.byref(ms)):
            ram = f" · {round(ms.ullTotalPhys / 2**30)} GB RAM"
    return f"{platform.system()} {platform.release()} · {os.cpu_count()} logical CPUs{ram} · offline-capable"


def _facts() -> RunFacts:
    f = pkg.run_facts_raw()
    return RunFacts(files=f["files"], pages=f["pages"], sheets=f["sheets"], slides=f["slides"], machine=machine_summary(),
                    extractor_version=f["extractor_version"], request_drafter=f["request_drafter"], criteria_pack=f["criteria_pack"],
                    **({"ocr": f["ocr"]} if f.get("ocr") else {}))


def run_id(seq: int) -> str:
    return f"{pkg.project_raw()['revision']}-{seq:03d}"


def current() -> Run:
    with _lock:
        s = dict(_state)
        files = [RunFile(**f) for f in s["files"]]
    elapsed = s["elapsed"] if s["status"] != "running" else round(time.monotonic() - s["started_mono"], 1)
    status = s["status"]
    if pkg.is_real() and s["seq"] == 0:  # no run in this server session: report the analysis on disk, if any
        meta = pkg._raw().get("_meta", {})
        status, elapsed = ("complete", meta.get("elapsed_s")) if pkg.has_analysis() else ("never", None)
        msg = "" if pkg.has_analysis() else "No analysis yet for this package. Click Run analysis."
    else:
        msg = s["message"] or ("Synthetic demo package: findings are fixture data, not an analysis." if s["seq"] == 0 else "")
    return Run(id=run_id(s["seq"]), status=status, started_at=s["started"], elapsed_s=elapsed, stage=s["stage"], stage_total=len(STAGES),
               stage_label=STAGES[min(s["stage"], len(STAGES)) - 1] if s["stage"] else "", message=msg, files=files, facts=_facts(),
               last_complete_run=s["last_complete"])


def is_running() -> bool:
    with _lock:
        return _state["status"] == "running"


def reset_session() -> None:
    """After a package switch: report that package's analysis on disk, as at server start."""
    with _lock:
        _state.update(seq=0, status="complete", started=None, elapsed=None, stage=5, files=[], message="", last_complete=None)


def start(simulate_failure: bool = False) -> Run:
    with _lock:
        if _state["status"] == "running":
            return current()
        _state.update(seq=_state["seq"] + 1, status="running", started=datetime.now(timezone.utc).isoformat(timespec="seconds"),
                      started_mono=time.monotonic(), elapsed=None, stage=1, message="",
                      files=[] if pkg.is_real() else [{"name": f.name, "state": "queued", "pct": 0} for f in pkg.files()])
    target = _real_run if pkg.is_real() else _replay
    threading.Thread(target=target, args=() if pkg.is_real() else (simulate_failure,), daemon=True).start()
    return current()


def _progress(name: str, state: str, pct: int) -> None:
    with _lock:
        row = next((f for f in _state["files"] if f["name"] == name), None)
        if row is None:
            _state["files"].append({"name": name, "state": state, "pct": pct})
        else:
            row.update(state=state, pct=pct)
        if state == "reading":
            _state["stage"] = 2


def _stage(n: int, message: str) -> None:
    with _lock:
        _state["stage"] = n
        _state["message"] = message


def _real_run() -> None:
    from app.services import pipeline_service  # heavy imports only when a real run starts

    try:
        pipeline_service.run(progress=_progress, stage=_stage)
    except Exception as exc:  # the officer sees the reason; the last complete analysis stays on screen
        with _lock:
            _state.update(status="failed", elapsed=round(time.monotonic() - _state["started_mono"], 1),
                          message=f"Analysis failed: {type(exc).__name__}: {exc}"[:300])
        return
    pkg.reload()
    evidence_service.clear_cache()
    with _lock:
        _state.update(status="complete", stage=len(STAGES), message="", elapsed=round(time.monotonic() - _state["started_mono"], 1),
                      last_complete=run_id(_state["seq"]))


def _replay(simulate_failure: bool) -> None:
    names = [f.name for f in pkg.files()]
    status = {f.name: f.status for f in pkg.files()}
    for i, name in enumerate(names):
        with _lock:
            _state["stage"] = 1 if i < 3 else 2
            _state["files"][i].update(state="reading", pct=40)
        time.sleep(0.35)
        if simulate_failure and i == len(names) - 2:
            with _lock:
                _state["files"][i].update(state="failed", pct=60)
                _state.update(status="failed", stage=3, elapsed=round(time.monotonic() - _state["started_mono"], 1),
                              message=f"{name}: sheet is password-protected. Findings shown are from the last complete run.")
            return
        with _lock:
            _state["files"][i].update(state="partial" if status[name] != "read" else "read", pct=100)
    for stage in (3, 4, 5):
        with _lock:
            _state["stage"] = stage
        time.sleep(0.6)
    with _lock:
        _state.update(status="complete", elapsed=round(time.monotonic() - _state["started_mono"], 1), last_complete=run_id(_state["seq"]))
