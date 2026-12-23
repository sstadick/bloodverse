#!/usr/bin/env python3
"""Compare two Perbase builds on matching workloads and flag optional time or RSS regressions."""

import argparse
import json
import math
from pathlib import Path
import sys

from scaling import summary
from thread_tables import label, workload


def read(path, program):
    info = json.loads(path.read_text())
    cfg = info["config"]
    rows = {n: (wall, rss, low, high) for n, key, wall, rss, _, low, high in summary(info) if key == program}
    if not rows:
        raise ValueError(f"{program} is missing from {path}")
    return label(cfg), cfg["executables"][program], workload(info, program), rows


def pairs(before, after):
    if before.is_file() and after.is_file():
        return [(before, after)]
    if before.is_dir() and after.is_dir():
        files = sorted(after.glob("*.json"))
        if files:
            return [(before / path.name, path) for path in files]
    raise ValueError("supply two JSON files or two directories of Perbase reports")


def compare(before, after, program, against=None):
    results = []
    builds = set()
    for src, dst in pairs(before, after):
        name, old, settings, baseline = read(src, against or program)
        _, new, changed, current = read(dst, program)
        if settings != changed:
            keys = sorted(k for k in settings.keys() | changed.keys()
                          if k not in settings or k not in changed or settings[k] != changed[k])
            raise ValueError(f"{src} and {dst} differ in {', '.join(keys)}")
        builds.add((old, new))
        for n, (wall, rss, low, high) in current.items():
            old_wall, old_rss, first, last = baseline[n]
            overlap = max(low, first) <= min(high, last)
            results.append((dst.stem, name, n, old_wall, wall, old_rss, rss, overlap))
    if len(builds) != 1:
        raise ValueError("the selected program changed within one of the suites")
    return builds.pop(), results


def delta(old, new):
    return (new / old - 1) * 100


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("before", type=Path)
    parser.add_argument("after", type=Path, nargs="?", help="new report or directory for a two-build comparison")
    parser.add_argument("--program", default="Blood", help="program to evaluate, default Blood")
    parser.add_argument("--against", help="compare to another program within one report or directory")
    parser.add_argument("--fail-above", type=float, metavar="PERCENT", help="maximum time increase")
    parser.add_argument("--rss-above", type=float, metavar="PERCENT", help="maximum peak RSS increase")
    args = parser.parse_args()
    if (args.after is None) == (args.against is None):
        parser.error("supply either a second report or --against PROGRAM")
    if args.against in ("", args.program):
        parser.error("--against needs a different program label")
    for limit in (args.fail_above, args.rss_above):
        if limit is not None and (not math.isfinite(limit) or limit < 0):
            parser.error("use finite, nonnegative percentage thresholds")
    try:
        (old, new), rows = compare(args.before, args.after or args.before, args.program, args.against)
    except (OSError, KeyError, ValueError, TypeError) as exc:
        parser.error(str(exc))
    left, right = (args.against, args.program) if args.against else ("Before", "After")
    print(f"{args.against or args.program} {old[:12]} → {args.program} {new[:12]}")
    print("Positive changes indicate higher cost. Overlap refers to the elapsed time ranges.")
    print()
    print(f"| Report | Command | Threads | {left} s | {right} s | Time | Overlap | {left} MiB | {right} MiB | Peak RSS |")
    print("| --- | --- | ---: | ---: | ---: | ---: | --- | ---: | ---: | ---: |")
    problems = []
    for stem, name, n, old_s, new_s, old_m, new_m, overlap in rows:
        wall = delta(old_s, new_s)
        rss = delta(old_m, new_m)
        budget = "serial" if name == "merge-adjacent (plain)" else str(n)
        print(f"| {stem} | {name} | {budget} | {old_s:.4f} | {new_s:.4f} | {wall:+.1f}% | "
              f"{'yes' if overlap else 'no'} | {old_m:.1f} | {new_m:.1f} | {rss:+.1f}% |")
        if args.fail_above is not None and new_s > old_s * (1 + args.fail_above / 100):
            problems.append(f"{stem} {n} time {wall:+.2f}%")
        if args.rss_above is not None and new_m > old_m * (1 + args.rss_above / 100):
            problems.append(f"{stem} {n} RSS {rss:+.2f}%")
    if problems:
        print("Above threshold: " + ", ".join(problems), file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
