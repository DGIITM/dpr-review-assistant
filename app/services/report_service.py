"""Sample outputs for the submission: a findings report (HTML + PDF), a findings workbook and JSON.

Every finding lists each document's value with its locator (document, page, table row, sheet cell or
drawing sheet) and the evidence itself: the page region with the value boxed, or the cell grid with the
row highlighted. Findings are shown as the machine raised them, pending officer review; nothing here is an
officer or engineer decision. Output goes to runtime/sample_outputs/ (gitignored: it holds package values).
"""
import base64
import html
import io
import json
import subprocess
from datetime import date
from pathlib import Path

import openpyxl
from openpyxl.styles import Alignment, Font, PatternFill
from PIL import Image, ImageDraw

from app.core.config import settings
from app.services import evidence_service, package_service as pkg

SEV = {"critical": "Critical", "major": "Major", "minor": "Minor", "advisory": "Advisory"}
SRC_NAME = {"S": "Schedule", "D": "P&P drawing", "P": "PATSC deck", "E": "Cost estimate", "C": "Curve report", "M": "Main report"}
CHROME = [Path(r"C:/Program Files/Google/Chrome/Application/chrome.exe"), Path(r"C:/Program Files (x86)/Google/Chrome/Application/chrome.exe"),
          Path("/usr/bin/google-chrome"), Path("/usr/bin/chromium")]
e = html.escape


def out_dir() -> Path:
    return settings.package_runtime / "sample_outputs"


def _head(o) -> str:
    return f"{o.asset} @ {pkg.fmt_ch(o.chainage)}" if o.chainage is not None and o.kind != "speed" else o.asset


def _evidence_html(eid: str) -> str:
    try:
        ev = evidence_service.get_evidence(eid)
    except Exception:  # noqa: BLE001 - a missing tile is reported, not fatal
        return ""
    cap = f'<div class="cap"><b>{e(ev.source_name)}</b> · {e(ev.locator)}<br><span>{e(ev.label)}</span></div>'
    if ev.kind == "page":
        im = Image.open(io.BytesIO(evidence_service.render_png(eid))).convert("RGB")
        if ev.bbox:
            top, left, w, h = ev.bbox
            W, H = im.size
            box = (left / 100 * W - 4, top / 100 * H - 4, (left + w) / 100 * W + 4, (top + h) / 100 * H + 4)
            ImageDraw.Draw(im).rectangle(box, outline=(200, 30, 30) if ev.discrepant else (0, 102, 204), width=4)
            if H > 1.2 * W:  # a whole schedule page: keep a readable band around the value
                band = 0.32 * H
                y0 = max(0, min(H - band, (box[1] + box[3]) / 2 - band / 2))
                im = im.crop((0, int(y0), W, int(y0 + band)))
        im.thumbnail((820, 620))
        buf = io.BytesIO()
        im.save(buf, "JPEG", quality=62, optimize=True)
        return f'<figure><img src="data:image/jpeg;base64,{base64.b64encode(buf.getvalue()).decode()}">{cap}</figure>'
    r0, c0, r1, c1 = ev.highlight or (-1, -1, -1, -1)
    rows = []
    for r, row in enumerate(ev.grid or []):
        cells = "".join(f'<td class="{"hl" if r0 <= r <= r1 and c0 <= c <= c1 else ""}">{e(str(v))}</td>' for c, v in enumerate(row))
        rows.append(f'<tr class="{"hd" if r == 0 else ""}">{cells}</tr>')
    return f'<figure class="cells"><table>{"".join(rows)}</table>{cap}</figure>'


