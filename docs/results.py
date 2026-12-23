"""Turn the saved measurements into one small, offline benchmark data set."""

import csv
import json
import math
from pathlib import Path
from statistics import median
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'bench'))
from rebar_results import results as rebar_results
from cram_writer import summarize as summarize_writer
from stages import STAGES, measurements as stage_measurements
from thread_tables import measurements, workload

RESULTS = Path(__file__).resolve().parents[1] / "bench/results"
LIB = RESULTS / "2026-12-22"
DEPTH = RESULTS / "2026-12-23"
BYTES = DEPTH / "bstr"


def group(key, label, unit, engines, description):
    return dict(key=key, label=label, unit=unit, engines=engines, description=description, rows=[])


def add(table, path, section, label, detail, values, rss=None):
    if len(values) != len(table["engines"]) or not all(math.isfinite(v) and v > 0 for v in values):
        raise ValueError(f"{path.name} has invalid timings for {label}")
    if rss and (len(rss) != len(values) or not all(v > 0 for v in rss)):
        raise ValueError(f"{path.name} has invalid RSS for {label}")
    table["rows"].append(dict(section=section, label=label, detail=detail, values=values,
                              rss=rss, raw=path.relative_to(RESULTS).as_posix()))


def rebar():
    folder = BYTES / "rebar"
    engines = {"Blood": "blood/bstr", "Jai": "jai/bstr", "Goose": "goose/bstr",
               "Mojo": "mojo/bstr", "Rust": "rust/bstr", "memchr": "rust/memchr"}
    table = group("rebar", "bstr · Rebar corpus", "ns", list(engines),
                  "Median of three round medians. One operation can include many matches. "
                  "Rust uses bstr and memchr uses the upstream Rust implementation.")
    sources = sorted(p.name for p in folder.glob("round-*.csv"))
    table["sources"] = [(folder / p).relative_to(RESULTS).as_posix() for p in sources]
    for mode, name, _, size, values in rebar_results(folder):
        detail = mode + (f" · {int(size):,} B" if size else "")
        add(table, folder / "environment.json", mode, name, detail, [values[k] for k in engines.values()])
    return table


def byte_peers(variants=False, records=False):
    if records:
        engines = ["Blood", "Jai", "Goose", "Mojo", "Rust"]
        table = group("records", "bstr · Dictionary records", "ns", engines,
                      "Read 14,972 records and find the first pipe in each line. Median of nine batches.")
    elif variants:
        engines = ["Blood", "Before", "Dispatch", "Sets", "Patterns", "Transforms"]
        table = group("variants", "bstr · Saved Blood builds", "ns", engines,
                      "Successive builds of Bloodverse. Dispatch, Sets, Patterns and Transforms include the changes "
                      "from each earlier build. Blood adds the latest byte and set searches.")
    else:
        engines = ["Blood", "Jai", "Goose", "Mojo", "Rust"]
        table = group("peers", "bstr · Five implementations", "ns", engines,
                      "Median time per operation across five timed batches. Each driver uses the same input bytes.")
    labels = {"substring": "Substring", "operations": "Byte operations", "byteset": "Byte sets", "records": "Records"}
    path = BYTES / ("records.csv" if records else "variants.csv" if variants else "peers.csv")
    cases = {}
    with path.open(newline="") as f:
        for row in csv.DictReader(f):
            key = row["suite"], row["mode"], row["case"], int(row["bytes"])
            engine = row["engine"].title()
            check = row["expected"], row["haystack_sha256"], row["needle_sha256"]
            expected, values = cases.setdefault(key, (check, {}))
            if expected != check or engine in values:
                raise ValueError(f"duplicate or unmatched row for {key}")
            values[engine] = float(row["median_ns"])
    for (suite, mode, name, size), (_, values) in cases.items():
        detail = f"{mode} · {size:,} B"
        add(table, path, labels[suite], name, detail, [values[e] for e in engines])
    return table


BYTE_GROUPS = {
    "Equality": {"equal", "differ", "mixed"},
    "Byte scans": {"byte", "rbyte", "two", "three", "set"},
    "Numbers": {"decimal", "write", "adjacent", "range", "runs"},
    "Interning": {"intern"},
    "Patterns": {"tiny", "find", "rfind", "pattern", "rpattern", "dense", "long"},
    "Text": {"lines", "chars", "lossy", "replace"},
}


