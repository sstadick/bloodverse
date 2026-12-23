#!/usr/bin/env python3
"""Verify a saved result directory and print median times and relative suite scores."""

import argparse
import csv
import hashlib
import json
from collections import defaultdict
from pathlib import Path
from statistics import geometric_mean, median

from report import ROOT, read
from rebar_results import results


def verify_sources(meta):
    for name, digest in meta["build"]["sources"].items():
        if name.startswith("bloodverse/"):
            file = ROOT / name.removeprefix("bloodverse/")
            if hashlib.sha256(file.read_bytes()).hexdigest() != digest:
                raise ValueError(f"{file} differs from the benchmarked source")


def upstream(folder, check_sources):
    meta = json.loads((folder / "environment.json").read_text())
    if check_sources:
        verify_sources(meta)
    rows = list(results(folder, meta))
    peers = [p for p in meta["engines"] if p != "blood/bstr"]
    print("\nRebar medians, peer/Blood")
    print(f"{'mode':<18}{'cases':>6}" + "".join(f"{e:>14}" for e in peers))
    for kind in ["All", *sorted({r[0] for r in rows})]:
        group = [v for mode, *_, v in rows if kind in ("All", mode)]
        ratios = [geometric_mean(r[e] / r["blood/bstr"] for r in group) for e in peers]
        print(f"{kind:<18}{len(group):>6}" + "".join(f"{ratio:>13.2f}x" for ratio in ratios))


def peers(folder, check_sources, stem="peers"):
    meta = json.loads((folder / f"{stem}.json").read_text())
    path = folder / f"{stem}.csv"
    if hashlib.sha256(path.read_bytes()).hexdigest() != meta["csv_sha256"]:
        raise ValueError(f"{path} checksum mismatch")
    if check_sources:
        verify_sources(meta)
    cases = defaultdict(dict)
    inputs = {}
    engines = meta["engines"]
    with path.open(newline="") as raw:
        for row in csv.DictReader(raw):
            key = row["suite"], row["case"], row["mode"]
            engine = row["engine"]
            data = row["bytes"], row["haystack_sha256"], row["needle_sha256"], row["expected"]
            if inputs.setdefault(key, data) != data or engine in cases[key]:
                raise ValueError(f"duplicate or inconsistent {key} on {engine}")
            times = [int(row[f"elapsed_ns_{i+1}"]) for i in range(meta["samples"])]
            reps = int(row["iterations"])
            if min(times) <= 0 or reps <= 0:
                raise ValueError(f"invalid sample for {key} on {engine}")
            ns = round(median(times) / reps, 4)
            if ns != float(row["median_ns"]):
                raise ValueError(f"inconsistent median for {key} on {engine}")
            cases[key][engine] = ns
    if len(cases) != meta["workloads"] or any(set(row) != set(engines) for row in cases.values()):
        raise ValueError("incomplete peer results")
    others = [engine for engine in engines if engine != "blood"]
    width = max(10, max(map(len, others), default=0) + 2)
    print(f"{'peer/Blood':<16}{'cases':>6}" + "".join(f"{e:>{width}}" for e in others))
    for suite in meta["suites"]:
        group = [r for key, r in cases.items() if key[0] == suite]
        ratios = [geometric_mean(r[engine] / r["blood"] for r in group) for engine in others]
        print(f"{suite:<16}{len(group):>6}" + "".join(f"{ratio:>{width-1}.2f}x" for ratio in ratios))


def paired(path, lib):
    print(f"\n{'workload':<20}{lib + ' ns':>14}{'std ns':>14}{'std/' + lib:>12}")
    for name, (_, _, ours, std) in read(path.read_text(), lib).items():
        print(f"{name:<20}{ours:>14.2f}{std:>14.2f}{std/ours:>11.2f}x")


def merge(folder):
    reference = None
    for name in ("plain", "compressed-1", "compressed-4"):
        meta = json.loads((folder / f"{name}.json").read_text())
        rows = meta["cases"]
        config = meta["rows"], meta["engines"], [(r["run"], r["output_sha256"]) for r in rows]
        if reference is None:
            reference = config
            print(f"\n{'median ms':<16}{'run size':>10}" +
                  "".join(f"{e['name']:>16}" for e in meta["engines"]))
        if config != reference:
            raise ValueError(f"workload, binary or output differs for {name}")
        for case in rows:
            samples = case["elapsed_ns"]
            if len(samples) != len(meta["engines"]) or any(min(t) <= 0 for t in samples):
                raise ValueError(f"missing or invalid measurement for {name}")
            print(f"{name:<16}{case['run']:>10}" +
                  "".join(f"{median(t)/1e6:>16.2f}" for t in samples))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("folder", type=Path)
    parser.add_argument("--check-sources", action="store_true", help="also check bstr and driver source hashes")
    args = parser.parse_args()
    peers(args.folder, args.check_sources)
    if (args.folder / "variants.csv").exists():
        print("\nSaved builds on the same fixtures")
        peers(args.folder, args.check_sources, "variants")
    if (args.folder / "records.csv").exists():
        print("\nDictionary records")
        peers(args.folder, args.check_sources, "records")
    if (args.folder / "rebar").exists():
        upstream(args.folder / "rebar", args.check_sources)
    paired(args.folder / "paired.tsv", "bstr")
    for lib in ("bitvec", "intervals"):
        path = args.folder / f"{lib}.tsv"
        if path.exists():
            paired(path, lib)
    merge(args.folder)


if __name__ == "__main__":
    main()
