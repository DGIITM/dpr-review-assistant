"""Render the submission documents (docs/*.md) to PDF via headless Chrome.

    python scripts/build_docs.py            # → runtime/submission/docs/*.pdf (deck.md → 16:9 slides;
                                            #   its screenshots are read from runtime/submission/deck_shots/)

Needs the `markdown` package (requirements.txt) and Google Chrome (or set CHROME=<path>)."""
import os
import subprocess
import sys
from pathlib import Path

import markdown

ROOT = Path(__file__).resolve().parents[1]
DOCS = ["concept_note", "technical_documentation", "demo_video_script", "api_contract", "deck"]
SLIDE_MARK = "<!-- slide -->"
DECK_CSS = """
@page{size:1280px 720px;margin:0}
body{margin:0;font:21px/1.45 'Segoe UI',Arial,sans-serif;color:#1d1d1f}
.slide{width:1280px;height:720px;box-sizing:border-box;padding:44px 64px 36px;overflow:hidden;page-break-after:always;position:relative;display:flex;flex-direction:column}
.slide:last-child{page-break-after:auto}
.slide::after{content:'DPR Review Assistant · NHAI Hackathon 8.0';position:absolute;left:64px;bottom:14px;font-size:12px;color:#86868b}
h1{font-size:36px;margin:0 0 18px;letter-spacing:-.3px} h2{font-size:24px;font-weight:500;color:#424245;margin:0 0 18px}
ul{margin:0;padding-left:24px} li{margin:0 0 10px} ol{padding-left:28px} ol li{margin:0 0 12px}
.cols{display:grid;grid-template-columns:1fr 1fr;gap:44px} .cols3{display:grid;grid-template-columns:1fr 1fr 1fr;gap:36px;font-size:19px}
table{border-collapse:collapse;width:100%} td,th{border-bottom:1px solid #d2d2d7;padding:8px 6px;text-align:left;font-size:18px} th{color:#424245;font-weight:600}
.slide p:has(>img){margin:0} .slide p>img{display:block;max-width:100%;max-height:560px;margin:0 auto;border:1px solid #d2d2d7;border-radius:8px;box-shadow:0 4px 18px rgba(0,0,0,.08)}
.note{color:#424245;font-size:17px;margin-top:auto;padding-top:12px;border-top:1px solid #e8e8ed}
.title{margin:auto 0} .title h1{font-size:52px;margin-bottom:14px} .title h2{font-size:28px}
.foot{position:absolute;left:64px;right:64px;bottom:40px;font-size:15px;color:#6e6e73}
code{font-family:Consolas,monospace;background:#f5f5f7;padding:0 4px;border-radius:4px}
strong{color:#0b4f9c}
"""
CSS = """
@page{size:A4;margin:16mm 15mm}
body{font:10.5pt/1.45 'Segoe UI',Arial,sans-serif;color:#1d1d1f}
h1{font-size:20pt;margin:0 0 6px} h2{font-size:14pt;margin:20px 0 6px;border-bottom:2px solid #1d1d1f;padding-bottom:2px;page-break-after:avoid}
h3{font-size:11.5pt;margin:14px 0 4px;page-break-after:avoid}
table{border-collapse:collapse;width:100%;margin:8px 0;page-break-inside:avoid} th,td{border:1px solid #d2d2d7;padding:4px 7px;text-align:left;vertical-align:top;font-size:9.5pt}
th{background:#f5f5f7}
code{font-family:Consolas,monospace;font-size:9pt;background:#f5f5f7;padding:0 3px;border-radius:3px}
pre{background:#f5f5f7;padding:8px;border-radius:6px;font-size:7.4pt;line-height:1.25;overflow:hidden;page-break-inside:avoid} pre code{background:none;padding:0;font-size:inherit}
blockquote{margin:10px 0;padding:8px 12px;background:#f5f9ff;border-left:3px solid #0066cc}
hr{border:none;border-top:1px solid #d2d2d7;margin:14px 0}
em{color:#424245}
"""


def chrome() -> str:
    for c in [os.environ.get("CHROME", ""), r"C:/Program Files/Google/Chrome/Application/chrome.exe",
              r"C:/Program Files (x86)/Google/Chrome/Application/chrome.exe", "/usr/bin/google-chrome", "/usr/bin/chromium"]:
        if c and Path(c).exists():
            return c
    sys.exit("Chrome not found: set CHROME=<path>")


def main() -> None:
    out = ROOT / "runtime" / "submission" / "docs"
    out.mkdir(parents=True, exist_ok=True)
    for name in DOCS:
        md = (ROOT / "docs" / f"{name}.md").read_text(encoding="utf-8")
        ext = ["tables", "fenced_code", "sane_lists", "md_in_html"]
        if name == "deck":
            slides = [markdown.markdown(part, extensions=ext) for part in md.split(SLIDE_MARK)]
            body, css = "".join(f'<section class="slide">{s}</section>' for s in slides), DECK_CSS
        else:
            body, css = markdown.markdown(md, extensions=ext), CSS
        html_path = out / f"{name}.html"
        html_path.write_text(f'<!DOCTYPE html><html><head><meta charset="utf-8"><style>{css}</style></head><body>{body}</body></html>', encoding="utf-8")
        pdf = out / f"{name}.pdf"
        subprocess.run([chrome(), "--headless=new", "--disable-gpu", "--no-pdf-header-footer", f"--print-to-pdf={pdf}", html_path.resolve().as_uri()],
                       check=True, capture_output=True, timeout=180)
        html_path.unlink()
        print(f"{pdf.stat().st_size / 1e3:7.0f} kB  {pdf}")


if __name__ == "__main__":
    main()
