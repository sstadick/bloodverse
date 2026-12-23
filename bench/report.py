#!/usr/bin/env python3
"""Time a Bloodverse library against Blood's standard library and optionally a saved run."""

import argparse
import csv
import math
import subprocess
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def read(text, library="bstr"):
    rows = {}
    for row in csv.DictReader(text.splitlines(), delimiter="\t"):
        name = row["workload"]
        if name in rows:
            raise ValueError(f"duplicate workload {name}")
        reps = int(row["reps"])
        ours = int(row[library + "_ns"])
        stock = int(row["std_ns"])
        if min(reps, ours, stock) <= 0:
            raise ValueError(f"invalid timing for {name}")
        rows[name] = (int(row["bytes"]), int(row["check"]), ours / reps, stock / reps)
    if not rows:
        raise ValueError("no benchmark rows")
    return rows


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--library", choices=["bstr", "bitvec", "intervals", "pileup"], default="bstr")
    parser.add_argument("--save", type=Path, help="save batch medians as TSV in a new file")
    parser.add_argument("--baseline", type=Path, help="compare with a previous --save file")
    parser.add_argument("--fail-above", type=float, metavar="PERCENT", help="fail on larger slowdowns")
    args = parser.parse_args()
    if args.fail_above is not None:
        if not args.baseline or not math.isfinite(args.fail_above) or args.fail_above < 0:
            parser.error("--fail-above needs --baseline and a finite, nonnegative percentage")
    if args.save and args.save.exists():
        parser.error(f"{args.save} exists, choose a new path")
    lib = args.library
    binary = "bench" if lib == "bstr" else "bench-" + lib
    before = read(args.baseline.read_text(), lib) if args.baseline else None
    raw = subprocess.check_output([ROOT / "target" / binary], text=True)
    rows = read(raw, lib)
    if before is not None:
        if before.keys() != rows.keys():
            parser.error(f"workload names differ: {sorted(before.keys() ^ rows.keys())}")
        for name in rows:
            if rows[name][:2] != before[name][:2]:
                parser.error(f"byte length or check value changed for {name}")
    if args.save:
        with args.save.open("x") as out:
            out.write(raw)
    print(f"{'workload':<18} {'bytes':>8} {lib + ' ns':>13} {'std ns':>13} {'std/' + lib:>11}" +
          ("    vs baseline" if before else ""))
    failures = []
    for name, (size, _, ours, stock) in rows.items():
        line = f"{name:<18} {size:>8} {ours:>13.2f} {stock:>13.2f} {stock/ours:>10.2f}x"
        if before:
            change = (ours / before[name][2] - 1) * 100
            line += f" {change:>+13.1f}%"
            if args.fail_above is not None and change > args.fail_above:
                failures.append(name)
        print(line)
    if failures:
        raise SystemExit("slowdown above threshold: " + ", ".join(failures))


if __name__ == "__main__":
    main()