def _finding_html(o) -> str:
    req = o.request_draft or o.request_template
    origin = "AI-drafted wording (passed the grounding check); edit before issuing" if o.request_draft else "Template wording"
    parts = [f'<section class="finding"><div class="fh"><span class="sev {o.severity}">{SEV[o.severity]} · suggested</span>'
             f'<span class="id">{o.id}</span><h3>{e(_head(o))} · {e(o.title)}</h3></div>',
             f'<p class="basis"><b>Basis for severity:</b> {e(o.severity_basis)}. <b>Rule:</b> {e(o.rule_id or "—")}. '
             f'<b>Requirement:</b> {e(o.requirement)} <i>{e(o.requirement_source)}</i></p>']
    if o.rows:
        trs = "".join(f'<tr class="{"bad" if r.discrepant else ""}"><td>{e(SRC_NAME.get(r.source, r.source))}</td><td>{e(r.chainage_text or o.chainage_text or pkg.fmt_ch(o.chainage))}</td>'
                      f'<td class="v">{"⚠ " if r.discrepant else ""}{e(r.value)}</td><td>{e(r.remark)}</td><td class="loc">{e(r.locator.text)}</td></tr>' for r in o.rows)
        parts.append(f'<table class="rows"><tr><th>Document</th><th>Chainage</th><th>{e(o.attribute or "Value")}</th><th>Remarks</th><th>Where (locator)</th></tr>{trs}</table>')
    if o.gap:
        g = o.gap
        parts.append(f'<table class="rows"><tr><th>Missing</th><th>Referenced by</th><th>Where we looked</th><th>Suggested action</th></tr>'
                     f'<tr><td>{e(g.item)}</td><td class="loc">{e(g.referenced_by)}</td><td>{e(g.searched)}</td><td>{e(g.action)}</td></tr></table>')
    if o.speed:
        sp = o.speed
        trs = "".join(f'<tr><td>{c.id}</td><td>{pkg.fmt_ch(c.pvi if c.pvi is not None else c.start)}</td>'
                      + (f'<td>R {c.radius_m:g} m</td><td>R min @ {sp.required_speed}: {c.r_min_required_m or "—"} m</td>' if c.radius_m is not None
                         else f'<td>{c.crest_sag} K {c.k_value:g}</td><td>K req @ {sp.required_speed}: {c.k_required or "—"}</td>')
                      + f'<td>{c.v_tagged} km/h</td><td class="loc">{e(c.locator.text)}</td></tr>' for c in sp.curves)
        irc = o.rule_id == "R-09"
        if irc:
            trs = "".join(f'<tr><td>{c.id}</td><td>{pkg.fmt_ch(c.start)}</td><td>R {c.radius_m:g} m</td><td>Table 2.6: {c.r_min_required_m:g} m'
                          f' (curve report applies {c.r_min_tagged_m or "—"} m)</td><td>{c.v_tagged} km/h</td><td class="loc">{e(c.locator.text)}</td></tr>' for c in sp.curves)
        parts.append(f'<table class="rows"><tr><th>Curve</th><th>Chainage</th><th>Value</th><th>Required ({"IRC:SP:84-2019" if irc else "package&#39;s own table"})</th><th>Tagged V</th><th>Where</th></tr>{trs}'
                     + (f'<tr><td colspan="6">IRC:SP:84-2019 §2.9.4 Table 2.6: desirable minimum 400 m, absolute minimum 250 m (plain and rolling terrain)</td></tr></table>' if irc else
                        f'<tr><td colspan="6">Schedule D requires {sp.required_speed} km/h here · <span class="loc">{e(sp.schedule_ref.text)}</span></td></tr></table>'))
    ids = list(dict.fromkeys(o.evidence_ids + [r.locator.evidence_id for r in o.rows if "(searched)" not in r.locator.text and "not found" not in r.value]))[:4]
    figs = "".join(_evidence_html(i) for i in ids)
    if figs:
        parts.append(f'<div class="ev">{figs}</div>')
    parts.append(f'<div class="req"><b>Suggested request to the consultant</b> <span class="origin">{origin}</span><p>{e(req)}</p></div></section>')
    return "".join(parts)


CSS = """
body{font:10.5pt/1.4 'Segoe UI',Arial,sans-serif;color:#1d1d1f;margin:0}
.page{padding:18mm 14mm}
h1{font-size:20pt;margin:0 0 4px} h2{font-size:14pt;margin:22px 0 8px;border-bottom:2px solid #1d1d1f;padding-bottom:3px}
h3{font-size:11.5pt;margin:0;display:inline}
.sub{color:#6e6e73} .note{background:#fff8e6;border:1px solid #f0d58a;padding:8px 10px;border-radius:6px;margin:10px 0}
table{border-collapse:collapse;width:100%;margin:6px 0} th,td{border:1px solid #d2d2d7;padding:3px 6px;text-align:left;vertical-align:top;font-size:9pt}
th{background:#f5f5f7} .loc{font-family:Consolas,monospace;color:#0055aa;font-size:8.5pt} .v{font-family:Consolas,monospace}
tr.bad td.v{color:#b3261e;font-weight:600}
.finding{border:1px solid #d2d2d7;border-radius:8px;padding:10px 12px;margin:12px 0;page-break-inside:avoid}
.fh{display:flex;gap:10px;align-items:baseline;flex-wrap:wrap} .id{font-family:Consolas,monospace;color:#6e6e73}
.sev{font-weight:700;font-size:9pt;padding:1px 8px;border-radius:10px} .sev.major{background:#fff1e6;color:#b25000} .sev.minor{background:#f1f1f4;color:#424245}
.sev.critical{background:#fde8e6;color:#8c1d18}
.basis{font-size:9pt;color:#424245;margin:6px 0}
.ev{display:grid;grid-template-columns:1fr 1fr;gap:8px;margin-top:6px} figure{margin:0;border:1px solid #e5e5ea;border-radius:6px;overflow:hidden;break-inside:avoid}
figure img{width:100%;display:block} .cap{font-size:8.5pt;padding:4px 6px;background:#fafafa} .cap span{font-family:Consolas,monospace;color:#424245}
figure.cells table{margin:0} figure.cells td{font-family:Consolas,monospace;font-size:7.5pt;max-width:120px;overflow:hidden;white-space:nowrap}
figure.cells tr.hd td{background:#f5f5f7;font-weight:600} td.hl{background:#dbeafe;border-color:#0066cc}
.req{background:#f5f9ff;border-left:3px solid #0066cc;padding:6px 10px;margin-top:8px} .req p{margin:4px 0 0} .origin{font-size:8.5pt;color:#6e6e73;margin-left:6px}
.kpi{display:flex;gap:10px;flex-wrap:wrap} .kpi div{border:1px solid #d2d2d7;border-radius:8px;padding:6px 12px} .kpi b{font-size:15pt;display:block}
"""


