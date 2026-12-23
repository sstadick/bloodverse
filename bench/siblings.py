#!/usr/bin/env python3
"""Run Jaiverse's checked driver against Blood and optionally its locally built peers."""

import argparse
import hashlib
import json
import os
import re
import subprocess
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--jaiverse", type=Path, required=True, help="Jaiverse checkout")
    parser.add_argument("--goose", type=Path, required=True, help="goose-bstr checkout")
    parser.add_argument("--output", type=Path, required=True, help="new CSV path")
    parser.add_argument("--cpu", type=int, help="pin the driver and child processes to this CPU")
    parser.add_argument("--samples", type=int, default=5, help="use zero for correctness checks")
    parser.add_argument("--sample-ms", type=int, default=6)
    suites = parser.add_mutually_exclusive_group()
    suites.add_argument("--boundary", action="store_true", help="also check SIMD boundary cases")
    suites.add_argument("--records", type=Path, help="run just the newline/pipe records workload")
    parser.add_argument("--peers", nargs="+", choices=["jai", "rust", "goose", "mojo"], default=[])
    parser.add_argument("--variant", action="append", default=[], metavar="NAME=EXE",
                        help="also compare a saved Blood benchmark executable, repeatable")
    args = parser.parse_args()
    variants = {}
    for spec in args.variant:
        name, sep, source = spec.partition("=")
        if not sep or not re.fullmatch("[a-z][a-z0-9_-]*", name) or name in variants:
            parser.error("give each variant a unique lowercase name and a path, e.g. before=target/before")
        if name in {"blood", "jai", "goose", "rust", "mojo", "jacket"}:
            parser.error(f"{name} is a reserved engine name")
        path = Path(source).resolve()
        if not path.is_file() or not os.access(path, os.X_OK):
            parser.error(f"{source} must be executable")
        variants[name] = path
    binary = ROOT / "target/bench"
    if not binary.is_file():
        parser.error("build the benchmark with make bench-build first")
    if args.output.exists() or args.output.with_suffix(".json").exists():
        parser.error("choose a new path for the CSV and its JSON metadata")
    jai = args.jaiverse.resolve()
    peers = jai / "target/compare"
    metadata = {"tools": {}, "sources": {}, "binaries": {}}
    if args.peers:
        build = peers / "build.json"
        if not build.is_file():
            parser.error(f"build the Jaiverse comparison drivers first, missing {build}")
        metadata = json.loads(build.read_text())
    metadata["tools"]["blood"] = subprocess.check_output(["blood", "--version"], text=True).strip()
    for source in sorted([*(ROOT / "packages/bstr").glob("*.blood"), *(ROOT / "bench").glob("*.blood")]):
        if not source.name.endswith("_tests.blood"):
            metadata["sources"]["bloodverse/" + str(source.relative_to(ROOT))] = sha(source)
    with tempfile.TemporaryDirectory(prefix="bloodverse-drivers-") as tmp:
        drivers = Path(tmp)
        for suffix in ("search", "operations"):
            name = "blood-" + suffix
            (drivers / name).symlink_to(binary)
            metadata["binaries"][name] = sha(binary)
            for peer in args.peers:
                name = f"{peer}-{suffix}"
                (drivers / name).symlink_to(peers / name)
            for variant, path in variants.items():
                name = f"{variant}-{suffix}"
                (drivers / name).symlink_to(path)
                metadata["binaries"][name] = sha(path)
        # The upstream driver checks every executable against these hashes.
        (drivers / "build.json").write_text(json.dumps(metadata))
        command = [
            sys.executable, jai / "bench/direct.py", "--goose", args.goose.resolve(),
            "--bin-dir", drivers, "--output", args.output, "--samples", str(args.samples),
            "--sample-ms", str(args.sample_ms), "--engines", "blood", *args.peers, *variants,
            "--suites",
        ]
        if args.records is not None:
            command.extend(["records", "--records", args.records.resolve()])
        else:
            command.extend(["substring", "operations", "byteset"])
        if args.boundary:
            command.append("boundary")
        if args.cpu is not None:
            command.extend(["--cpu", str(args.cpu)])
        subprocess.run(command, check=True)


if __name__ == "__main__":
    main()