def native(key, file, label, baseline, description):
    table = group(key, label, "ns", [key, baseline], description)
    path = (BYTES if key == "bstr" else LIB) / file
    with path.open(newline="") as f:
        for row in csv.DictReader(f, delimiter="\t"):
            case = row["workload"]
            kind = case.split("-")[0]
            detail = f"{int(row['bytes']):,} B"
            if key == "bstr" and kind == "write":
                detail = f"2,048 numbers · {detail} output"
            elif key == "bstr" and kind in {"adjacent", "range", "runs"}:
                detail = f"2,048 pairs · {detail} output"
            elif key == "bstr" and kind == "intern":
                detail = f"4,096 names · {int(case.split('-')[-1]):,} distinct · {detail}"
            elif key == "bstr" and "-var-" in case:
                detail = f"2,048 comparisons · {detail} buffer"
            elif key == "intervals" and kind in {"key", "reuse"}:
                detail = "radix vs sort_by_key"
            elif key == "intervals" and kind == "build":
                detail = "sort + index vs sort"
            elif key == "intervals" and kind == "query":
                detail = "index vs scan"
            values = [int(row[col]) / int(row["reps"]) for col in (key + "_ns", "std_ns")]
            section = kind.title()
            if key == "bstr":
                section = next((group for group, keys in BYTE_GROUPS.items() if kind in keys), "Other")
            add(table, path, section, case, detail, values)
    return table


def coverage():
    table = group("coverage", "Coverage · Endpoint counters", "ms", ["coverage", "Earlier", "Flat", "Bitset"],
                  "Median cost of reset, counting and traversal. Earlier used one bit per position on "
                  "the smaller axis. The current counter marks groups of 64 positions.")
    before = DEPTH / "coverage-earlier.tsv"
    table["sources"] = [before.relative_to(RESULTS).as_posix()]
    with before.open(newline="") as f:
        earlier = {r["workload"]: r for r in csv.DictReader(f, delimiter="\t")}
    path = DEPTH / "coverage.tsv"
    with path.open(newline="") as f:
        for row in csv.DictReader(f, delimiter="\t"):
            axis, shape, intervals = row["workload"].split("-")
            previous = earlier.pop(row["workload"])
            if row["check"] != previous["check"]:
                raise ValueError(f"coverage counter mismatch on {row['workload']}")
            values = [int(row[k + "_ns"]) / 1e6 for k in ("coverage", "flat", "bitset")]
            values.insert(1, int(previous["coverage_ns"]) / 1e6)
            add(table, path, shape.title(), f"{shape} · {int(intervals):,} intervals",
                f"{int(axis):,} positions", values)
    if earlier:
        raise ValueError("incomplete coverage benchmark")
    return table


def writer():
    path = DEPTH / "cram-writer.json"
    info = json.loads(path.read_text())
    engines = list(info["config"]["executables"])
    count = info["config"]["expected"]["records"]
    table = group("writer", "CRAM · Writing", "ms", engines,
                  f"Encode {count:,} BAM records as reference-free CRAM 3.1 on one CPU. "
                  "Levels select each program’s own compression settings. Compare size as well as time.")
    values = {(n, name): row for n, name, *row in summarize_writer(info)}
    for n in info["config"]["levels"]:
        columns = list(zip(*(values[n, name] for name in engines)))
        add(table, path, "CRAM 3.1", f"Level {n}", f"{count:,} records", columns[0], columns[1])
        table["rows"][-1].update(size=[size / 1e6 for size in columns[2]], low=columns[3], high=columns[4])
    return table


def stages():
    path = DEPTH / "stages.json"
    info = json.loads(path.read_text())
    names = [k for k in info["programs"] if k not in info["blocks_controls"]]
    table = group("stages", "Perbase · BAM stages", "s", names,
                  "One CPU, reading the full chromosome 20 BAM without TSV formatting. "
                  "Each stage includes the work required to reach it. The report also shows the C block control.")
    values = {(stage, key): row for stage, key, *row in stage_measurements(info)}
    for stage, title in zip(STAGES, ["Decode BGZF", "Validate BAM", "Indexed fetch", "Coverage runs", "Pileup"],
                            strict=True):
        columns = list(zip(*(values[stage, name] for name in names)))
        add(table, path, "BAM", title, stage, columns[0], columns[1])
        table["rows"][-1].update(low=columns[2], high=columns[3])
    return table