def build(pdf: bool = True) -> Path:
    out = out_dir()
    out.mkdir(parents=True, exist_ok=True)
    project, facts = pkg.project_raw(), pkg.run_facts_raw()
    obs = [o for o, sw in pkg.observations() if not sw]
    obs.sort(key=lambda o: ({"critical": 0, "major": 1, "minor": 2, "advisory": 3}[o.severity], o.rule_id or "", o.chainage or 0))
    cov, hk, dl, matches = pkg.coverage(), pkg.housekeeping(), pkg.deliverables(), pkg.matches()
    meta = pkg._raw().get("_meta", {})
    n = {s: sum(1 for o in obs if o.severity == s) for s in SEV}

    summary_rows = "".join(f'<tr><td class="id">{o.id}</td><td>{SEV[o.severity]}</td><td>{e(o.rule_id or "")}</td><td>{e(_head(o))}</td>'
                           f'<td>{e(o.title)}</td><td>{e(o.summary)}</td></tr>' for o in obs)
    cov_rows = "".join(f"<tr><td>{e(r.asset_class)}</td><td>{r.eligible}</td><td>{r.agree}</td><td>{r.conflict}</td><td>{r.uncertain}</td><td>{r.not_assessed}</td></tr>" for r in cov.rows)
    ev_html = ""
    if cov.evaluation:
        for s in cov.evaluation.sets:
            rows = "".join(f"<tr><td>{e(r.family)}</td><td>{r.precision.n} / {r.precision.d}</td><td>{r.recall.n} / {r.recall.d}</td></tr>" for r in s.rows)
            ev_html += (f"<h3>{e(s.name)}</h3><p class='sub'>{e(s.description)}</p><table><tr><th>Check family</th><th>Precision</th><th>Recall</th></tr>{rows}</table>"
                        f"<p>{e(s.false_alerts_label)}: <b>{s.false_alerts.n} / {s.false_alerts.d}</b> · {e(s.locator_label)}: <b>{s.locator_hits.n} / {s.locator_hits.d}</b></p>")
    hk_rows = "".join(f"<tr><td>{e(h.text)}</td><td class='loc'>{e(h.locator)}</td></tr>" for h in hk)
    dl_rows = "".join(f"<tr><td>{e(d.name)}</td><td>{d.status}</td><td class='loc'>{e(d.referenced_by)}</td></tr>" for d in dl)
    m_rows = "".join(f"<tr><td class='id'>{m.id}</td><td>{e(m.asset_class)}</td><td>{e(m.reason)}</td><td class='loc'>{e(m.a.locator.text)} · {e(m.a.attrs)}</td>"
                     f"<td class='loc'>{e(m.b.locator.text)} · {e(m.b.attrs)}</td></tr>" for m in matches)

    doc = f"""<!DOCTYPE html><html><head><meta charset="utf-8"><title>Findings report · {e(project['name'])}</title><style>{CSS}</style></head><body><div class="page">
<h1>DPR review: machine findings for officer review</h1>
<div class="sub">{e(project['name'])} · {e(project.get('mode', ''))} · Design Ch {pkg.fmt_ch(project['design_from'])} → {pkg.fmt_ch(project['design_to'])} · {e(project['stage'])} Rev {e(project['revision'])} · generated {date.today().isoformat()}</div>
<div class="note"><b>Status of these findings.</b> Every item below was raised by the DPR Review Assistant from the package as received. Each is a <b>proposal pending officer review</b>: severity is suggested, no finding has been confirmed by an engineer, and no code clause is cited unless stated. Every value carries its locator, and the evidence images box the value on the source page.</div>
<div class="kpi"><div><b>{len(obs)}</b>findings</div><div><b>{n['major']}</b>Major</div><div><b>{n['minor']}</b>Minor</div><div><b>{len(matches)}</b>uncertain identities for officer decision</div><div><b>{len(hk)}</b>housekeeping items</div>
<div><b>{facts['files']}</b>files · {facts['pages']} pages · {facts['sheets']} sheets · {facts['slides']} slides</div><div><b>{meta.get('analysis_s', meta.get('elapsed_s', '—'))} s</b>analysis time on a laptop</div></div>
<h2>1. Findings at a glance</h2><table><tr><th>ID</th><th>Severity</th><th>Rule</th><th>Asset</th><th>Finding</th><th>Documents</th></tr>{summary_rows}</table>
<h2>2. Findings with evidence</h2>{''.join(_finding_html(o) for o in obs)}
<h2>3. Uncertain identities (Match review)</h2><p class="sub">Near-chainage or compatible-class pairs. They never become findings until an officer decides "same" or "different".</p>
<table><tr><th>ID</th><th>Class</th><th>Why uncertain</th><th>Schedule B</th><th>Other document</th></tr>{m_rows}</table>
<h2>4. Submission completeness</h2><table><tr><th>Deliverable referenced in the schedules</th><th>Status</th><th>Referenced by</th></tr>{dl_rows}</table>
<h2>5. Housekeeping (not in the engineering queue)</h2><table><tr><th>Item</th><th>Where</th></tr>{hk_rows}</table>
<h2>6. What was checked (coverage)</h2><table><tr><th>Class</th><th>Eligible</th><th>Agree</th><th>Conflict</th><th>Uncertain</th><th>Not assessed</th></tr>{cov_rows}</table>
<p class="sub">Extraction failures recorded: {len(cov.failures)} (listed on the Coverage screen; never hidden). Request drafting: {e(facts['request_drafter'])}. Criteria pack {e(facts['criteria_pack'])}.</p>
<h2>7. Measured accuracy</h2>{ev_html or '<p>Not yet measured.</p>'}<p class="sub">Engineer-confirmed accuracy: pending (no engineer review available).</p>
</div></body></html>"""
    html_path = out / "findings_report.html"
    html_path.write_text(doc, encoding="utf-8")
    _workbook(obs, out / "findings.xlsx")
    (out / "findings.json").write_text(json.dumps([o.model_dump(exclude={"state", "match_items"}) for o in obs], indent=1, ensure_ascii=False), encoding="utf-8")
    if pdf:
        chrome = next((c for c in CHROME if c.exists()), None)
        if chrome:
            subprocess.run([str(chrome), "--headless=new", "--disable-gpu", "--no-pdf-header-footer", f"--print-to-pdf={out / 'findings_report.pdf'}",
                            html_path.resolve().as_uri()], check=False, capture_output=True, timeout=180)
    return out


