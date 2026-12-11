"""Consultant-request drafts. The LLM only rewords: it sees the observation's structured facts and the
deterministic template, and returns 2-3 sentences. A draft is kept only if it passes a grounding check
(every number in it appears in the facts; no standard or clause the facts do not name); otherwise the
template stays. Drafts are cached by a hash of model + prompt, so an unchanged observation is never
re-drafted. Nothing here decides whether something is a finding."""
import asyncio
import hashlib
import json
import re
import time
from collections.abc import Callable

from app.core.config import settings
from app.services import llm_service
from app.services.extract.normalise import fmt_ch

SYSTEM = ("You draft one formal clarification request from an NHAI reviewing officer to the DPR consultant. "
          "Use only the facts given. Do not add facts, numbers, standards, clauses or reasons. Name the documents and the "
          "values that differ, quoting each value exactly as written. Ask for exactly what the 'Request must ask for' line asks. 2-3 sentences, plain English, "
          "no greeting, no subject line, no sign-off.")

_NUM = re.compile(r"\d+(?:[.,+]\d+)*")
_CODE = re.compile(r"\b(IRC|IS\s*\d|MoRTH|clause|code)\b", re.I)


def _fact_sheet(o: dict) -> str:
    where = o.get("chainage_text") or (f"design chainage {fmt_ch(o['chainage'])}" if o.get("chainage") is not None else "corridor")
    lines = [f"Finding: {o['asset']} at {where}: {o['title']}."]
    if o.get("summary"):
        lines.append(f"Summary: {o['summary']}")
    if o.get("rows") and not o.get("gap"):
        lines.append("Documents and what they state:")
        for r in o["rows"]:
            mark = " (differs)" if r.get("discrepant") else ""
            remark = f"; {r['remark']}" if r.get("remark") else ""
            lines.append(f"- {r.get('source_name') or r['source']} [{r['locator']['text']}]: {r['value']}{remark}{mark}")
    if o.get("gap"):
        g = o["gap"]
        lines.append(f"Missing: {g['item']}. Referenced by: {g['referenced_by']}. Searched: {g['searched']}.")
    lines.append(f"Request must ask for: {o['request_template']}")
    return "\n".join(lines)


def required_values(o: dict) -> list[str]:
    """Values the draft must keep: every distinct stated value of a comparison."""
    if o.get("gap") or o["kind"] == "speed":
        return []
    return list(dict.fromkeys(r["value"] for r in o.get("rows", [])
                              if "not found" not in r["value"] and "context only" not in r.get("remark", "")))


def _norm(text: str) -> str:
    return re.sub(r"\s+", "", text.lower().replace("×", "x"))


def _numbers(text: str) -> set[str]:
    return {n.replace(",", "") for n in _NUM.findall(text)}


def grounded(draft: str, facts: str, required: list[str] = ()) -> tuple[bool, str]:
    """True when the draft adds no number and no standard that the facts lack, and keeps every stated value."""
    if not 40 <= len(draft) <= 900:
        return False, "length"
    lost = [v for v in required if _norm(v) not in _norm(draft)]
    if lost:
        return False, f"drops stated values: {', '.join(lost)}"
    extra = _numbers(draft) - _numbers(facts)
    if extra:
        return False, f"numbers not in the facts: {', '.join(sorted(extra))}"
    if _CODE.search(draft) and not _CODE.search(facts):
        return False, "cites a standard or clause"
    if re.match(r"\s*(dear|subject|to:)", draft, re.I):
        return False, "letter formatting"
    return True, ""


def _key(prompt: str) -> str:
    return hashlib.sha256(f"{llm_service.model_name()}\n{SYSTEM}\n{prompt}".encode()).hexdigest()[:20]


def draft_all(observations: list[dict], source_names: dict[str, str],
              progress: Callable[[int, int], None] | None = None) -> str:
    """Set request_draft on each visible observation that has a template. Returns the run-facts line."""
    targets = [o for o in observations if o.get("request_template") and not o.get("show_when")]
    if not settings.LLM_DRAFTS:
        return "template (deterministic) · LLM drafts off"
    cache_path = settings.analysis_dir / "drafts.json"
    cache = json.loads(cache_path.read_text(encoding="utf-8")) if cache_path.exists() else {}
    drafted, rejected, reachable, t0 = 0, 0, True, time.monotonic()

    async def go() -> None:
        nonlocal drafted, rejected, reachable
        for i, o in enumerate(targets):
            if progress:
                progress(i, len(targets))
            rows = [{**r, "source_name": source_names.get(r["source"], r["source"])} for r in o.get("rows", [])]
            facts = _fact_sheet({**o, "rows": rows})
            k = _key(facts)
            hit = cache.get(k) if "raw" in cache.get(k, {}) else None
            if hit is None and reachable:
                try:
                    text = await llm_service.generate_response(facts, SYSTEM)
                except llm_service.LLMUnavailable:
                    reachable = False  # offline: every remaining observation keeps its template
                    continue
                hit = cache[k] = {"raw": text, "model": llm_service.model_name()}
            if hit is None:
                continue
            ok, why = grounded(hit["raw"], facts, required_values(o))  # re-checked every run, so a stricter rule applies to cached drafts too
            hit["rejected"] = why or None
            if ok:
                o["request_draft"] = hit["raw"]
                drafted += 1
            else:
                rejected += 1
        if progress:
            progress(len(targets), len(targets))

    asyncio.run(go())
    cache_path.write_text(json.dumps(cache, indent=1, ensure_ascii=False), encoding="utf-8")
    where = "local" if settings.LLM_PROVIDER == "ollama" else "cloud"
    if drafted == 0 and not reachable:
        return f"template (deterministic) · {settings.LLM_PROVIDER} not reachable"
    parts = [f"{llm_service.model_name()} via {settings.LLM_PROVIDER} ({where}), wording only",
             f"{drafted} of {len(targets)} drafted"]
    if rejected:
        parts.append(f"{rejected} kept the template (grounding check)")
    if not reachable:
        parts.append("rest template (LLM went offline)")
    secs = time.monotonic() - t0
    parts.append(f"{secs:.0f} s" if secs >= 1 else "from cache")
    return " · ".join(parts)