def depth():
    engines = ["Blood", "Goose", "Rust"]
    tables = {
        fmt: group(fmt, f"Perbase · {fmt.upper()} depth", "ms", engines,
                   "Earlier build on small fixtures. Five runs to the null device. Peak RSS comes from a separate run.")
        for fmt in ("bam", "cram")
    }
    for filename in ("only-depth", "base-depth", "mates", "tiny", "cram-only-depth", "cram-base-depth"):
        path = DEPTH / (filename + ".json")
        info = json.loads(path.read_text())
        mode = info["command"] + (" -m" if info["mates"] else "")
        for case in info["results"]:
            table = tables[Path(case["input"]).suffix[1:]]
            if len({tuple(v) for v in case["outputs"].values()}) != 1:
                raise ValueError(f"{path.name} has different outputs for {case['input']}")
            times = [median(case["samples_ns"][e]) / 1e6 for e in engines]
            rss = [case["max_rss_kib"][e] / 1024 for e in engines]
            name = Path(case["input"]).stem
            detail = f"{name} · {case['threads']} thread" + ("s" if case["threads"] != 1 else "")
            add(table, path, mode, mode, detail, times, rss)
    return list(tables.values())


def merge():
    names = {"blood-perbase": "Blood", "goose-perbase": "Goose", "perbase": "Rust"}
    table = group("merge", "Perbase · merge-adjacent", "ms", list(names.values()),
                  "One million rows. Plain files use seven runs. BGZF uses five runs with level 2 output.")
    for stem in ("plain", "compressed-1", "compressed-4"):
        path = BYTES / (stem + ".json")
        info = json.loads(path.read_text())
        layout = "BGZF" if info["bgzf_input"] else "Plain"
        detail = "Plain TSV" if layout == "Plain" else f"BGZF · {stem[-1]} compression worker" + ("s" if stem[-1] != "1" else "")
        order = [names[engine["name"]] for engine in info["engines"]]
        for case in info["cases"]:
            times = [median(case["elapsed_ns"][order.index(e)]) / 1e6 for e in table["engines"]]
            add(table, path, layout, f"Run length {case['run']:,}", detail, times)
    return table


THREAD_CASES = ("only", "fast", "pairs", "individual", "base", "mates", "merge", "serial")


def thread_rows(table, path, command, label, by_threads):
    info = json.loads(path.read_text())
    decoded = info.get("checks", info["runs"])[0]["output_bytes"]
    for n, values in by_threads.items():
        metric = list(zip(*(values[e] for e in table["engines"])))
        detail = f"{n} thread" + ("s" if n != 1 else "")
        add(table, path, command, label, detail, metric[0], metric[1])
        row = table["rows"][-1]
        row.update(threads=n, cpu=metric[2], low=metric[3], high=metric[4])
        if decoded:
            row["rate"] = [decoded / (1e6 * elapsed) for elapsed in metric[0]]
        if 1 in by_threads:
            row["speedup"] = [by_threads[1][e][0] / values[e][0] for e in table["engines"]]


def thread_group(folder, key, title, description, cases=THREAD_CASES):
    paths = [folder / (stem + ".json") for stem in cases]
    engines = list(json.loads(paths[0].read_text())["config"]["executables"])
    table = group(key, "Perbase · " + title, "s", engines, description)
    for path, command, label, by_threads in measurements(paths):
        if key == "short":
            dataset = {"bam": "10 Mb BAM", "cram": "10 Mb CRAM", "spike": "Dense BAM"}[path.stem.split("-")[0]]
            label = f"{label} · {dataset}"
        thread_rows(table, path, command, label, by_threads)
    return table


def comparison(folder):
    """Compare successive Blood builds after checking the input, options and result."""
    table = group("changes", "Perbase · Before and after", "s", ["Blood", "Earlier", "Queues", "Decimal", "Readers"],
                  "Chromosome 20 with identical workloads. Earlier is the original measurement. "
                  "Queues adds ordered buffer reuse, overlap masking and batched TSV parsing. "
                  "Decimal adds compact counters and decimal I/O. Readers changes the BAM input path. "
                  "Blood includes the latest TSV and equality changes.")

    def identity(path):
        return workload(json.loads(path.read_text()), "Blood")

    def read(directory):
        return measurements([directory / (stem + ".json") for stem in THREAD_CASES if stem != "individual"])

    versions = (folder, folder / "baseline", folder / "queues", folder / "decimal", folder / "readers")
    for reports in zip(*(read(directory) for directory in versions), strict=True):
        path, command, label, values = reports[0]
        current = identity(path)
        if any(identity(row[0]) != current for row in reports[1:]):
            raise ValueError(f"different workloads for {path.name}")
        by_threads = {
            n: {key: row[3][n]["Blood"] for key, row in zip(table["engines"], reports, strict=True)}
            for n in values
        }
        count = len(table["rows"])
        thread_rows(table, path, command, label, by_threads)
        for row in table["rows"][count:]:
            row["history"] = [report[0].relative_to(RESULTS).as_posix() for report in reports[1:]]
    return table


