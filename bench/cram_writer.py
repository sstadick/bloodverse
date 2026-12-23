#!/usr/bin/env python3
"""Measure complete reference-free BAM to CRAM conversions on one CPU."""

import argparse
from datetime import datetime, timezone
from hashlib import sha256
import json
import os
from pathlib import Path
import platform
from statistics import median
import subprocess
import tempfile
import time

from scaling import ENV, TIME, file_id, fingerprint, host_cpu, order, programs, save

BLOOD = Path(__file__).resolve().parents[1] / "target/cram"


def fingerprint_records(path):
    """Hash the sequence dictionary and ordered records, normalizing CIGAR and tag order."""
    import pysam

    digest = sha256()
    count = 0
    # HTSlib tries to find a CRAI even for a sequential scan. Mute that
    # optional lookup and restore diagnostics before decoding any records.
    quiet = path.suffix == ".cram"
    if quiet:
        previous = pysam.set_verbosity(0)
    try:
        opened = pysam.AlignmentFile(str(path), check_sq=False)
    finally:
        if quiet:
            pysam.set_verbosity(previous)
    with opened as data:
        digest.update(json.dumps(list(zip(data.references, data.lengths))).encode())
        digest.update(b"\n")
        for record in data.fetch(until_eof=True):
            cigar = []
            for code, length in record.cigartuples or ():
                if not length:
                    continue
                if code in (7, 8):
                    code = 0
                if cigar and cigar[-1][0] == code:
                    cigar[-1] = code, cigar[-1][1] + length
                else:
                    cigar.append((code, length))
            if cigar:
                record.cigartuples = cigar
            fields = record.to_string().split("\t")
            digest.update("\t".join(fields[:11] + sorted(fields[11:])).encode())
            digest.update(b"\n")
            count += 1
    return dict(records=count, sha256=digest.hexdigest())


def summarize(info):
    config = info["config"]
    names = list(config["executables"])
    levels = config["levels"]
    actual = [(r["round"], r["level"], r["engine"]) for r in info["runs"]]
    if actual != list(order(levels, names, config["rounds"])):
        raise ValueError("incomplete or duplicated samples")
    for level in levels:
        for name in names:
            rows = [r for r in info["runs"] if r["level"] == level and r["engine"] == name]
            if any(r["decoded"] != config["expected"] for r in rows):
                raise ValueError(f"different records at level {level} in {name}")
            if any(r["wall_ns"] < 1 or r["max_rss_kib"] < 1 or r["bytes"] <= 64 for r in rows):
                raise ValueError(f"invalid measurement at level {level} in {name}")
            times = [r["wall_ns"] / 1e6 for r in rows]
            rss = median(r["max_rss_kib"] for r in rows) / 1024
            size = median(r["bytes"] for r in rows)
            yield level, name, median(times), rss, size, min(times), max(times)


def show(info):
    print("L  program         wall ms    RSS MiB        bytes       wall range ms")
    for level, name, wall, rss, size, low, high in summarize(info):
        print(f"{level}  {name:12} {wall:10.3f} {rss:10.2f} {size:12,.0f} {low:10.3f}–{high:.3f}")


def arguments(name, level):
    if name == "samtools":
        return ["view", "--no-PG", "-O", f"cram,version=3.1,no_ref=1,store_md=1,store_nm=1,"
                f"seqs_per_slice=10000,level={level}", "INPUT"]
    return ["--from-bam", "INPUT", str(level), "1", "10000"]


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--input", type=Path)
    parser.add_argument("--blood", type=Path, default=BLOOD)
    parser.add_argument("--samtools", type=Path)
    parser.add_argument("--program", action="append", default=[], metavar="LABEL=PATH",
                        help="another build with the Blood example CLI")
    parser.add_argument("--cpu", type=int)
    parser.add_argument("--samples", type=int, default=5)
    parser.add_argument("--levels", type=int, nargs="+", choices=range(10), default=[0, 1, 2, 6, 9])
    parser.add_argument("--scratch", type=Path, default=Path(tempfile.gettempdir()))
    parser.add_argument("--save", type=Path)
    parser.add_argument("--report", type=Path)
    args = parser.parse_args()
    if args.report:
        show(json.loads(args.report.read_text()))
        return
    if not args.input or not args.save or args.cpu not in os.sched_getaffinity(0) or args.samples < 1:
        parser.error("supply --input, --save, an allowed --cpu and a positive sample count")
    if len(set(args.levels)) != len(args.levels):
        parser.error("duplicate compression level")
    if args.save.exists() or args.save.is_symlink():
        parser.error("choose a new report path")
    if args.samtools:
        args.program.append("samtools=" + str(args.samtools))
    names = programs(args.blood, args.program, parser)
    os.sched_setaffinity(0, [args.cpu])
    import pysam

    config = dict(
        input=file_id(args.input), expected=fingerprint_records(args.input),
        platform=platform.platform(), cpu=host_cpu(), affinity=[args.cpu],
        rounds=args.samples, levels=args.levels, pysam=pysam.__version__,
        executables={k: fingerprint(v) for k, v in names.items()},
        flags={str(n): {k: arguments(k, n) for k in names} for n in args.levels},
        filesystem=subprocess.check_output(["stat", "-f", "-c", "%T", args.scratch], text=True).strip(),
        driver_sha256=fingerprint(Path(__file__)))
    if args.samtools:
        config["samtools"] = subprocess.check_output([args.samtools, "--version"], text=True).splitlines()[:2]
    info = dict(config=config, start_utc=datetime.now(timezone.utc).isoformat(), runs=[])
    with tempfile.TemporaryDirectory(prefix="bloodverse-encode-", dir=args.scratch) as tmp:
        path = Path(tmp) / "out.cram"
        stats = Path(tmp) / "time"
        for r, level, name in order(args.levels, list(names), args.samples):
            flags = [args.input if arg == "INPUT" else arg for arg in config["flags"][str(level)][name]]
            cmd = [TIME, "-f", "%U %S %M", "-o", stats, names[name], *flags]
            start = time.perf_counter_ns()
            with path.open("wb") as out:
                subprocess.run(cmd, stdout=out, check=True, env=ENV)
            elapsed = time.perf_counter_ns() - start
            user, system, peak = stats.read_text().split()
            decoded = fingerprint_records(path)
            if decoded != config["expected"]:
                raise ValueError(f"{name} level {level} produced {decoded}, expected {config['expected']}")
            info["runs"].append(dict(round=r, level=level, engine=name, wall_ns=elapsed,
                                     user_s=float(user), system_s=float(system), max_rss_kib=int(peak),
                                     bytes=path.stat().st_size, sha256=fingerprint(path), decoded=decoded))
            print(r, level, name, f"{elapsed / 1e6:.3f} ms, {path.stat().st_size:,} bytes verified", flush=True)
    save(info, args.save)
    show(info)


if __name__ == "__main__":
    main()
