#!/usr/bin/env python3
"""Render measured Perbase times as one table per input and comparison build set."""

import argparse
import csv
import io
import json
from pathlib import Path
import sys

from thread_tables import measurements, write_csv as write_samples

ROOT = Path(__file__).resolve().parent / "results/2026-12-23/scaling"
ENGINES = ("Blood", "Zig", "ZigSafe", "Mojo", "C", "Goose", "Rust", "G3", "R7", "Trained")
LABEL = {"ZigSafe": "Zig Safe", "G3": "Goose G3", "R7": "Rust R7"}
CHROM = "only fast pairs individual base mates merge serial"


def groups():
    yield "Chromosome 20 and its TSV, current build", "current", CHROM
    yield "Whole genome, Blood and Zig, null output", "updated", "only base mates merge serial"
    yield "10 Mb BAM, Blood and Zig", "short", "bam-only bam-base"
    yield "10 Mb CRAM with FASTA, Blood and Zig", "short", "cram-only cram-base"
    yield "Dense 100 kb BAM, Blood and Zig", "short", "spike-only spike-base"
    yield "Chromosome 20 and its TSV, matched CPU limits", "matched", CHROM
    yield "Matched CPUs before byte interning and decimal pairs", "rivals", CHROM
    yield "Whole genome, earlier build, null output", "genome", "only"
    yield "Chromosome 20 BAM, eight builds at 32 threads", "full", "only fast pairs base mates"
    yield "Chromosome 20 and its TSV, original scaling run", "", CHROM
    yield "10 Mb BAM", "ports", "bam-only bam-base"
    yield "10 Mb CRAM with FASTA", "cram", "cram-only cram-base"
    yield "10 Mb CRAM without FASTA", "free", "only base"
    yield "Dense 100 kb BAM, mates and BGZF", "ports", "spike-only spike-base"
    yield "First million TSV rows, BGZF", "ports", "merge"
    yield "All 20.7 million TSV rows, plain", "ports", "serial"
    yield "Single 1 Mb BED interval on chromosome 1", "region", "base mates"


def sections():
    # Never merge runs from separate comparison lineups, even if all
    # workload names coincide. A program can have multiple build IDs.
    for title, folder, cases in groups():
        paths = [ROOT / folder / (stem + ".json") for stem in cases.split()]
        if folder == "updated":
            paths = [p for p in paths if p.exists()]
        samples = list(measurements(paths))
        if not samples:
            raise ValueError(f"empty group {title}")
        config = json.loads(paths[0].read_text())["config"]
        names = [k for k in ENGINES if k in config["executables"]]
        if set(names) != set(config["executables"]):
            raise ValueError(f"unknown engine in {title}")
        mode = "null" if "output_mode" in config else config["filesystem"]
        build = config["executables"]["Blood"][:12]
        yield title, folder, mode, build, names, samples


def write_csv(stream):
    groups = list(sections())
    columns = [k for k in ENGINES if any(k in names for _, _, _, _, names, _ in groups)]
    out = csv.writer(stream, lineterminator="\n")
    out.writerow(("comparison", "command", "threads", "logical_cpus", "destination", "blood_build", "source",
                  *[LABEL.get(k, k) + " (s)" for k in columns]))
    for title, _, mode, build, _, cases in groups:
        for path, _, name, rows in cases:
            config = json.loads(path.read_text())["config"]
            limits = config.get("affinity_by_budget", {})
            for n, row in rows.items():
                cpus = len(limits.get(str(n), config["affinity"]))
                out.writerow((title, name, n, cpus, mode, build, path.relative_to(ROOT).as_posix(),
                              *[f"{row[e][0]:.9f}" if e in row else "" for e in columns]))


def markdown():
    yield """# Perbase elapsed time by input, command, threads and implementation

[Download the comparison CSV](wall.csv) · [CPU time, memory and ranges](summary.csv)
· [November comparison](ports/README.md#earlier-measurements-from-26-november)
· [How Zig caught up with Mojo and Goose](../../2026-11-26/zig/README.md)

Each number is the median wall time in seconds over three runs on a Ryzen
9 3950X. Bold indicates the lowest median in a row. Close differences
can be smaller than run-to-run variation. Open a command link for raw
samples or the method for the full experiment. Compare within a row.
The [16-CPU repeat](current/README.md#repeating-base-depth-at-16-cpus)
reports 12 further rounds for the one setting on the current
chromosome 20 build where Blood and Zig’s time ranges overlapped.
Empty CSV cells mean the build did not run in that comparison.
The CSV distinguishes requested threads from the number of logical
CPUs available to the entire process, including helper threads.

Depth uses `-t` and one-million-base chunks. Compressed merge uses
`-T` with level 2 BGZF. Plain merge is serial. The dense BAM uses a
single counting job and two compression workers. Whole-genome timings
include formatting, with stdout discarded after separate verification
runs. All other timings include writing regular files on tmpfs.

Zig is ReleaseFast. Zig Safe is ReleaseSafe. Goose and Rust are the
[November comparison builds](ports/README.md#executables). Goose G3
and Rust R7 are [tuned builds](README.md). Only R7 enables `--seqair`
for base counts. The Blood hash identifies the exact executable in
each series. The [compiler study](compiler/README.md) explains why
rebuilding can change timings even when the algorithm stays the same.
"""
    for title, folder, mode, build, names, cases in sections():
        report = (Path(folder) / "README.md").as_posix()
        yield f"## {title}\n"
        yield f"[Method and samples]({report}) · Blood `{build}` · {mode} output\n"
        yield "| Command | Threads | " + " | ".join(LABEL.get(e, e) for e in names) + " |"
        yield "| --- |" + " ---: |" * (1 + len(names))
        for path, _, name, rows in cases:
            for n, row in rows.items():
                best = min(s[0] for s in row.values())
                values = [f"**{row[k][0]:.3f}**" if row[k][0] == best else f"{row[k][0]:.3f}" for k in names]
                yield f"| [{name}]({path.relative_to(ROOT)}) | {n} | " + " | ".join(values) + " |"
        yield ""


def exports():
    """Derive both CSV files and the overview from the checked raw samples."""
    wide = io.StringIO()
    write_csv(wide)
    detailed = io.StringIO()
    # Include controls and earlier builds even when they have no wide table.
    paths = sorted(ROOT.rglob("*.json"), key=lambda p: (p.parent != ROOT, p.relative_to(ROOT).as_posix()))
    write_samples(paths, detailed)
    return {
        "overview.md": "\n".join(markdown()).rstrip() + "\n",
        "wall.csv": wide.getvalue(),
        "summary.csv": detailed.getvalue(),
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    mode = parser.add_mutually_exclusive_group()
    mode.add_argument("--csv", action="store_true", help="write wide CSV with seconds to nine decimal places")
    mode.add_argument("--write", action="store_true", help="regenerate overview.md, wall.csv and summary.csv")
    mode.add_argument("--check", action="store_true", help="verify all three exports without running any programs")
    args = parser.parse_args()
    if args.write or args.check:
        stale = []
        for name, text in exports().items():
            path = ROOT / name
            data = text.encode("utf-8")
            if path.is_file() and path.read_bytes() == data:
                continue
            if args.write:
                path.write_bytes(data)
            else:
                stale.append(name)
        if stale:
            parser.error(f"run python3 bench/overview.py --write to refresh {', '.join(stale)}")
        print("Perbase overview and both CSV files match the verified samples.")
    elif args.csv:
        write_csv(sys.stdout)
    else:
        print("\n".join(markdown()).rstrip())


if __name__ == "__main__":
    main()