def scaling():
    folder = DEPTH / "scaling"
    method = ("HG00157 chromosome 20. Three interleaved runs per program and budget, "
              "writing regular files on tmpfs. R7 and G3 are tuned Rust and Goose builds.")
    yield thread_group(folder, "scaling", "Thread scaling", method)
    yield comparison(folder)
    yield thread_group(folder / "updated", "updated", "Whole genome · Blood and Zig",
                       "Complete HG00157 BAM at 1, 16 and 32 threads. The driver verified one full TSV per build "
                       "and budget before timing three additional runs to the null device.",
                       ("only","base"))
    yield thread_group(folder / "current", "current", "Eight builds on chromosome 20",
                       "Whole-process limits of 1, 8, 16 and 32 CPUs. Output went to a regular file on tmpfs. "
                       "Each median covers three interleaved runs. R7 and G3 are tuned builds.")
    yield thread_group(folder / "short", "short", "Blood and Zig · 10 Mb and dense windows",
                       "The 10 Mb BAM and CRAM cover the same region. The dense 100 kb BAM uses mate correction "
                       "and two BGZF workers. Each program can run on all 32 logical CPUs.",
                       ("bam-only", "bam-base", "cram-only", "cram-base", "spike-only", "spike-base"))
    yield thread_group(folder / "matched", "matched", "Blood and Zig · matched CPUs",
                       "Chromosome 20 and its depth TSV. The first N logical CPUs are available to each program, "
                       "including helpers. The 16 CPU mask covers all 16 physical cores.")
    yield thread_group(folder / "rivals", "rivals", "Blood and Zig · before byte interning",
                       "Earlier build on chromosome 20, before formatting pairs of decimal fields and interning read names. The first N logical CPUs are available to each program, "
                       "including helpers. The 16 CPU mask covers all 16 physical cores.")
    yield thread_group(folder / "genome", "genome", "Whole genome",
                       "Complete HG00157 BAM at 1, 16 and 32 threads. The driver verified one full TSV per build "
                       "and budget before timing three additional runs to the null device.",
                       ("only",))
    yield thread_group(folder / "pinned", "pinned", "CPU limits",
                       "Chromosome 20 with each process restricted to 1, 16 or 32 logical CPUs including helper "
                       "threads. The 16 CPU mask has one hardware thread per physical core.",
                       ("only", "base", "mates", "merge"))
    yield thread_group(folder / "ports", "ports", "Earlier BAM and TSV cases",
                       "Fresh runs with the earlier builds. Plain depth uses the 10 Mb BAM. The two mate "
                       "cases use a dense window with two BGZF workers. Merge uses 1M rows for BGZF and "
                       "20.7M rows for plain TSV.",
                       ("bam-only", "bam-base", "spike-only", "spike-base", "merge", "serial"))
    yield thread_group(folder / "cram", "cram-ports", "10 Mb CRAM",
                       "External-reference CRAM with indexed chromosome 20 FASTA. The installed Mojo build "
                       "supports BAM only. Three runs per program with matching decoded outputs.",
                       ("cram-only", "cram-base"))
    yield thread_group(folder / "full", "full", "Eight builds at 32 threads",
                       "Chromosome 20 with 32 threads. Rust and Goose are the November comparison builds. "
                       "R7 and G3 are experimental Rust and Goose builds. Three interleaved runs.",
                       ("only", "fast", "pairs", "base", "mates"))
    yield thread_group(folder / "region", "region", "High-depth chromosome 1 interval",
                       "A single 1 Mb BED interval on the complete paper BAM. All programs use a budget of "
                       "32 threads. All output files were checked against Rust.",
                       ("base", "mates"))
    yield thread_group(folder / "goose", "goose", "Goose eight-CPU workloads",
                       "CPUs 0–7 for all programs. The 10 Mb BAM uses 1 Mb chunks. BGZF uses four compression "
                       "workers. Plain merge uses the 20.7M-row TSV. The newer Goose nightly and the original "
                       "Rust 1.4.1 are timed with Blood.",
                       ("only", "fast", "pairs", "base", "mates", "compressed", "serial"))
    yield thread_group(folder / "free", "free", "10 Mb reference-free CRAM",
                       "Same 10 Mb chromosome 20 interval as the BAM. This CRAM requires no FASTA and both "
                       "commands produce identical output to the BAM runs.",
                       ("only", "base"))
    yield thread_group(folder / "nvme", "nvme", "NVMe output",
                       "Chromosome 20 at 32 threads on ext4 with NVMe storage. Timing includes file close. "
                       "No forced sync. The same binaries were tested on tmpfs in the eight-build comparison.",
                       ("only", "fast", "pairs", "base", "mates"))
    yield thread_group(folder / "copy", "copy", "Merge controls",
                       "Five runs on the 20.7M-row TSV per configuration. Clean rebuilds the same sources. "
                       "Bstr, TwoWrites and Mapped change only one operation in that build. "
                       "Earlier predates the latest TSV and equality changes.", ("serial", "merge"))
    yield thread_group(folder / "compiler", "compiler", "Compiler settings",
                       "Same sources in an existing or empty compiler database, with default CPU, native CPU or "
                       "thin LTO. The 10 Mb BAM and full merge TSV are pinned to N CPUs.",
                       ("only", "base", "mates", "merge", "serial"))