def _workbook(obs, path: Path) -> None:
    wb = openpyxl.Workbook()
    ws = wb.active
    ws.title = "Findings"
    head = ["ID", "Severity (suggested)", "Rule", "Asset", "Chainage", "Finding", "Document", "Value", "Differs", "Remarks", "Locator", "Request to consultant", "Request origin", "Latitude", "Longitude"]
    ws.append(head)
    for c in ws[1]:
        c.font, c.fill = Font(bold=True), PatternFill("solid", fgColor="EEEEF2")
    for o in obs:
        req, origin = (o.request_draft, "AI-drafted (grounded)") if o.request_draft else (o.request_template, "Template")
        rows = [(SRC_NAME.get(r.source, r.source), r.value, "yes" if r.discrepant else "", r.remark, r.locator.text) for r in o.rows]
        if o.speed:
            rows = [("Curve report", f"{c.id} V {c.v_tagged}" + (f" R {c.radius_m:g}" if c.radius_m else f" K {c.k_value:g}"), "", "", c.locator.text) for c in o.speed.curves]
        if o.gap:
            rows = [("Schedules", "referenced as enclosed", "", o.gap.searched, o.gap.referenced_by)]
        for i, r in enumerate(rows):
            ws.append([o.id, SEV[o.severity], o.rule_id, o.asset, o.chainage_text or pkg.fmt_ch(o.chainage), o.title, *r,
                       req if i == 0 else "", origin if i == 0 else "",
                       o.position[0] if o.position and i == 0 else None, o.position[1] if o.position and i == 0 else None])
    for col, w in zip("ABCDEFGHIJKLMNO", (9, 10, 6, 22, 11, 34, 14, 16, 7, 26, 34, 70, 16, 11, 11)):
        ws.column_dimensions[col].width = w
    for row in ws.iter_rows(min_row=2):
        for c in row:
            c.alignment = Alignment(wrap_text=True, vertical="top")
    ws.freeze_panes = "A2"
    wb.save(path)
