"""Prepare GPSS World Core inputs or verify its exported completions."""
import argparse
import csv
from pathlib import Path
from shutil import copyfile
from statistics import mean
from math import ceil

from model import generate, simulate, WARM, STOP, DELAY

ROOT = Path(__file__).resolve().parent / "gpss"
US = 1_000_000
PROFILES = ("uniform", "hot")


def requests(profile):
    rows = []
    previous = -1
    for t, key, service in generate(120, profile == "hot", 100):
        # Preserve the original order when rounding merges two arrivals.
        tick = max(round(t * US), previous + 1)
        rows.append((tick, key, round(service * US)))
        previous = tick
    return rows


def prepare(profile, dest):
    rows = requests(profile)
    dest.mkdir(parents=True, exist_ok=False)
    copyfile(ROOT / "run.gps", dest / "run.gps")
    with (dest / "requests.txt").open("w", encoding="ascii", newline="\r\n") as f:
        print(len(rows), file=f)
        for row in rows:
            print(*row, sep="\n", file=f)
    print(dest.resolve(), len(rows))


def verify(profile, path):
    rows = requests(profile)
    fields = list(map(int, path.read_text(encoding="ascii").split()))
    if len(fields) != 6*len(rows):
        raise ValueError(f"{path}: expected {6*len(rows)} integers, got {len(fields)}")
    ends = {"hash": {}, "range": {}}
    for i, facility, end in zip(*[iter(fields)]*3):
        if not 1 <= facility <= 8 or not 1 <= i <= len(rows):
            raise ValueError((i, facility, end))
        channel = ends["hash" if facility <= 4 else "range"]
        if i in channel:
            raise ValueError(f"duplicate job {i} on facility {facility}")
        channel[i] = ((facility-1) % 4, end)
    for mode, events in ends.items():
        trace = []
        # Same FIFO calendar, integer time ticks. Ignore its seconds-based aggregates.
        simulate(rows, mode, WARM*US, STOP*US, round(DELAY*US), trace)
        delays, done, pending = [], 0, 0
        for i, (arrival, key, node, enter, start, finish) in enumerate(trace, 1):
            shard, end = events[i]
            if (node, finish) != (shard, end):
                raise ValueError(f"{profile} {mode} job {i}: Python {(node,finish)}, GPSS {(shard,end)}")
            if arrival >= WARM*US:
                delays.append((end-arrival)/1000)
            done += WARM*US <= end < STOP*US
            pending += end >= STOP*US
        yield dict(profile=profile, mode=mode, matched=len(events), completed=done,
                   pending=pending, throughput=round(done/(STOP-WARM),6),
                   mean_ms=round(mean(delays),6),
                   p95_ms=sorted(delays)[ceil(.95*len(delays))-1],
                   last_us=max(e for _, e in events.values()))


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    ops = parser.add_mutually_exclusive_group()
    ops.add_argument("--prepare", choices=PROFILES)
    ops.add_argument("--check", choices=PROFILES)
    parser.add_argument("--dir", type=Path)
    parser.add_argument("--csv", type=Path)
    args = parser.parse_args()
    if args.prepare:
        prepare(args.prepare, args.dir or Path("run_"+args.prepare))
    else:
        if args.check:
            results = list(verify(args.check, (args.dir or Path("run_"+args.check)) / "events.txt"))
        else:
            results = [r for p in PROFILES for r in verify(p, ROOT / (p+".txt"))]
        for result in results:
            print(result)
        if args.csv:
            with args.csv.open("w", newline="", encoding="ascii") as out:
                w = csv.DictWriter(out, fieldnames=results[0])
                w.writeheader()
                w.writerows(results)
