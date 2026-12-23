#!/usr/bin/env python3
"""Validate depth.py reports and show wall time and peak RSS by program."""

import argparse
import json
from pathlib import Path
import statistics


def digest(text):
    return isinstance(text, str) and len(text) == 64 and all(c in "0123456789abcdef" for c in text)


def require(condition, message):
    if not condition:
        raise ValueError(message)


def summarize(info):
    engines = list(info["executables"])
    require(engines and all(map(digest, info["executables"].values())), "bad executable hashes")
    require(info["results"], "report has no workloads")
    label = info["command"] + (" -m" if info["mates"] else "")
    print(f"{label}   median ms / peak MiB")
    print(f"{'input':<21} {'-t':>2}" + "".join(f" {key:>18}" for key in engines))
    matched = {}
    for case in info["results"]:
        source = case["input_sha256"]
        require(digest(source), "bad input hash")
        for field in ("outputs", "samples_ns", "max_rss_kib"):
            require(set(case[field]) == set(engines), f"{field} lacks a program or has extras")
        sha, count = case["outputs"][engines[0]]
        require(digest(sha) and count >= 0, "bad output hash or length")
        # A one-program report should also match across thread counts.
        expected = matched.setdefault(source, [sha, count])
        require(all(output == expected for output in case["outputs"].values()),
                f"outputs disagree for {case['input']}")
        cols = []
        samples = len(case["samples_ns"][engines[0]])
        for key in engines:
            times = case["samples_ns"][key]
            require(times and len(times) == samples and min(times) > 0, f"bad sample set for {key}")
            ms = statistics.median(times) / 1e6
            kib = case["max_rss_kib"][key]
            rss = f"{kib / 1024:.1f}" if kib else "n/a"
            cols.append(f"{ms:9.2f} / {rss:>6}")
        print(f"{case['input']:<21} {case['threads']:2} " + " ".join(cols))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("reports", type=Path, nargs="+")
    for path in parser.parse_args().reports:
        try:
            summarize(json.loads(path.read_text()))
        except (KeyError, ValueError, TypeError) as err:
            parser.error(f"{path}: {err}")


if __name__ == "__main__":
    main()
