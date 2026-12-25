"""Recompute the historical comparison from the measurements, using only Python."""
import csv
import itertools
from math import ceil
from pathlib import Path
import statistics

HERE = Path(__file__).parent
SETTINGS = "mode profile width height name threads workers pipeline format target age_limit jpeg_width jpeg_height jpeg_quality".split()


def longest_run(rows):
    groups = itertools.groupby(rows, key=lambda row: tuple(row.get(k) for k in SETTINGS))
    return max((list(group) for _, group in groups), key=len)


def summarize(rows):
    def percentile(key, p):
        values = sorted(float(r[key]) for r in rows)
        return values[ceil(p * len(values)) - 1]

    if rows[0]["end"]:
        seconds = (float(rows[-1]["end"]) - float(rows[0]["end"])) / 1000
        fps = (len(rows) - 1) / seconds
        shown = sum(r["drawn"] == "true" for r in rows[1:]) / seconds if rows[0]["drawn"] else None
    else:
        seconds = sum(float(r["total"]) for r in rows) / 1000
        fps, shown = len(rows) / seconds, None
    return (len(rows), seconds, fps, shown, statistics.median(float(r["ms"]) for r in rows),
            statistics.median(float(r["total"]) for r in rows), percentile("total", .95),
            percentile("total", .99), max(float(r["total"]) for r in rows))


if __name__ == "__main__":
    print("Run | N | seconds | FPS | drawn/s | infer p50 | total p50 | p95 | p99 | max")
    with (HERE / "timings.csv").open() as stream:
        for name, group in itertools.groupby(csv.DictReader(stream), key=lambda r: r["run"]):
            result = summarize(longest_run(group))
            print(name, *(f"{v:.2f}" if isinstance(v, float) else v for v in result), sep=" | ")
