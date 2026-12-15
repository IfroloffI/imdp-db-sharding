"""Дискретно-событийная модель. Единица времени — секунда."""
import csv
import heapq
import math
import random
import statistics as st
import sys
from pathlib import Path

OUT = Path(__file__).parent / "results"
WARM, STOP, DELAY = 60, 360, .001
RATES = (30, 45, 80, 120, 180, 220)
CONFIGS = {"single": (1, 1), "two": (2, 1), "hash": (4, 1),
           "range": (4, 1), "pool": (1, 4)}


def generate(rate, hot, seed):
    arrival, keys, service = [random.Random(seed * 3 + i) for i in range(3)]
    t = 0
    while (t := t + arrival.expovariate(rate)) < STOP:
        key = keys.randrange(100 if hot and keys.random() < .6 else 1000)
        yield t, key, service.expovariate(50)


def simulate(stream, mode, warm=WARM, stop=STOP, delay=DELAY, trace=None):
    if not (0 <= warm < stop and delay >= 0):
        raise ValueError("Expected 0 <= warm < stop and a non-negative delay")
    n, workers = CONFIGS[mode]
    # Календарь хранит ближайшее освобождение каждого обработчика.
    free = [[0.] * workers for _ in range(n)]
    busy, queue = [0.] * n, [0.] * n
    times = []
    done = pending = before = total = 0
    previous = 0.
    for t, key, duration in stream:
        if not (previous <= t < stop and 0 <= duration < math.inf
                and isinstance(key, int) and 0 <= key < 1000):
            raise ValueError(f"Invalid or unordered request {(t, key, duration)}")
        previous = t
        total += 1
        j = key * n // 1000 if mode == "range" else key % n
        enter = t + delay
        start = max(enter, free[j][0])
        end = start + duration
        heapq.heapreplace(free[j], end)
        assert t <= enter <= start <= end
        if trace is not None:
            trace.append((t, key, j, enter, start, end))
        busy[j] += max(0, min(stop, end) - max(warm, start))
        queue[j] += max(0, min(stop, start) - max(warm, enter))
        before += end < warm
        done += warm <= end < stop
        pending += end >= stop
        if t >= warm:
            times.append((end - t) * 1000)
    assert total == before + done + pending
    window = stop - warm
    loads = [v / window / workers for v in busy]
    assert all(0 <= u <= 1 + 1e-9 for u in loads)
    if not times:
        raise ValueError("The measurement window has no arrivals")
    times.sort()
    return dict(mean_ms=st.fmean(times), p95_ms=times[math.ceil(.95*len(times))-1],
                throughput=done/window, queue=sum(queue)/window, pending=pending,
                pending_pct=100*pending/total, arrivals=total, completed=done,
                **{f"u{i}": u for i, u in enumerate(loads)},
                **{f"q{i}": q/window for i, q in enumerate(queue)})


def save(name, rows):
    OUT.mkdir(exist_ok=True)
    with (OUT / name).open("w", newline="", encoding="utf8") as file:
        writer = csv.DictWriter(file, fieldnames=list(dict.fromkeys(k for r in rows for k in r)))
        writer.writeheader()
        writer.writerows(rows)


def experiment():
    runs, summary = [], []
    for hot in (False, True):
        for rate in RATES:
            groups = {m: [] for m in (("hash", "range", "pool") if hot else CONFIGS)}
            for seed in range(100, 110):
                stream = list(generate(rate, hot, seed))
                for mode, group in groups.items():
                    result = simulate(stream, mode)
                    group.append(result)
                    runs.append(dict(hot=int(hot), rate=rate, mode=mode, seed=seed, **result))
            for mode, group in groups.items():
                row = dict(hot=int(hot), rate=rate, mode=mode)
                for key in group[0]:
                    values = [r[key] for r in group]
                    row[key] = st.fmean(values)
                    row[key+"_sd"] = st.stdev(values)
                summary.append(row)
    save("runs.csv", runs)
    save("summary.csv", summary)


if __name__ == "__main__":
    if "--all" in sys.argv:
        experiment()
    else:
        sample = list(generate(120, True, 100))
        for name in ("range", "hash", "pool"):
            r = simulate(sample, name)
            print(name, "p95 (ms)", round(r["p95_ms"], 1), "req/s",
                  round(r["throughput"], 2), "pending", r["pending"])
