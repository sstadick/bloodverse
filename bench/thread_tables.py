#!/usr/bin/env python3
"""Print Markdown tables from verified per-thread Perbase measurements."""

import argparse
import csv
import json
from pathlib import Path
from statistics import median
import sys

from scaling import outputs, summary


def label(config):
    command = config["command"]
    flags = next(iter(config["flags"].values()))
    if command == "merge-adjacent":
        return command + (" (BGZF)" if "-Z" in flags else " (plain)")
    extra = "".join(f" {flag}" for flag in ("-m", "-x", "-n") if flag in flags)
    return command + extra + (" (BGZF)" if "-Z" in flags else "")


def workload(info, program):
    cfg = info["config"]
    output = outputs(info)[0]
    # A replay can have a different set of comparison programs and may
    # carry an expected digest originally established by the baseline.
    ignored = {"executables", "driver_sha256", "expected_sha256", "extra"}
    match = {key: value for key, value in cfg.items() if key not in ignored}
    match["extra"] = cfg["extra"][program]
    match["output"] = output["output_sha256"], output["output_bytes"]
    return match


def measurements(paths):
    """Reject comparisons with changing binaries, host, affinity or round count."""
    identity = None
    for path in paths:
        info = json.loads(path.read_text())
        cfg = info["config"]
        group = {k: cfg[k] for k in ("executables", "cpu", "affinity", "rounds",
                                     "platform", "filesystem", "blood_threads")}
        group["pin"] = "affinity_by_budget" in cfg
        group["output_mode"] = cfg.get("output_mode", "regular")
        if identity is None:
            identity = group
        if group != identity:
            raise ValueError(f"{path} has a different set of builds, environment or round count")
        rows = {}
        for n, key, wall, rss, cpu, low, high in summary(info):
            rows.setdefault(n, {})[key] = (wall, rss, cpu, low, high)
        yield path, cfg["command"], label(cfg), rows


def tables(paths):
    reports = list(measurements(paths))
    if not reports:
        raise ValueError("supply at least one report")
    names = list(next(iter(reports[0][-1].values())))
    headers = {"R7": "Rust R7", "G3": "Goose G3", "ZigSafe": "Zig Safe"}
    columns = [headers.get(n, n) for n in names]
    has_baseline = all(1 in values for _, _, _, values in reports)
    discard = "output_mode" in json.loads(reports[0][0].read_text())["config"]
    for index, (title, places) in enumerate([("Elapsed seconds", 3), ("Peak memory in MiB", 1), ("CPU seconds", 2)]):
        yield f"## {title}"
        yield ""
        if index == 1:
            yield ("Median peak RSS of the process. Timings send output to the null device." if discard else
                   "Median peak RSS of the process. The output file is separate.")
            yield ""
        if index == 2:
            yield "Median user plus system time summed across all threads."
            yield ""
        speedup = index == 0 and has_baseline
        fields = ["Command", "Threads", *columns] + (["Blood speedup vs 1"] if speedup else [])
        yield "| " + " | ".join(fields) + " |"
        yield "| --- |" + " ---: |" * (len(fields) - 1)
        for path, _, name, values in reports:
            for threads, row in values.items():
                costs = [row[key][index] for key in names]
                cells = [f"[{name}]({path.name})", str(threads)]
                for value in costs:
                    text = f"{value:.{places}f}"
                    cells.append(f"**{text}**" if value == min(costs) else text)
                if speedup:
                    cells.append(f"{values[1]['Blood'][0] / row['Blood'][0]:.2f}×")
                yield "| " + " | ".join(cells) + " |"
        yield ""


def write_csv(paths, stream):
    """Keep unlike inputs and builds identifiable when exporting multiple reports."""
    rows = csv.writer(stream, lineterminator="\n")
    rows.writerow(("suite", "report", "command", "budget", "threads", "program", "level", "rounds",
                   "median_wall_s", "min_wall_s", "max_wall_s", "median_cpu_s", "median_peak_mib",
                   "speedup_vs_one", "output_mode", "median_file_bytes", "decoded_bytes",
                   "input_sha256", "output_sha256", "executable_sha256"))
    for path in paths:
        info = json.loads(path.read_text())
        cfg = info["config"]
        if "input" not in cfg:
            raise ValueError(f"{path} is not a Perbase report")
        samples = list(summary(info))
        baseline = {k: wall for n, k, wall, *_ in samples if n == 1}
        output = info.get("checks", info["runs"])[0]
        name = label(cfg)
        budget = "-t" if cfg["command"] != "merge-adjacent" else "-T" if "(BGZF)" in name else "serial"
        mode = cfg.get("output_mode", cfg["filesystem"])
        for n, key, wall, rss, cpu, low, high in samples:
            speedup = f"{baseline[key] / wall:.5f}" if key in baseline and budget != "serial" else ""
            sizes = [r["file_bytes"] for r in info["runs"] if r["engine"] == key and
                     r["threads"] == n and "file_bytes" in r]
            flags = cfg["flags"][str(n)]
            level = int(flags[flags.index("-L") + 1]) if "-L" in flags else ""
            rows.writerow([path.parent.name, path.name, name, budget, n, key, level, cfg["rounds"],
                           f"{wall:.9f}", f"{low:.9f}", f"{high:.9f}", f"{cpu:.3f}", f"{rss:.3f}",
                           speedup, mode, median(sizes) if sizes else "", output["output_bytes"],
                           cfg["input"]["sha256"], output["output_sha256"], cfg["executables"][key]])


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("reports", type=Path, nargs="+")
    parser.add_argument("--csv", action="store_true", help="write one row per report, budget and executable")
    args = parser.parse_args()
    if args.csv:
        write_csv(args.reports, sys.stdout)
    else:
        print("\n".join(tables(args.reports)))


if __name__ == "__main__":
    main()
