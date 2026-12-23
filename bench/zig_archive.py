#!/usr/bin/env python3
"""Recompute the November Zigverse checkpoints and verify the matching Bloodverse workloads."""

import argparse
import csv
from hashlib import sha256
import json
import math
from pathlib import Path
from statistics import median
import subprocess
import sys

from scaling import outputs, summary

RESULTS = Path(__file__).resolve().parent / "results"
RUNS = RESULTS / "2026-11-26/zig/runs.json"
SCALING = RESULTS / "2026-12-23/scaling"
REVISION = "17bdeb348ab619db53feba763fdfa97ba210ee94"
STEPS = ("1m-queue", "tuned", "release")
CONTROLS = {"queue": "bam-base-depth-t8.json", "queue-rss": "bam-base-depth-io-rss-t8.json"}
CASES = {
    "bam-only-depth-t1": "ports/bam-only",
    "bam-only-depth-t8": "ports/bam-only",
    "bam-base-depth-t1": "ports/bam-base",
    "bam-base-depth-t8": "ports/bam-base",
    "cram-only-depth-t8": "cram/cram-only",
    "cram-base-depth-t8": "cram/cram-base",
    "bam-only-depth-mates-bgzf-t8": "ports/spike-only",
    "bam-base-depth-mates-bgzf-t8": "ports/spike-base",
    "merge-bgzf-1m": "ports/merge",
    "merge-chr20": "ports/serial",
}


def checkpoints():
    for case, report in CASES.items():
        for step in STEPS if not case.startswith("merge") else ["release"]:
            yield f"{step}/{case}.json", report, step, case
    case = "bam-base-depth-t8"
    for step, filename in CONTROLS.items():
        yield filename, CASES[case], step, case


def expected_flags(case):
    if case.startswith("merge"):
        return ["-Z", "-T", "4", "-L", "2"] if "bgzf" in case else []
    flags = ["-t", case[-1]]
    if case.startswith("cram"):
        return flags + ["-r", "paper-chr20.fa"]
    if "mates" in case:
        return flags + ["-m", "-Z", "-T2"]
    return flags


def extract(repo):
    # Preserve the samples, drop local file paths and retain the input
    # identities, build hashes and digest of each original JSON file.
    data = {}
    for key, *_ in checkpoints():
        path = key if key in CONTROLS.values() else "checkpoints/" + key
        raw = subprocess.check_output(["git", "-C", repo, "show", f"{REVISION}:bench/{path}"])
        doc = json.loads(raw)
        doc["source_sha256"] = sha256(raw).hexdigest()
        doc["input"] = Path(doc["input"]).name
        doc.pop("work_dir", None)
        if "flags" in doc:
            doc["flags"] = [Path(s).name if s.startswith("/") else s for s in doc["flags"]]
        if "auxiliary_inputs" in doc:
            doc["auxiliary_inputs"] = {Path(p).name: h for p, h in doc["auxiliary_inputs"].items()}
        for run in doc["programs"].values():
            for field in ("path", "binary", "version"):
                run.pop(field, None)
        data[key] = doc
    return {"revision": REVISION, "checkpoints": data}


def check_samples(name, run, rounds):
    if run["warmup_s"] <= 0 or run["output_bytes"] <= 0:
        raise ValueError(f"bad warmup or output size in {name}")
    for metric, key in (("wall_s", "median_s"), ("cpu_s", "median_cpu_s"),
                        ("peak_rss_kib", "median_peak_rss_kib")):
        if metric != "wall_s" and metric not in run:
            continue
        series = run[metric]
        if len(series) != rounds or not all(math.isfinite(x) and x > 0 for x in series):
            raise ValueError(f"bad {metric} samples for {name}")
        if median(series) != run[key]:
            raise ValueError(f"bad {key} for {name}")


