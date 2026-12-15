import csv
import statistics
import unittest
from model import OUT, simulate, CONFIGS, RATES
from verify_gpss import PROFILES, ROOT, verify


class Checks(unittest.TestCase):
    def test_invalid(self):
        for stream in ([], [(0, -1, 1)], [(0, 0, -1)], [(2, 1, 1), (1, 2, 1)]):
            with self.assertRaises(ValueError):
                simulate(stream, "single", 0, 5)
        with self.assertRaises(ValueError):
            simulate([(0, 0, 1)], "pool", 1, 1)

    def test_summary(self):
        with (OUT / "runs.csv").open() as f:
            runs = list(csv.DictReader(f))
        with (OUT / "summary.csv").open() as f:
            summary = list(csv.DictReader(f))
        expected = {(str(h), str(rate), mode) for h in (0, 1) for rate in RATES
                    for mode in (("range", "hash", "pool") if h else CONFIGS)}
        self.assertEqual(len(summary), len(expected))
        for row in summary:
            identity = ("hot", "rate", "mode")
            expected.remove(tuple(row[k] for k in identity))
            group = [r for r in runs if all(row[k] == r[k] for k in identity)]
            self.assertEqual(sorted(int(r["seed"]) for r in group), list(range(100,110)))
            for key in group[0]:
                if key in (*identity, "seed") or not group[0][key]:
                    continue
                sample = [float(r[key]) for r in group]
                self.assertAlmostEqual(float(row[key]), statistics.mean(sample), places=7)
                self.assertAlmostEqual(float(row[key+"_sd"]), statistics.stdev(sample), places=7)

    def test_gpss(self):
        with (ROOT / "comparison.csv").open() as f:
            saved = list(csv.DictReader(f))
        actual = [{k: str(v) for k, v in row.items()} for p in PROFILES
                  for row in verify(p, ROOT / (p+".txt"))]
        self.assertEqual(actual, saved)
        self.assertEqual(sum(int(row["matched"]) for row in saved), 173396)

    def test_routes(self):
        keys = [0, 249, 250, 499, 500, 749, 750, 999, 250]
        for mode, expected in [("range", [0, 0, 1, 1, 2, 2, 3, 3, 1]),
                               ("hash", [0, 1, 2, 3, 0, 1, 2, 3, 2])]:
            trace = []
            simulate([(i, k, 1) for i, k in enumerate(keys)], mode, 0, 10, 0, trace)
            self.assertEqual([event[2] for event in trace], expected)

    def test_overload(self):
        # Восемь заявок в [0, 8), один узел, обслуживание по 2 с.
        r = simulate([(i, 0, 2) for i in range(8)], "range", 0, 8, 0)
        self.assertEqual((r["completed"], r["pending"], r["p95_ms"]), (3, 5, 9000))
        self.assertEqual((r["u0"], r["u1"], r["pending_pct"]), (1, 0, 62.5))

    def test_pairs(self):
        with (OUT / "runs.csv").open() as f:
            rows = list(csv.DictReader(f))
        index = {(r["hot"], r["rate"], r["mode"], r["seed"]): r for r in rows}
        self.assertEqual(len(index), 480)
        for (hot, rate, mode, seed), row in index.items():
            self.assertEqual(row["arrivals"], index[hot, rate, "hash", seed]["arrivals"])
            if mode == "pool":
                self.assertEqual(row["p95_ms"], index["0", rate, mode, seed]["p95_ms"])

    def test_fifo(self):
        trace = []
        r = simulate([(0, 1, 3), (1, 5, 1), (2, 2, 1), (3, 1, 1)],
                     "hash", 0, 5, 0, trace)
        self.assertEqual([(j, a, b) for _, _, j, _, a, b in trace],
                         [(1, 0, 3), (1, 3, 4), (2, 2, 3), (1, 4, 5)])
        self.assertEqual(r["pending"], 1)
        self.assertEqual(r["queue"], .6)
        self.assertEqual(r["mean_ms"], 2250)

    def test_window(self):
        r = simulate([(0, 0, 4), (2, 0, 3)], "single", 2, 6, 1)
        self.assertEqual((r["u0"], r["queue"], r["completed"], r["pending"]),
                         (1, .5, 1, 1))
        self.assertEqual(r["p95_ms"], 6000)

    def test_pool(self):
        r = simulate([(0, i, 1) for i in range(5)], "pool", 0, 3, 0)
        self.assertEqual(r["p95_ms"], 2000)

    def test_results(self):
        with (OUT / "runs.csv").open() as f:
            rows = list(csv.DictReader(f))
        self.assertEqual(len(rows), 480)
        for row in rows:
            self.assertGreaterEqual(int(row["arrivals"]), int(row["completed"])+int(row["pending"]))
        control = [float(r["mean_ms"]) for r in rows
                   if r["mode"] == "single" and r["rate"] == "30"]
        self.assertEqual(len(control), 10)
        self.assertLess(abs(sum(control)/10 - 51), 3)


if __name__ == "__main__":
    unittest.main()
