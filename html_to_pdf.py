"""Turn an HTML report into a PDF using a headless Chromium browser (Playwright).

Usage: python html_to_pdf.py path/to/report.html [more.html ...]
Needs: pip install playwright && playwright install chromium
"""
import os
import sys
from pathlib import Path

from playwright.sync_api import sync_playwright


def main(paths):
    with sync_playwright() as p:
        # Optional: set CHROMIUM_PATH to use an existing Chrome/Chromium install
        exe = os.environ.get("CHROMIUM_PATH")
        browser = p.chromium.launch(executable_path=exe) if exe else p.chromium.launch()
        page = browser.new_page()
        for path in paths:
            src = Path(path).resolve()
            page.goto(src.as_uri())
            out = src.with_suffix(".pdf")
            scale = float(os.environ.get("PDF_SCALE", "1"))
            page.pdf(path=str(out), format="A4", print_background=True, scale=scale,
                     margin={"top": "14mm", "bottom": "14mm", "left": "14mm", "right": "14mm"})
            print("Saved", out)
        browser.close()


if __name__ == "__main__":
    main(sys.argv[1:])