def validate(data):
    docs = data["checkpoints"]
    if data["revision"] != REVISION or set(docs) != {key for key, *_ in checkpoints()}:
        raise ValueError("missing or unexpected checkpoints")
    builds = {}
    rows = []
    for key, report, step, case in checkpoints():
        doc = docs[key]
        now = json.loads((SCALING / (report + ".json")).read_text())
        list(summary(now))
        expected = outputs(now)[0]
        cfg = now["config"]
        flags = doc.get("flags", doc.get("options"))
        rounds = 7 if case == "bam-only-depth-t8" and step in ("tuned", "release") else 3
        if (doc["affinity"] != list(range(8)) or doc["command"] != cfg["command"]
                or doc["cpu"] != cfg["cpu"] or flags != expected_flags(case) or doc["rounds"] != rounds
                or ("input_bytes" in doc and doc["input_bytes"] != cfg["input"]["bytes"])
                or doc["input_sha256"] != cfg["input"]["sha256"]
                or doc["output_sha256"] != expected["output_sha256"]):
            raise ValueError(f"workload mismatch for {key}")
        refs = list(doc.get("auxiliary_inputs", {}).values())
        # The earliest CRAM only-depth file recorded the FASTA name alone.
        if key == "1m-queue/cram-only-depth-t8.json":
            if refs or doc["flags"][-2:] != ["-r", "paper-chr20.fa"]:
                raise ValueError(f"unexpected reference metadata for {key}")
        elif refs != ([cfg["reference"]["sha256"]] if "reference" in cfg else []):
            raise ValueError(f"reference mismatch for {key}")
        programs = doc["programs"]
        if case.startswith("merge"):
            names = {"Rust", "Mojo", "Goose", "Zig fast uring", "Zig safe uring",
                     "Zig fast buffered", "Zig fast threaded"}
        else:
            names = {"Rust", "Goose", "Zig fast", "Zig safe"}
            if "reference" not in cfg:
                names.add("Mojo")
        if step in CONTROLS:
            names.add("Zig fast control")
            if step == "queue-rss":
                names.add("Zig fast buffered")
        if set(programs) != names:
            raise ValueError(f"missing or extra programs in {key}")
        for program, run in programs.items():
            check_samples(key + " " + program, run, doc["rounds"])
            label = ("Zig" if program.startswith("Zig fast") else
                     "ZigSafe" if program.startswith("Zig safe") else program)
            build = step
            if step in CONTROLS:
                build = "1m-queue" if program == "Zig fast control" else "queue"
            if builds.setdefault((build, label), run["sha256"]) != run["sha256"]:
                raise ValueError(f"changed build in {key}")
            if (step == "release" or not program.startswith("Zig")) and cfg["executables"][label] != run["sha256"]:
                raise ValueError(f"different binary for {program} in {key}")
            if "-Z" not in flags and run["output_bytes"] != expected["output_bytes"]:
                raise ValueError(f"output length mismatch in {key}")
            rows.append([step, case, program, doc["rounds"], median(run["wall_s"]),
                         run.get("median_cpu_s", ""), run.get("median_peak_rss_kib", ""),
                         run["output_bytes"], run["sha256"], doc["input_sha256"], doc["output_sha256"]])
    return rows


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    args = parser.add_mutually_exclusive_group()
    args.add_argument("--extract", type=Path, metavar="ZIGVERSE", help="emit the archive from a local Git checkout")
    args.add_argument("--csv", action="store_true", help="print the verified medians")
    opts = parser.parse_args()
    data = extract(opts.extract) if opts.extract else json.loads(RUNS.read_text())
    rows = validate(data)
    if opts.extract:
        print(json.dumps(data, indent=2))
    elif opts.csv:
        out = csv.writer(sys.stdout, lineterminator="\n")
        out.writerow(("checkpoint", "workload", "program", "rounds", "median_wall_s", "median_cpu_s",
                      "median_peak_rss_kib", "file_bytes", "executable_sha256", "input_sha256", "output_sha256"))
        out.writerows(rows)
    else:
        print(f"Verified {len(data['checkpoints'])} Zigverse reports, {len(rows)} medians and "
              f"{sum(row[3] for row in rows)} timed runs against {len(CASES)} Bloodverse cases")


if __name__ == "__main__":
    main()
