#!/usr/bin/env python3
"""Run the pinned memchr corpus with Blood and Jaiverse's Rebar comparison driver."""

import argparse
import importlib.util
import json
from pathlib import Path
import subprocess
import sys
import tempfile

from siblings import ROOT, sha


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--jaiverse", required=True, type=Path)
    parser.add_argument("--memchr", required=True, type=Path)
    parser.add_argument("--output", required=True, type=Path)
    parser.add_argument("--rounds", type=int, default=3, help="0 for verification only")
    parser.add_argument("--cpu", type=int)
    parser.add_argument("--peers", nargs="+", default=[], choices=["jai", "goose", "rust", "mojo", "memchr"])
    parser.add_argument("--time-ms", type=int, default=100)
    parser.add_argument("--warmup-ms", type=int, default=50)
    args = parser.parse_args()
    if args.output.exists():
        parser.error("choose a new directory for the results")
    base = args.jaiverse.resolve()
    peer = base / "target/compare"
    blood = ROOT / "target/blood-rebar"
    if not blood.is_file() or not (peer / "rebar").is_file():
        parser.error("run make bench-rebar-build and build the peer drivers in Jaiverse")
    # Extend the driver's engine registry in memory. It exports a clean
    # copy of memchr and checks fixture identity, counts and executable hashes.
    spec = importlib.util.spec_from_file_location("driver", base / "bench/rebar/run.py")
    driver = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(driver)
    driver.ENGINES["blood"] = "blood/bstr"
    with tempfile.TemporaryDirectory(prefix="bloodverse-rebar-") as tmp:
        binaries = Path(tmp)
        for name in ["rebar", "memchr-rebar", *(e + "-rebar" for e in args.peers if e != "memchr")]:
            (binaries / name).symlink_to(peer / name)
        (binaries / "blood-rebar").symlink_to(blood)
        meta = json.loads((peer / "build.json").read_text())
        meta["binaries"]["blood-rebar"] = sha(blood)
        meta["tools"]["blood"] = subprocess.check_output(["blood", "--version"], text=True).strip()
        for folder in [ROOT / "packages/bstr", ROOT / "bench/rebar"]:
            for path in sorted(folder.glob("*.blood")):
                if not path.name.endswith("_tests.blood"):
                    meta["sources"]["bloodverse/" + str(path.relative_to(ROOT))] = sha(path)
        (binaries / "build.json").write_text(json.dumps(meta))
        sys.argv[1:] = ["--memchr", str(args.memchr.resolve()), "--bin-dir", tmp,
                        "--output", str(args.output), "--rounds", str(args.rounds),
                        "--time-ms", str(args.time_ms), "--warmup-ms", str(args.warmup_ms),
                        "--engines", "blood", *args.peers]
        if args.cpu is not None:
            sys.argv.extend(["--cpu", str(args.cpu)])
        driver.main()


if __name__ == "__main__":
    main()
