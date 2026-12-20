"""Render writeup/SOLUTION.md to writeup/SOLUTION.pdf with headless Edge or Chrome."""

from __future__ import annotations

import os
import shutil
import subprocess
import tempfile
from pathlib import Path

import markdown
from pypdf import PdfReader

ROOT = Path(__file__).resolve().parents[1]
WRITEUP = ROOT / "writeup"
SOURCE = WRITEUP / "SOLUTION.md"
STYLESHEET = WRITEUP / "writeup.css"
DIAGRAM = WRITEUP / "AGENT_FLOW.svg"
PDF_OUT = WRITEUP / "SOLUTION.pdf"
EXPECTED_PAGES = 3


def find_browser() -> Path:
    """Locate Edge or Chrome; EDGE_PATH overrides the search."""

    override = os.environ.get("EDGE_PATH")
    candidates: list[Path] = [Path(override)] if override else []
    candidates.extend(
        [
            Path(r"C:\Program Files (x86)\Microsoft\Edge\Application\msedge.exe"),
            Path(r"C:\Program Files\Microsoft\Edge\Application\msedge.exe"),
            Path(r"C:\Program Files\Google\Chrome\Application\chrome.exe"),
            Path(r"C:\Program Files (x86)\Google\Chrome\Application\chrome.exe"),
        ]
    )
    for name in ("msedge", "google-chrome", "chromium", "chromium-browser", "chrome"):
        found = shutil.which(name)
        if found:
            candidates.append(Path(found))
    for candidate in candidates:
        if candidate.exists():
            return candidate
    raise SystemExit("No Edge or Chrome found; set EDGE_PATH to the executable.")


def main() -> None:
    source = SOURCE.read_text(encoding="utf-8")
    body = markdown.markdown(
        source,
        extensions=["tables", "fenced_code", "sane_lists"],
    )
    svg_uri = DIAGRAM.resolve().as_uri()
    body = body.replace('src="AGENT_FLOW.svg"', f'src="{svg_uri}"')
    css = STYLESHEET.read_text(encoding="utf-8")
    html = (
        "<!doctype html><html><head><meta charset='utf-8'>"
        f"<style>{css}</style></head><body>{body}</body></html>"
    )
    browser = find_browser()
    with tempfile.TemporaryDirectory() as temp_dir:
        html_path = Path(temp_dir) / "solution_preview.html"
        html_path.write_text(html, encoding="utf-8")
        if PDF_OUT.exists():
            PDF_OUT.unlink()
        subprocess.run(
            [
                str(browser),
                "--headless=new",
                "--disable-gpu",
                "--no-pdf-header-footer",
                "--print-to-pdf-no-header",
                f"--print-to-pdf={PDF_OUT}",
                html_path.resolve().as_uri(),
            ],
            check=False,
            capture_output=True,
        )
    if not PDF_OUT.exists():
        raise SystemExit("PDF was not produced; check the browser path and flags.")
    reader = PdfReader(str(PDF_OUT))
    pages = len(reader.pages)
    print(f"words={len(source.split())} pages={pages} bytes={PDF_OUT.stat().st_size}")
    if pages != EXPECTED_PAGES:
        raise SystemExit(
            f"Expected {EXPECTED_PAGES} pages, got {pages}; edit and rerun."
        )


if __name__ == "__main__":
    main()
