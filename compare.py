"""Парные разности и проверка аналитической модели по результатам серии."""
import csv
from statistics import mean, stdev
from model import OUT


def comparisons():
    with (OUT / "runs.csv").open() as f:
        rows = {(int(r["hot"]), int(r["rate"]), r["mode"], int(r["seed"])): r
                for r in csv.DictReader(f)}
    for hot, rate, first, second, metric in [
        (0, 120, "hash", "pool", "p95_ms"),
        (0, 180, "hash", "pool", "p95_ms"),
        (1, 80, "hash", "range", "throughput"),
        (1, 120, "hash", "range", "throughput"),
        (1, 180, "hash", "range", "throughput")
    ]:
        delta = [float(rows[hot, rate, first, seed][metric]) -
                 float(rows[hot, rate, second, seed][metric]) for seed in range(100, 110)]
        print(rate, first, "-", second, metric, "mean, sd, min, max:",
              *(round(f(delta), 3) for f in (mean, stdev, min, max)))
    with (OUT / "summary.csv").open() as f:
        for r in csv.DictReader(f):
            rate = int(r["rate"])
            if r["hot"] == "0" and r["mode"] == "hash" and rate < 200:
                expected = 1 + 1000 / (50 - rate/4)
                observed = float(r["mean_ms"])
                print(rate, "hash: expected, actual, error (%):",
                      *[round(x, 4) for x in (expected, observed, 100*(observed/expected-1))])


if __name__ == "__main__":
    comparisons()
