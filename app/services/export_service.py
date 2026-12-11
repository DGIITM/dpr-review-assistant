"""Exports of the clarification register: Excel (to send), JSON (stable IDs, for integration),
PDF (one-page review summary)."""
import html
import io
import json
from datetime import datetime

import pymupdf
from openpyxl import Workbook
from openpyxl.styles import Alignment, Font, PatternFill

from app.schemas.observation import Observation
from app.schemas.package import Project, RegisterRow

SEV = {"critical": "Critical", "major": "Major", "minor": "Minor", "advisory": "Advisory"}
ORIGIN = {"ai_draft": "AI-drafted, accepted by officer", "template": "Template", "officer_edited": "Edited by officer"}
HEADERS = ["ID", "Chainage", "Asset", "Request to consultant", "Severity", "Evidence", "Status", "Request origin", "Consultant response"]


def to_xlsx(project: Project, rows: list[RegisterRow], reviewer: str) -> bytes:
    wb = Workbook()
    ws = wb.active
    ws.title = "Clarification register"
    ws.append([f"{project.name} · {project.stage} · Rev {project.revision}"])
    ws.append([f"Prepared {datetime.now():%d %b %Y %H:%M} · reviewer: {reviewer} · machine-generated findings accepted by the officer"])
    ws.append([])
    ws.append(HEADERS)
    for c in ws[4]:
        c.font = Font(bold=True, color="FFFFFF")
        c.fill = PatternFill("solid", fgColor="1D1D1F")
    for r in rows:
        ws.append([r.id, r.chainage_text, r.asset, r.request, SEV[r.severity], "; ".join(r.locators), r.status, ORIGIN[r.request_origin], ""])
    for col, width in zip("ABCDEFGHI", (11, 11, 30, 70, 10, 34, 9, 22, 40)):
        ws.column_dimensions[col].width = width
    for row in ws.iter_rows(min_row=5):
        for c in row:
            c.alignment = Alignment(wrap_text=True, vertical="top")
    ws.freeze_panes = "A5"
    buf = io.BytesIO()
    wb.save(buf)
    return buf.getvalue()


def to_json(project: Project, rows: list[RegisterRow]) -> bytes:
    doc = {"package_id": project.package_id, "project": project.name, "revision": project.revision,
           "generated_at": datetime.now().isoformat(timespec="seconds"), "rows": [r.model_dump() for r in rows]}
    return json.dumps(doc, indent=2, ensure_ascii=False).encode("utf-8")


def to_pdf(project: Project, rows: list[RegisterRow], observations: list[Observation], reviewer: str) -> bytes:
    pending = sum(o.state.status == "pending" for o in observations)
    by_sev = {k: sum((o.state.severity_override or o.severity) == k for o in observations) for k in SEV}
    e = html.escape
    body = "".join(
        f"<tr><td>{e(r.id)}</td><td>{e(r.chainage_text)}</td><td>{e(SEV[r.severity])}</td><td><b>{e(r.asset)}.</b> {e(r.request)}</td></tr>" for r in rows
    ) or "<tr><td colspan='4'>No observations accepted yet.</td></tr>"
    page_html = f"""
    <h2 style="font-family:sans-serif">Review summary · {e(project.name)}</h2>
    <p style="font-family:sans-serif;font-size:10px">{e(project.stage)} · Rev {e(project.revision)} · prepared {datetime.now():%d %b %Y %H:%M} by {e(reviewer)}</p>
    <p style="font-family:sans-serif;font-size:10px">Observations: {len(observations)} (Critical {by_sev['critical']} · Major {by_sev['major']} · Minor {by_sev['minor']} · Advisory {by_sev['advisory']}) · pending decision: {pending} · in register: {len(rows)}</p>
    <table style="font-family:sans-serif;font-size:9px;border-collapse:collapse" border="1" cellpadding="3">
      <tr><th>ID</th><th>Chainage</th><th>Severity</th><th>Request to consultant</th></tr>{body}
    </table>
    <p style="font-family:sans-serif;font-size:8px;color:#666">Machine-generated findings are proposals for officer review, not decisions. Prepared for NHAI review; not an official NHAI product.</p>
    """
    rect = pymupdf.paper_rect("a4")
    where = rect + (36, 36, -36, -36)
    story = pymupdf.Story(html=page_html)
    writer_buf = io.BytesIO()
    writer = pymupdf.DocumentWriter(writer_buf)
    more = True
    while more:
        dev = writer.begin_page(rect)
        more, _ = story.place(where)
        story.draw(dev)
        writer.end_page()
    writer.close()
    return writer_buf.getvalue()
