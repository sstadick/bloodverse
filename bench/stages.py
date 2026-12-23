#!/usr/bin/env python3
"""Time cumulative BAM decoding and counting stages against independent checksums."""

import argparse
from datetime import datetime, timezone
import gzip
import json
import os
from pathlib import Path
import platform
from statistics import median
import subprocess
import tempfile
import time

from scaling import file_id, fingerprint, host_cpu, index_info, order, programs, save, TIME

STAGES = ("blocks", "records", "indexed", "runs", "pileup")
BIN = Path(__file__).resolve().parents[1] / "target/stages"


def reference(path):
    import pysam

    raw = 0
    with gzip.open(path, "rb") as stream:
        while chunk := stream.read(1024 * 1024):
            raw += len(chunk)
    spans = 0
    with pysam.AlignmentFile(str(path), "rb", require_index=True) as bam:
        lengths = bam.lengths
        for row in bam:
            if row.is_unmapped or row.reference_id < 0 or row.reference_start < 0:
                continue
            # The benchmark inputs have nonempty, reference-consuming
            # CIGARs. Use CIGAR statistics for any one-base fetch span.
            n = row.reference_length or 0
            if n == 1:
                counts = row.get_cigar_stats()[0]
                n = sum(counts[i] for i in (0, 2, 3, 7, 8))
            spans += max(0, min(lengths[row.reference_id] - row.reference_start, n))
    return {stage: raw if stage == "blocks" else spans for stage in STAGES}, pysam.__version__


def schedule(info):
    names = list(info["programs"])
    controls = info["blocks_controls"]
    if "Blood" not in names or not set(controls).issubset(names) or "Blood" in controls:
        raise ValueError("missing benchmark build or unsupported controls")
    for r, stage, name in order(list(STAGES), names, info["rounds"]):
        if stage == "blocks" or name not in controls:
            yield r, stage, name


def measurements(info):
    actual = [(r["round"], r["stage"], r["program"]) for r in info["runs"]]
    if info["rounds"] < 1 or actual != list(schedule(info)):
        raise ValueError("incomplete or duplicate samples")
    if len({info["expected"][stage] for stage in STAGES[1:]}) != 1:
        raise ValueError("inconsistent span checks")
    for stage in STAGES:
        for name in info["programs"]:
            if stage != "blocks" and name in info["blocks_controls"]:
                continue
            rows = [row for row in info["runs"] if row["stage"] == stage and row["program"] == name]
            if any(row["check"] != info["expected"][stage] or min(row["wall_ns"], row["max_rss_kib"]) <= 0
                   for row in rows):
                raise ValueError(f"invalid results for {stage} in {name}")
            times = [row["wall_ns"] / 1e9 for row in rows]
            peak = median(row["max_rss_kib"] for row in rows) / 1024
            yield stage, name, median(times), peak, min(times), max(times)


def show(info):
    for stage, name, wall, peak, low, high in measurements(info):
        print(f"{stage:10} {name:14} {wall:7.3f} s {peak:6.1f} MiB   {low:.3f}–{high:.3f} s")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--input", type=Path)
    parser.add_argument("--program", action="append", default=[], metavar="LABEL=PATH",
                        help="compare another build supporting all five stages")
    parser.add_argument("--blocks-control", action="append", default=[], metavar="LABEL=PATH",
                        help="compare a program supporting the blocks stage")
    parser.add_argument("--cpu", type=int)
    parser.add_argument("--samples", type=int, default=5)
    parser.add_argument("--save", type=Path)
    parser.add_argument("--report", type=Path)
    args = parser.parse_args()
    if args.report:
        show(json.loads(args.report.read_text()))
        return
    if not args.input or not args.save or args.cpu not in os.sched_getaffinity(0) or args.samples < 1:
        parser.error("supply --input, --save, a valid --cpu and a positive sample count")
    if args.save.exists() or args.save.is_symlink():
        parser.error("choose a new result file")
    os.sched_setaffinity(0, [args.cpu])
    names = programs(BIN, [*args.program, *args.blocks_control], parser)
    controls = [option.split("=", 1)[0] for option in args.blocks_control]
    expected, version = reference(args.input)
    info = dict(programs={k: file_id(path) for k, path in names.items()}, blocks_controls=controls,
                input=file_id(args.input), index=index_info(args.input),
                platform=platform.platform(), cpu=host_cpu(), driver_sha256=fingerprint(Path(__file__)),
                start_utc=datetime.now(timezone.utc).isoformat(), pysam=version,
                affinity=[args.cpu], expected=expected, rounds=args.samples, runs=[])
    with tempfile.TemporaryDirectory() as tmp:
        stats = Path(tmp) / "time"
        for r, stage, name in schedule(info):
            command = [TIME, "-f", "%M", "-o", stats, names[name], stage, args.input]
            start = time.perf_counter_ns()
            actual = subprocess.check_output(command)
            wall = time.perf_counter_ns() - start
            if int(actual) != expected[stage]:
                raise ValueError(f"{stage} produced {actual!r}, expected {expected[stage]}")
            print(r, stage, name, f"{wall / 1e9:.3f} s verified", flush=True)
            info["runs"].append(dict(round=r, stage=stage, program=name, wall_ns=wall, max_rss_kib=int(stats.read_text()),
                                     check=int(actual)))
    save(info, args.save)
    show(info)


if __name__ == "__main__":
    main()