def levels():
    folder = DEPTH / "scaling/levels"
    reports = list(measurements([folder / f"level-{n}.json" for n in range(10)]))
    table = group("levels", "Perbase · BGZF levels", "s", ["Blood", "Level 2"],
                  "Each row selects a Blood compression level on the full chromosome 20 TSV. "
                  "The comparison uses the same worker count at level 2. Sizes are decimal MB.")
    table["sources"] = [reports[2][0].relative_to(RESULTS).as_posix()]
    identity = None
    for n, (path, _, _, values) in enumerate(reports):
        info = json.loads(path.read_text())
        flags = info["config"]["flags"]
        if any(v != ["-Z", "-T", k, "-L", str(n)] for k, v in flags.items()):
            raise ValueError(f"unexpected compression settings in {path}")
        samples = info["runs"]
        sizes = {v["file_bytes"] for v in samples}
        check = (info["config"]["input"], samples[0]["output_sha256"])
        if identity is None:
            identity = check
        if len(sizes) != 1 or identity != check:
            raise ValueError(f"mismatched output or input in {path}")
        both = {t: {"Blood": v["Blood"], "Level 2": reports[2][-1][t]["Blood"]} for t, v in values.items()}
        size = sizes.pop() / 1e6
        baseline = json.loads(reports[2][0].read_text())["runs"][0]["file_bytes"] / 1e6
        first = len(table["rows"])
        thread_rows(table, path, "BGZF", f"Level {n} · {size:.2f} MB", both)
        for row in table["rows"][first:]:
            row["size"] = [size, baseline]
    return table


def build_tables(linked):
    tables = [
        byte_peers(),
        native("bstr", "paired.tsv", "bstr · Standard library", "std",
               "Median time per operation on identical inputs. The comparison uses Blood’s own standard library."),
        rebar(), byte_peers(records=True), byte_peers(variants=True),
        *scaling(), levels(),
        *depth(), merge(), stages(), writer(),
        native("bitvec", "bitvec.tsv", "Bit vectors", "std.BitSet",
               "Compare population counts, index sums and data-dependent reads at four spacings."),
        native("intervals", "intervals.tsv", "Interval sorting and lookup", "Baseline",
               "The baseline depends on the operation. Building includes sorting. Lookup uses a prebuilt index."),
        coverage(),
    ]
    for table in tables:
        display_names = {"R7": "Rust R7", "G3": "Goose G3", "ZigSafe": "Zig Safe", "IITree": "Goose Tree"}
        table["engines"] = [display_names.get(name, name) for name in table["engines"]]
        if not table["rows"]:
            raise ValueError(f"missing measurements for {table['label']}")
        path = Path(table["rows"][0]["raw"])
        folder = next(p for p in path.parents if (RESULTS / p / "README.md").is_file())
        linked.add((Path("bench/results") / folder / "README.md").as_posix())
        table["report"] = (folder / "index.html").as_posix()
        for extra in table.get("sources", []):
            linked.add("bench/results/" + extra)
        for row in table["rows"]:
            linked.add("bench/results/" + row["raw"])
            for source in row.get("history", []):
                linked.add("bench/results/" + source)
    return tables
