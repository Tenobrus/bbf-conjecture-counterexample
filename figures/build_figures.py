#!/usr/bin/env python3
"""Public one-command rebuild entry point for all BBF figure formats.

SVG is authored directly from the exact combinatorial construction.  The
portable ``rsvg-convert`` command renders the PDF and high-resolution PNG
derivatives when available; macOS ``sips`` is a fallback.  The final step
runs the independent structural audit.
"""

from __future__ import annotations

import subprocess
import shutil
from pathlib import Path

from make_figures import main as build_svgs
from verify_figures import main as verify


HERE = Path(__file__).resolve().parent
FIGURES = ("quotient_graph", "parity_release", "full_counterexample")


def render(stem: str, output_format: str) -> None:
    rsvg = shutil.which("rsvg-convert")
    if rsvg:
        renderer_format = "pdf1.5" if output_format == "pdf" else output_format
        subprocess.run(
            [
                rsvg,
                "--format",
                renderer_format,
                "--output",
                f"{stem}.{output_format}",
                f"{stem}.svg",
            ],
            cwd=HERE,
            check=True,
            stdout=subprocess.DEVNULL,
        )
        return

    sips = shutil.which("sips")
    if sips:
        subprocess.run(
            [sips, "-s", "format", output_format, f"{stem}.svg", "--out", f"{stem}.{output_format}"],
            cwd=HERE,
            check=True,
            stdout=subprocess.DEVNULL,
        )
        return

    raise RuntimeError("install librsvg (rsvg-convert), or use macOS sips")


def main() -> None:
    build_svgs()
    for stem in FIGURES:
        render(stem, "png")
        render(stem, "pdf")
    verify()


if __name__ == "__main__":
    main()
