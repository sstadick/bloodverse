#!/usr/bin/env python3
"""Check matching output and benchmark BAM and CRAM depth on synthetic or supplied files."""

import argparse
import hashlib
import json
import os
from pathlib import Path
import platform
import random
import statistics
import subprocess
import tempfile
import time

ROOT = Path(__file__).resolve().parents[1]
BLOOD = ROOT / "target/blood-perbase"
ENV = dict(os.environ, RUST_LOG="error")


def reference_for(path, case, axes):
    """Generate an indexed local reference for the CRAM encoder and every reader."""
    import pysam

    with path.open("w") as out:
        for tid in range(axes + (512 if case == "sparse" else 0)):
            out.write(f">ref{tid}\n")
            out.write(("ACTG" * 20 + "\n") * (12500 if tid < axes else 1))
    pysam.faidx(str(path))


def sequence(start, shape):
    # Reference-matched reads with single mismatches and the specified
    # clipping, skips and indels. Keeping this separate from the original
    # BAM generator preserves existing workloads and input fingerprints.
    ref = ("ACTG" * 114)[start % 4:]
    bases = (ref[:150], ref[:75] + "A" + ref[75:149],
             "GCT" + ref[:60] + ref[64:151], ref[:12] + ref[313:451],
             ref[:75] + "NN" + ref[77:150])[shape]
    return bases[:37] + "N" + bases[38:]


def encode_cram(path, reference, version):
    import pysam

    dest = path.with_suffix(".cram")
    pysam.view("--no-PG", "-C", "-T", str(reference), "--output-fmt-option", f"version={version}",
               "-o", str(dest), str(path), catch_stdout=False)
    pysam.index(str(dest))
    return dest


