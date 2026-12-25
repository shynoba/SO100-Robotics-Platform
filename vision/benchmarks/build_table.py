"""Generate the README table from the same runs as report.py (LaTeX + dvisvgm)."""
import csv
import itertools
from pathlib import Path
import re
import subprocess
from tempfile import TemporaryDirectory

from report import HERE, longest_run, summarize


def latex_rows():
    runs = []
    with (HERE / "timings.csv").open() as stream:
        for name, group in itertools.groupby(csv.DictReader(stream), key=lambda r: r["run"]):
            rows = longest_run(group)
            _, _, fps, _, inference, median, p95, *_ = summarize(rows)
            label = "RoboVision$^{*}$" if name == "Initial" else "PiVision " + name[:2]
            runs.append((label, rows[0]["width"] or "---", (inference, median, p95, fps)))

    best = [choose(column) for choose, column in
            zip((min, min, min, max), zip(*(metrics for _, _, metrics in runs)))]
    for label, width, metrics in runs:
        values = [rf"\best{{{v:.2f}}}" if v == b else f"{v:.2f}" for v, b in zip(metrics, best)]
        yield " & ".join([label, width, *values]) + r" \\"


def render():
    with TemporaryDirectory() as tmp:
        path = Path(tmp)
        template = (HERE / "table.tex").read_text()
        (path / "table.tex").write_text(template.replace(r"\input{rows.tex}", "\n".join(latex_rows())))
        subprocess.run(["latex", "-halt-on-error", "-interaction=nonstopmode",
                        "table.tex"], cwd=path, check=True)
        subprocess.run(["dvisvgm", "--no-fonts", "--exact", "--bbox=min",
                        "table.dvi"], cwd=path, check=True)
        svg = (path / "table.svg").read_text()
    x, y, w, h = map(float, re.search(r"viewBox='([^']+)'", svg)[1].split())
    # Use paths for Computer Modern so the viewer needs no TeX fonts.
    w, h = w + 26, h + 24
    return f"""<svg xmlns="http://www.w3.org/2000/svg" xmlns:xlink="http://www.w3.org/1999/xlink"
 width="960" height="{round(960*h/w)}" viewBox="0 0 {w:.5f} {h:.5f}" role="img" aria-labelledby="title description">
<title id="title">Table I. Real-time object detection on Raspberry Pi 4</title>
<desc id="description">Inference, total latency and throughput by pipeline. See the benchmark report for the data and method.</desc>
<style>
.paper {{ fill: #ffffff }}
.ink {{ fill: #192330 }}
@media (prefers-color-scheme: dark) {{
  .paper {{ fill: #0d1117 }}
  .ink {{ fill: #e6edf3 }}
}}
</style>
<rect class="paper" width="100%" height="100%"/>
<g class="ink" transform="translate({13-x:.5f} {12-y:.5f})">
{svg[svg.index('<defs>'):svg.index('</svg>')]}</g>
</svg>
"""


if __name__ == "__main__":
    (HERE / "table.svg").write_text(render())
