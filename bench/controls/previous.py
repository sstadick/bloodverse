#!/usr/bin/env python3
"""Restore one implementation at a time inside an isolated copy of the current workspace."""

import argparse
from hashlib import sha256
from pathlib import Path
import subprocess

from build import build, TARGET

HERE = Path(__file__).resolve().parent
ENTRIES = {"perbase": "perbase.main", "pileup": "admission_bench.main",
           "stages": "stages.main", "bytes": "benchmarks.main"}
CONTROLS = {"scans": "search.diff", "eager": "admission.diff"}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("step", choices=CONTROLS,
                        help="scans restores the earlier substring search, eager the per-read heap")
    parser.add_argument("program", choices=ENTRIES)
    args = parser.parse_args()
    if args.step == "eager" and args.program == "bytes":
        parser.error("the byte benchmarks do not use pileup")

    def edit(work):
        subprocess.run(["patch", "--batch", "--forward", "--silent", "--fuzz=0", "-p1",
                        "--input", HERE / CONTROLS[args.step]], cwd=work, check=True)

    name = f"previous-{args.program}-{args.step}"
    build(ENTRIES[args.program], name, edit)
    print(sha256((TARGET / name).read_bytes()).hexdigest(), name)


if __name__ == "__main__":
    main()