def generate(path, case, reads, axes, mates=False, *, for_cram=False):
    import pysam

    rng = random.Random(137)
    length = 1_000_000
    count = axes if case != "sparse" else axes + 512
    header = {"HD": {"VN": "1.6", "SO": "coordinate"},
              "SQ": [{"SN": f"ref{i}", "LN": length if not for_cram or i < axes else 80} for i in range(count)]}
    with pysam.AlignmentFile(path, "wb", header=header) as out:
        shapes = ("150M", "75M1I74M", "3S60M4D87M", "12M301N138M", "1H75=2X73M")
        for tid in range(axes):
            row = pysam.AlignedSegment(out.header)
            row.reference_id = tid
            row.mapping_quality = 60
            row.query_sequence = "ACTG" * 37 + "TG"
            row.query_qualities = [30] * 150
            n = reads if case != "sparse" else max(1, reads // 100)
            size = 10000 if case == "cluster" else length - 500
            if mates:
                # Half overlapping, half disjoint. Names identify pairs
                # even when many nearby pairs are interleaved in the BAM.
                pairs = []
                for i in range(max(1, n // 2)):
                    start = rng.randrange(size)
                    other = start + (68 if i % 2 else 241)
                    pairs.extend([(start, i, other), (other, i, start)])
                row.next_reference_id = tid
                row.cigarstring = "150M"
                for start, i, other in sorted(pairs):
                    row.query_name = f"pair-{tid}-{i}"
                    row.reference_start = start
                    row.next_reference_start = other
                    if for_cram:
                        row.query_sequence = sequence(start, 0)
                        row.query_qualities = [30] * 150
                    row.flag = 99 if start < other else 147
                    row.template_length = other - start + (150 if start < other else -150)
                    out.write(row)
                continue
            for i, start in enumerate(sorted(rng.randrange(size) for _ in range(n))):
                row.query_name = f"r{tid}_{i}"
                row.reference_start = start
                row.flag = [0, 16, 0, 0, 1024][i % 5]
                row.cigarstring = shapes[i % len(shapes)]
                if for_cram:
                    row.query_sequence = sequence(start, i % len(shapes))
                    row.query_qualities = [30] * 150
                out.write(row)
    pysam.index(str(path))


def digest(stream):
    sha = hashlib.sha256()
    size = 0
    while chunk := stream.read(262144):
        sha.update(chunk)
        size += len(chunk)
    return sha.hexdigest(), size


def fingerprint(path):
    with path.open("rb") as f:
        return digest(f)[0]


def output(command):
    with subprocess.Popen(command, stdout=subprocess.PIPE, env=ENV) as proc:
        result = digest(proc.stdout)
        if proc.wait():
            raise subprocess.CalledProcessError(proc.returncode, command)
        return result


def sample(command):
    start = time.perf_counter_ns()
    subprocess.run(command, stdout=subprocess.DEVNULL, env=ENV, check=True)
    return time.perf_counter_ns() - start


def peak_rss(command):
    # Run a separate pass via GNU time. A direct fork inherits the Python
    # driver's memory high-water mark until exec, biasing wait4 measurements.
    if platform.system() != "Linux" or not Path("/usr/bin/time").exists():
        return None
    with tempfile.TemporaryDirectory(prefix="bloodverse-rss-") as tmp:
        peak = Path(tmp) / "peak"
        subprocess.run(["/usr/bin/time", "-f", "%M", "-o", peak, *command],
                       stdout=subprocess.DEVNULL, env=ENV, check=True)
        return int(peak.read_text())


def measure(programs, path, args, threads, reference=None):
    command = [args.command, path, "-t", str(threads), "-c", str(args.chunk)]
    if reference:
        command.extend(["-r", reference])
    if args.mates:
        command.append("-m")
    if args.buffer_gb is not None:
        command.extend(["-C", str(args.buffer_gb)])
    jobs = {label: [exe, *command] for label, exe in programs.items()}
    outputs = {label: output(argv) for label, argv in jobs.items()}
    if len(set(outputs.values())) != 1:
        raise AssertionError(f"mismatched outputs for {command}: {outputs}")
    rows = {label: [] for label in programs}
    labels = list(programs)
    for i in range(args.samples):
        k = i % len(labels)
        for label in labels[k:] + labels[:k]:
            rows[label].append(sample(jobs[label]))
    peaks = {label: peak_rss(cmd) for label, cmd in jobs.items()}
    for label, timings in rows.items():
        ms = statistics.median(timings) / 1e6
        peak = peaks[label] or "n/a"
        print(f"{path.name:20} {threads:3} {label:15} {ms:10.2f} ms  {peak:8} KiB", flush=True)
    return {"input": path.name, "input_sha256": fingerprint(path), "threads": threads,
            **({"reference_sha256": fingerprint(reference)} if reference else {}),
            "outputs": outputs, "samples_ns": rows, "max_rss_kib": peaks}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--blood", type=Path, default=BLOOD, help="optimized blood-perbase executable")
    parser.add_argument("--buffer-gb", type=float, help="pass this per-worker output budget to all executables")
    parser.add_argument("--program", action="append", default=[], metavar="LABEL=PATH")
    parser.add_argument("--command", choices=["only-depth", "base-depth"], default="only-depth")
    parser.add_argument("--bam", type=Path, action="append", default=[], help="use an indexed BAM instead of generating")
    parser.add_argument("--cram", type=Path, action="append", default=[], help="use a local indexed CRAM")
    parser.add_argument("--reference", type=Path, help="use this indexed FASTA with local input files")
    parser.add_argument("--cram-version", choices=["3.0", "3.1"], help="generate reference-backed CRAM")
    parser.add_argument("--case", choices=["sparse", "spread", "cluster"], action="append", default=[])
    parser.add_argument("--reads", type=int, default=200000, help="reads per occupied axis, divided by 100 for sparse")
    parser.add_argument("--axes", type=int, default=4)
    parser.add_argument("--threads", type=int, action="append", default=[])
    parser.add_argument("--mates", action="store_true")
    parser.add_argument("--chunk", type=int, default=1000000)
    parser.add_argument("--samples", type=int, default=5)
    parser.add_argument("--save", type=Path)
    args = parser.parse_args()
    if args.save and args.save.exists():
        parser.error("choose a new path for --save")
    if min(args.samples, args.reads, args.axes, args.chunk, *(args.threads or [1])) < 1:
        parser.error("input sizes, threads and samples must be positive")
    if args.reference and not (args.bam or args.cram):
        parser.error("--reference is for local input files")
    if (args.bam or args.cram) and (args.case or args.cram_version):
        parser.error("choose generated cases or local inputs")
    if args.buffer_gb is not None and not 0 < args.buffer_gb <= 1000000:
        parser.error("use a positive output budget of at most 1000000")
    programs = {"Blood": args.blood.resolve()}
    for spec in args.program:
        label, sep, path = spec.partition("=")
        if not sep or not path or not label or label in programs:
            parser.error("give each --program a unique LABEL=PATH")
        programs[label] = Path(path).resolve()
    info = {
        "command": args.command, "chunksize": args.chunk, "mates": args.mates,
        "buffer_gb": args.buffer_gb,
        "machine": platform.machine(), "platform": platform.system(),
        "affinity": sorted(os.sched_getaffinity(0)) if hasattr(os, "sched_getaffinity") else None,
        "executables": {label: fingerprint(path) for label, path in programs.items()},
        "results": [],
    }
    with tempfile.TemporaryDirectory(prefix="bloodverse-depth-") as tmp:
        paths = [(p, args.reference) for p in args.bam + args.cram]
        if not paths:
            import pysam
            info["generator"] = dict(reads=args.reads, axes=args.axes, pysam=pysam.__version__, seed=137)
            if args.cram_version:
                info["generator"]["cram_version"] = args.cram_version
            paths = []
            for case in args.case or ["sparse", "spread", "cluster"]:
                path = Path(tmp) / f"{case}.bam"
                generate(path, case, args.reads, args.axes, args.mates, for_cram=bool(args.cram_version))
                reference = None
                if args.cram_version:
                    reference = path.with_suffix(".fa")
                    reference_for(reference, case, args.axes)
                    path = encode_cram(path, reference, args.cram_version)
                paths.append((path, reference))
        for path, reference in paths:
            for threads in args.threads or [1, 6]:
                info["results"].append(measure(programs, path, args, threads, reference))
    if args.save:
        with args.save.open("x") as f:
            json.dump(info, f, indent=2)
            f.write("\n")


if __name__ == "__main__":
    main()
