#!/usr/bin/env python3
"""Time both directions of the Biofast bedcov benchmark with verified outputs."""

import argparse
from datetime import datetime, timezone
import os
from pathlib import Path
import platform
import subprocess
import tempfile

from scaling import display, file_id, fingerprint, host_cpu, measure, order, programs, save

ROOT = Path(__file__).resolve().parents[1]
# Decoded output digests for the original Biofast v1 BED files.
CHECKS = {
    "g2r": "e882024c5ad32d9b11bc27c28d20f16c4eb0a2f63430d9ebee6b67c55ed58bbd",
    "r2g": "13772fbae4ce9cbea5108032990f25aeec865c1dbc261f214e3b738ef896331d",
}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--data", required=True, type=Path, help="unpacked Biofast v1 directory")
    parser.add_argument("--program", action="append", default=[], metavar="LABEL=PATH")
    parser.add_argument("--scratch", type=Path, default=Path(tempfile.gettempdir()))
    parser.add_argument("--out", type=Path, required=True, help="new directory for JSON results")
    parser.add_argument("--cpu", type=int, required=True)
    parser.add_argument("--samples", type=int, default=5)
    args = parser.parse_args()
    if args.samples <= 0 or args.cpu not in os.sched_getaffinity(0):
        parser.error("choose a positive round count and an available CPU")
    os.sched_setaffinity(0, [args.cpu])
    default = ROOT / "target/bedcov"
    names = programs(default, [f"Block={default}", f"Tree={default}", *args.program], parser)
    files = [args.data / "ex-rna.bed", args.data / "ex-anno.bed"]
    inputs = {f.name: file_id(f) for f in files}
    args.out.mkdir()
    for case in ("g2r", "r2g"):
        config = dict(command="bedcov", inputs=inputs, file_order=[p.name for p in files],
                      flags={"1": []}, extra={"Block": ["--block"], "Tree": ["--tree"]}, rounds=args.samples,
                      affinity=[args.cpu], platform=platform.platform(), expected_sha256=CHECKS[case],
                      executables={k: fingerprint(v) for k, v in names.items()},
                      cpu=host_cpu(), driver_sha256=fingerprint(Path(__file__)),
                      filesystem=subprocess.check_output(["stat", "-f", "-c", "%T", args.scratch], text=True).strip())
        info = dict(config=config, start_utc=datetime.now(timezone.utc).isoformat(), runs=[])
        with tempfile.TemporaryDirectory(dir=args.scratch) as work:
            for r, n, key in order([1], list(names), args.samples):
                cmd = [names[key], *files, *config["extra"].get(key, [])]
                result = measure(cmd, Path(work), False, redirect=True)
                if result["output_sha256"] != CHECKS[case]:
                    raise ValueError(f"{case} {key} output differs from Biofast v1 reference")
                info["runs"].append(dict(round=r, threads=n, engine=key, **result))
                save(info, args.out / (case + ".json"))
                print(case, key, r, f"{result['wall_ns'] / 1e9:.3f} s verified", flush=True)
        display(info)
        files.reverse()


if __name__ == "__main__":
    main()
