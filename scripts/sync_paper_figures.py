#!/usr/bin/env python3
"""Render the website's paper figures from their current PDF masters.

Run with Python, PyMuPDF, and Pillow. The paper checkout defaults to the
website's sibling directory. Images use lossless WebP, preserve the PDF's
aspect ratio and colors, and receive content-hash URLs in index.html.
"""

import argparse
import hashlib
import json
import re
import subprocess
from pathlib import Path

import pymupdf
from PIL import Image


SITE = Path(__file__).resolve().parents[1]
FIGURES = {
    "fig_teaser": ("editable-20261114/teaser.pdf", 1400),
    "fig_hardware": ("editable-20261114/hardware.pdf", 1400),
    "fig_pipeline": ("editable-20261114/pipeline.pdf", 2400),
    "fig_benchmark": ("editable-20261114/r1.pdf", 1400),
    "fig_stroke_results": ("table-alternatives-20261114/table-12.pdf", 1400),
}


def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--paper-dir", type=Path, default=SITE.parent / "cvpr2027-overleaf")
    parser.add_argument("--include-real-workflow", action="store_true")
    args = parser.parse_args()
    paper = args.paper_dir.resolve()
    figures = dict(FIGURES)
    if args.include_real_workflow:
        figures["fig_real_workflow"] = ("editable-20261114/real_belief.pdf", 2400)
    page_path = SITE / "index.html"
    page = page_path.read_text()
    manifest = {
        "paper_revision": subprocess.check_output(
            ["git", "-C", str(paper), "rev-parse", "HEAD"], text=True
        ).strip(),
        "encoding": "lossless WebP, rendered from the PDF without color grading",
        "figures": {},
    }
    for name, (relative, width) in figures.items():
        source = paper / "figures" / relative
        destination = SITE / "assets" / "img" / f"{name}.webp"
        with pymupdf.open(source) as document:
            assert len(document) == 1, source
            pdf_page = document[0]
            if name == "fig_pipeline":
                assert abs(pdf_page.rect.width - 495) < 0.1
                assert abs(pdf_page.rect.height - 294) < 0.1
            pixmap = pdf_page.get_pixmap(
                matrix=pymupdf.Matrix(width / pdf_page.rect.width, width / pdf_page.rect.width),
                colorspace=pymupdf.csRGB, alpha=False,
            )
        image = Image.frombytes("RGB", (pixmap.width, pixmap.height), pixmap.samples)
        image.save(destination, "WEBP", lossless=True, method=6)
        assert Image.open(destination).convert("RGB").tobytes() == image.tobytes()
        url = f"assets/img/{name}.webp"
        page = re.sub(re.escape(url) + r"(?:\?v=[a-f0-9]+)?", url + "?v=" + digest(destination)[:12], page)
        page = re.sub(
            rf'(<img src="{re.escape(url)}\?v=[a-f0-9]+" )width="\d+" height="\d+"',
            rf'\g<1>width="{image.width}" height="{image.height}"', page,
        )
        manifest["figures"][name] = {
            "source": f"figures/{relative}", "source_sha256": digest(source),
            "image_sha256": digest(destination), "width": image.width, "height": image.height,
        }
        print(f"{name}: {image.width} x {image.height}, lossless")
    page_path.write_text(page)
    (SITE / "assets" / "figure-sources.json").write_text(json.dumps(manifest, indent=2) + "\n")


if __name__ == "__main__":
    main()
