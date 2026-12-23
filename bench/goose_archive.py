#!/usr/bin/env python3
"""Validate the Goose compiler measurements against the matching Bloodverse cases."""

from collections import defaultdict
import csv
import json
from math import isclose
from pathlib import Path
from statistics import geometric_mean, median

from rebar_results import nanos, results
from scaling import outputs

ROOT = Path(__file__).resolve().parent / "results"
ARCHIVE = ROOT / "2026-11-26"
REPORTS = ROOT / "2026-12-23"
BUILDS = ("previous", "latest")
CASES = {
    "base_chr20": "base", "base_mate_chr20": "mates", "depth_chr20": "only",
    "depth_fast_chr20": "fast", "depth_mate_chr20": "pairs",
}


def rows(filename):
    with (ARCHIVE / filename).open(newline="") as src:
        yield from csv.DictReader(src)


def perbase(env):
    original = {}
    for name, stem in CASES.items():
        info = json.loads((REPORTS / "scaling" / (stem + ".json")).read_text())
        check = outputs(info)[0]
        if info["config"]["input"]["sha256"] != env["input_sha256"]:
            raise ValueError(f"BAM identity differs for {name}")
        original[name] = (check["output_bytes"], check["output_sha256"])
    samples = {}
    for row in rows("perbase.csv"):
        name, label = row["workload"], row["compiler"]
        ident = name, label, int(row["round"])
        if ident in samples or original[name] != (int(row["output_bytes"]), row["output_sha256"]):
            raise ValueError(f"duplicate or mismatched Goose result for {ident}")
        samples[ident] = float(row["elapsed_s"])
    expected = {(name, label, n) for name in CASES for label in BUILDS for n in range(7)}
    if set(samples) != expected:
        raise ValueError("expected one warmup and six samples per build and command")
    seen = set()
    for row in rows("perbase-summary.csv"):
        name = row["workload"]
        if name in seen or int(row["measured_pairs"]) != 6:
            raise ValueError(f"invalid round count for {name}")
        seen.add(name)
        for label in BUILDS:
            value = median(samples[name, label, n] for n in range(1, 7))
            if not isclose(value, float(row[label + "_median_s"]), abs_tol=1e-6):
                raise ValueError(f"incorrect median for {name}")
    if seen != set(CASES):
        raise ValueError("missing Goose Perbase cases")
    print(f"Verified {len(samples)} archived outputs on the same chromosome 20 BAM")


def byte_strings(env):
    current = {(mode, name): (model, size) for mode, name, model, size, _ in results(REPORTS / "bstr/rebar")}
    samples = defaultdict(list)
    for label in BUILDS:
        for n in range(1, 5):
            seen = set()
            for row in rows(f"bstr-{n}-{label}.csv"):
                key = row["engine"].split("/", 2)[2], row["name"]
                if (row["err"] or key in seen or current[key] != (row["model"], row["haystack_len"]) or
                        row["engine_version"] != env["exe_sha256"]["bstr-" + label]):
                    raise ValueError(f"inconsistent result for {key} on {label} round {n}")
                seen.add(key)
                samples[label, key].append(nanos(row["median"]) / 1000)
            if seen != current.keys():
                raise ValueError("different Rebar workload set")
    ratios = {}
    for row in rows("bstr-case-summary.csv"):
        key = row["mode"], row["fixture"]
        if key in ratios:
            raise ValueError(f"duplicate aggregate for {key}")
        for label in BUILDS:
            if not isclose(median(samples[label, key]), float(row[label + "_median_us"]), abs_tol=1e-8):
                raise ValueError(f"incorrect median for {key}")
        ratios[key] = float(row["latest_median_us"]) / float(row["previous_median_us"])
    if ratios.keys() != current.keys():
        raise ValueError("incomplete Goose byte-string comparison")
    print(f"Matched {len(ratios)} Rebar operations, latest / previous {geometric_mean(ratios.values()):.4f}×")


if __name__ == "__main__":
    environment = json.loads((ARCHIVE / "environment.json").read_text())
    perbase(environment)
    byte_strings(environment)
