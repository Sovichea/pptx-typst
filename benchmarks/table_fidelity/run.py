"""Render and compare a fixed, editable Latin/Khmer dashboard in three passes."""
import argparse
import json
import os
from pathlib import Path
import statistics
import subprocess
import sys

import pymupdf

from fixture import make_fixture


X_EDGES = (42, 306, 478, 918)
Y_EDGES = (166, 216, 299, 382, 465)
COUNT = 42


def run(args, env=None):
    subprocess.run(list(map(str, args)), check=True, env=env, timeout=240)


def render(soffice, profile, source, output):
    output.mkdir(parents=True, exist_ok=True)
    pdf = output / source.with_suffix(".pdf").name
    if pdf.exists():
        raise FileExistsError(f"Choose a fresh output directory: {pdf}")
    run([soffice, f"-env:UserInstallation={profile.as_uri()}", "--headless",
         "--convert-to", "pdf", "--outdir", output, source])
    if not pdf.is_file():
        raise RuntimeError(f"No PDF was written for {source}")
    return pdf


def place_at(edges, value):
    return next((i for i, (a, b) in enumerate(zip(edges, edges[1:])) if a <= value < b), -1)


def measure(file):
    result = []
    with pymupdf.open(file) as pdf:
        if len(pdf) != 2:
            raise ValueError(f"Expected two slides in {file}")
        for page in pdf:
            sx, sy = page.rect.width / 960, page.rect.height / 540
            candidates = {}
            for block in page.get_text("dict", flags=pymupdf.TEXTFLAGS_TEXT)["blocks"]:
                for line in block.get("lines", ()):
                    for span in line["spans"]:
                        x, y = span["origin"]
                        x, y = x / sx, y / sy
                        row, col = place_at(Y_EDGES, y), place_at(X_EDGES, x)
                        if min(row, col) >= 0 and span["text"].strip():
                            candidates.setdefault((row, col), []).append((x, y))
            lines = {}
            for cell, points in candidates.items():
                grouped = []
                for x, y in sorted(points, key=lambda point: point[1]):
                    if grouped and abs(y - grouped[-1][0][1]) < 1.25:
                        grouped[-1].append((x, y))
                    else:
                        grouped.append([(x, y)])
                lines[cell] = [min(group) for group in grouped]
            pixmap = page.get_pixmap()
            colors = {
                (r, c): pixmap.pixel(round((x + 6) * sx), round((y - 7) * sy))[:3]
                for r, y in enumerate(Y_EDGES[1:]) for c, x in enumerate(X_EDGES[:-1])
            }
            result.append((lines, colors))
    return result


def compare(reference, candidate):
    x_errors, y_errors, color_errors = [], [], []
    for (expected, src_colors), (actual, new_colors) in zip(reference, candidate):
        if set(expected) != set(actual) or len(expected) != 12:
            raise ValueError("One or more table cells are missing rendered text")
        for cell, lines in expected.items():
            if len(lines) != len(actual[cell]):
                raise ValueError(f"Line count differs at {cell}: {len(lines)} vs {len(actual[cell])}")
            for (x0, y0), (x1, y1) in zip(lines, actual[cell]):
                x_errors.append(abs(x1 - x0))
                y_errors.append(abs(y1 - y0))
            color_errors.append(max(abs(a - b) for a, b in zip(src_colors[cell], new_colors[cell])))
    if len(x_errors) != COUNT:
        raise ValueError(f"Expected {COUNT} measured baselines")
    return {name: {"mean": round(statistics.fmean(values), 3), "max": round(max(values), 3)}
            for name, values in (("x_pt", x_errors), ("y_pt", y_errors), ("rgb_channel", color_errors))}


def convert(source, output, soffice, profile, source_root=None):
    output.mkdir(parents=True, exist_ok=True)
    project = output / "typst"
    env = os.environ.copy()
    if source_root:
        env["PYTHONPATH"] = os.pathsep.join(filter(None, (str(source_root), env.get("PYTHONPATH"))))
    run([sys.executable, "-m", "pptx_typst.pptx_to_typst", source, "--reconstruct", "--output", project], env)
    typst_pdf = output / "typst.pdf"
    run([sys.executable, "-m", "pptx_typst.cli", "compile", project / "main.typ", "--output", typst_pdf], env)
    roundtrip = output / "roundtrip.pptx"
    run([sys.executable, "-c", "from pptx_typst.typst_to_pptx import main; main()",
         project / "main.typ", "--output", roundtrip], env)
    return typst_pdf, render(soffice, profile, roundtrip, output)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("output", type=Path)
    parser.add_argument("--soffice", default="soffice")
    parser.add_argument("--before-src", type=Path, help="optional earlier checkout’s src directory")
    args = parser.parse_args()
    directory = args.output.resolve()
    directory.mkdir(parents=True, exist_ok=False)
    fixture = directory / "community-water.pptx"
    make_fixture(fixture)
    profile = directory / "lo-profile"
    reference = measure(render(args.soffice, profile, fixture, directory / "reference"))
    score = {"baselines": COUNT, "paint_samples": 24}
    variants = [("current", None)]
    if args.before_src:
        variants.insert(0, ("baseline", args.before_src.resolve()))
    for label, tree in variants:
        typst_pdf, roundtrip_pdf = convert(fixture, directory / label, args.soffice, profile, tree)
        score[label] = {"typst": compare(reference, measure(typst_pdf)),
                        "editable_roundtrip": compare(reference, measure(roundtrip_pdf))}
    (directory / "report.json").write_text(json.dumps(score, indent=2) + "\n", encoding="utf-8")
    print(json.dumps(score, indent=2))


if __name__ == "__main__":
    main()
