#!/usr/bin/env python3
"""Compare Perbase thread budgets on the same input, verifying every output after timing."""

import argparse
from contextlib import contextmanager, nullcontext
from datetime import datetime, timezone
import gzip
import json
import math
import re
import os
from pathlib import Path
import platform
import shutil
import statistics
import subprocess
import tempfile
import time

from depth import BLOOD, ENV, digest, fingerprint

TIME = Path("/usr/bin/time")
COMMANDS = ("only-depth", "base-depth", "merge-adjacent")


def programs(blood, comparisons, parser):
    names = {"Blood": blood.resolve()}
    for spec in comparisons:
        label, sep, path = spec.partition("=")
        if not sep or not label or not path or label in names:
            parser.error("use --program LABEL=PATH with unique labels")
        names[label] = Path(path).resolve()
    for path in names.values():
        if not path.is_file() or not os.access(path, os.X_OK):
            parser.error(f"missing executable {path}")
    return names


def flags(args, threads):
    if args.command == "merge-adjacent":
        return [] if args.plain else ["-Z", "-T", str(threads), "-L", str(args.level)]
    result = ["-t", str(threads), "-c", str(args.chunk)]
    if args.mates:
        result.append("-m")
    if args.fast:
        result.append("-x")
    if args.individual:
        result.append("-n")
    if args.bgzf_workers:
        result += ["-Z", "-T", str(args.bgzf_workers), "-L", str(args.level)]
    return result


def measure(cmd, folder, compressed, *, redirect=False, discard=False):
    path = folder / ("result.tsv.gz" if compressed else "result.tsv")
    stats = folder / "usage"
    command = [TIME, "-f", "%U %S %M", "-o", stats, *cmd]
    if not (redirect or discard):
        command.extend(["-o", path])
    start = time.perf_counter_ns()
    with (path.open("wb") if redirect else nullcontext(subprocess.DEVNULL)) as output:
        result = subprocess.run(command, stdout=output, stderr=subprocess.PIPE, env={**ENV, "LC_ALL": "C"})
    wall = time.perf_counter_ns() - start
    if result.returncode or b"panicked" in result.stderr:
        raise RuntimeError(f"{cmd}: status {result.returncode}\n{result.stderr.decode(errors='replace')}")
    user, system, peak = stats.read_text().split()
    row = dict(wall_ns=wall, user_s=float(user), system_s=float(system), max_rss_kib=int(peak))
    if discard:
        return row
    size = path.stat().st_size
    with (gzip.open if compressed else open)(path, "rb") as f:
        checksum, count = digest(f)
    path.unlink()
    return dict(row, file_bytes=size, output_bytes=count, output_sha256=checksum)


def verify_stream(cmd, folder, *, compressed=False):
    # A separate verification pass keeps pipe backpressure and checksum
    # computation outside the timed runs, even when a TSV exceeds RAM.
    with tempfile.TemporaryFile(dir=folder) as errors:
        with subprocess.Popen(cmd, stdout=subprocess.PIPE, stderr=errors, env={**ENV, "LC_ALL": "C"}) as process:
            if compressed:
                with gzip.GzipFile(fileobj=process.stdout, mode="rb") as stream:
                    checksum, count = digest(stream)
            else:
                checksum, count = digest(process.stdout)
            status = process.wait()
        errors.seek(0)
        stderr = errors.read()
    if status or b"panicked" in stderr:
        raise RuntimeError(f"{cmd}: status {status}\n{stderr.decode(errors='replace')}")
    return dict(output_bytes=count, output_sha256=checksum)


@contextmanager
def affinity(config, threads):
    if "affinity_by_budget" not in config:
        yield
        return
    os.sched_setaffinity(0, config["affinity_by_budget"][str(threads)])
    try:
        yield
    finally:
        os.sched_setaffinity(0, config["affinity"])



def order(threads, engines, rounds):
    """Rotate budgets and engines independently to vary each engine's position."""
    for i in range(rounds):
        t = i % len(threads)
        # Spread the starting position across the lineup even when there
        # are more comparison builds than timed rounds.
        rotation = i * len(engines) // min(rounds, len(engines))
        for n in threads[t:] + threads[:t]:
            pos = (rotation + threads.index(n)) % len(engines)
            lineup = engines[pos:] + engines[:pos]
            for key in (lineup[::-1] if (i // len(engines)) % 2 else lineup):
                yield i + 1, n, key


def file_id(path):
    return dict(bytes=path.stat().st_size, sha256=fingerprint(path))


def host_cpu():
    return next((line.split(":", 1)[1].strip() for line in Path("/proc/cpuinfo").read_text().splitlines()
                 if line.startswith("model name")), platform.machine())


def index_info(source):
    for suffix in (".crai", ".csi", ".bai"):
        for candidate in (Path(str(source) + suffix), source.with_suffix(suffix)):
            if candidate.is_file():
                return {"type": suffix, **file_id(candidate)}
    return None


def describe(args, names):
    data = {
        "command": args.command, "input": file_id(args.input),
        "flags": {str(t): flags(args, t) for t in args.threads},
        "extra": {key: ["--seqair"] if key in args.seqair else [] for key in names},
        "rounds": args.samples, "expected_sha256": args.expected,
        "platform": platform.platform(), "affinity": sorted(os.sched_getaffinity(0)),
        "cpu": host_cpu(),
        "blood_threads": ENV.get("BLOOD_THREADS"),
        "executables": {key: fingerprint(path) for key, path in names.items()},
        "driver_sha256": fingerprint(Path(__file__)),
        "filesystem": subprocess.check_output(["stat", "-f", "-c", "%T", args.scratch], text=True).strip(),
    }
    if args.discard:
        data["output_mode"] = "verified-then-discarded"
    if args.bed:
        data["bed"] = file_id(args.bed)
    for label, amount in args.channel.items():
        data["extra"][label] += ["-C", amount]
    if args.pin:
        data["affinity_by_budget"] = {str(n): data["affinity"][:n] for n in args.threads}
    if args.command != "merge-adjacent":
        data["index"] = index_info(args.input)
        if args.reference:
            data["reference"] = file_id(args.reference)
            for suffix in (".fai", ".gzi"):
                path = Path(str(args.reference) + suffix)
                if path.is_file():
                    data["reference"][suffix] = file_id(path)
    return data


def save(info, path):
    # Only replace the report we created for this run. Keep a valid
    # checkpoint on disk even if the next command fails.
    with tempfile.NamedTemporaryFile("w", dir=path.parent, delete=False) as out:
        json.dump(info, out, indent=2)
        out.write("\n")
    Path(out.name).replace(path)


def command(args, config, names, threads, engine):
    opts = [*config["flags"][str(threads)], *config["extra"][engine]]
    if args.reference:
        opts.extend(["-r", args.reference])
    if args.bed:
        opts.extend(["-b", args.bed])
    return [names[engine], args.command, args.input, *opts]


def check_streams(args, config, names, info, folder):
    expected = args.expected
    checks = info.setdefault("checks", [])
    for i, (_, n, key) in enumerate(order(args.threads, list(names), 1)):
        if i < len(checks):
            row = checks[i]
            if (row["threads"], row["engine"]) != (n, key):
                raise ValueError("verification order mismatch in checkpoint")
        else:
            cmd = command(args, config, names, n, key)
            with affinity(config, n):
                result = verify_stream(cmd, folder, compressed="-Z" in config["flags"][str(n)])
            row = dict(threads=n, engine=key, **result)
        expected = expected or row["output_sha256"]
        if row["output_sha256"] != expected:
            raise ValueError(f"{key} ({n}) produced {row['output_sha256']}, expected {expected}")
        if i >= len(checks):
            checks.append(row)
            save(info, args.save)
            print(f"checked {key} {n:2} {row['output_bytes']} bytes {expected[:12]}", flush=True)


def run(args, names):
    config = describe(args, names)
    if args.resume:
        info = json.loads(args.save.read_text())
        if config != info["config"]:
            raise ValueError("build, input, environment or options differ from the previous run")
    else:
        args.save.touch(exist_ok=False)
        info = dict(config=config, start_utc=datetime.now(timezone.utc).isoformat(), runs=[])
        save(info, args.save)
    expected = args.expected
    compressed = "-Z" in config["flags"][str(args.threads[0])]
    with tempfile.TemporaryDirectory(prefix="bloodverse-scale-", dir=args.scratch) as work:
        if args.discard:
            check_streams(args, config, names, info, work)
        for i, (rep, threads, engine) in enumerate(order(args.threads, list(names), args.samples)):
            item = dict(round=rep, threads=threads, engine=engine)
            if i < len(info["runs"]):
                row = info["runs"][i]
                if any(row[k] != v for k, v in item.items()):
                    raise ValueError("run order mismatch in checkpoint")
            else:
                cmd = command(args, config, names, threads, engine)
                with affinity(config, threads):
                    row = {**item, **measure(cmd, Path(work), compressed, discard=args.discard)}
            if not args.discard:
                expected = expected or row["output_sha256"]
                if row["output_sha256"] != expected:
                    raise ValueError(f"{item} produced {row['output_sha256']}, expected {expected}")
            if i >= len(info["runs"]):
                info["runs"].append(row)
                save(info, args.save)
                message = "stdout discarded" if args.discard else f"{expected[:12]} verified"
                print(f"{rep}/{args.samples} {args.command} {engine} {threads:2} "
                      f"{row['wall_ns']/1e9:7.3f} s {row['max_rss_kib']/1024:7.1f} MiB "
                      f"{message}", flush=True)
    return info


def outputs(info):
    cfg = info["config"]
    if cfg.get("output_mode") == "verified-then-discarded":
        rows = info["checks"]
        expected = order(list(map(int, cfg["flags"])), list(cfg["executables"]), 1)
        if [(r["threads"], r["engine"]) for r in rows] != [(t, key) for _, t, key in expected]:
            raise ValueError("incomplete or duplicated stream checks")
    else:
        rows = info["runs"]
        if "output_mode" in cfg or "checks" in info or any(r["file_bytes"] < 0 for r in rows):
            raise ValueError("invalid output mode or file size")
    if any(not re.fullmatch(r"[0-9a-f]{64}", r["output_sha256"]) or r["output_bytes"] < 0 for r in rows):
        raise ValueError("invalid output metadata")
    if len({(r["output_bytes"], r["output_sha256"]) for r in rows}) != 1:
        raise ValueError("outputs differ across engines or thread counts")
    if cfg.get("expected_sha256") and rows[0]["output_sha256"] != cfg["expected_sha256"]:
        raise ValueError("output differs from the supplied digest")
    return rows


def summary(info):
    config = info["config"]
    runs = info["runs"]
    outputs(info)
    keys = list(config["executables"])
    threads = list(map(int, config["flags"]))
    if not keys or not threads or config["rounds"] < 1 or min(threads) < 1:
        raise ValueError("empty or invalid benchmark configuration")
    pairs = [(r["round"], r["threads"], r["engine"]) for r in runs]
    if pairs != list(order(threads, keys, config["rounds"])):
        raise ValueError("incomplete or duplicated measurements")
    for n in threads:
        for key in keys:
            rows = [r for r in runs if (r["threads"], r["engine"]) == (n, key)]
            if any(not math.isfinite(r[field]) or r[field] <= 0 for r in rows
                   for field in ("wall_ns", "max_rss_kib")):
                raise ValueError("invalid elapsed time or RSS")
            if any(not math.isfinite(r[field]) or r[field] < 0 for r in rows
                   for field in ("user_s", "system_s")):
                raise ValueError("invalid CPU time")
            times = [r["wall_ns"] / 1e9 for r in rows]
            rss = statistics.median(r["max_rss_kib"] / 1024 for r in rows)
            cpu = statistics.median(r["user_s"] + r["system_s"] for r in rows)
            yield n, key, statistics.median(times), rss, cpu, min(times), max(times)


def display(info):
    print("threads   program      median s    peak MiB     CPU s    range s")
    for n, key, wall, rss, cpu, lo, hi in summary(info):
        print(f"{n:7}   {key:12} {wall:8.3f} {rss:11.1f} {cpu:9.2f}    {lo:.3f}–{hi:.3f}")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--report", type=Path, nargs="+", help="validate completed reports and print summaries")
    parser.add_argument("--input", type=Path)
    parser.add_argument("--reference", type=Path)
    parser.add_argument("--bed", type=Path, help="restrict both depth commands to this BED file")
    parser.add_argument("--discard", action="store_true",
                        help="check each program and budget once, then time stdout to /dev/null")
    parser.add_argument("--blood", type=Path, default=BLOOD)
    parser.add_argument("--program", action="append", default=[], metavar="LABEL=PATH")
    parser.add_argument("--seqair", action="append", default=[], metavar="LABEL",
                        help="pass --seqair to the specified Rust build for base-depth")
    parser.add_argument("--channel", action="append", default=[], metavar="LABEL=GB",
                        help="give a depth program a specific -C queue target in decimal GB per worker")
    parser.add_argument("--command", choices=COMMANDS)
    parser.add_argument("--threads", nargs="+", type=int, default=[1, 16, 32])
    parser.add_argument("--pin", action="store_true",
                        help="give each budget N the first N logical CPUs in the current affinity mask")
    parser.add_argument("--chunk", type=int, default=1000000)
    parser.add_argument("--mates", action="store_true")
    parser.add_argument("--fast", action="store_true")
    parser.add_argument("--individual", action="store_true", help="emit positions with only-depth -n")
    parser.add_argument("--plain", action="store_true", help="serial TSV output for merge-adjacent")
    parser.add_argument("--bgzf-workers", type=int,
                        help="compress depth output with a fixed number of workers")
    parser.add_argument("--level", type=int, choices=range(10), default=2)
    parser.add_argument("--samples", type=int, default=3)
    parser.add_argument("--scratch", type=Path, default=Path(tempfile.gettempdir()))
    parser.add_argument("--expected", help="expected SHA-256 of uncompressed output")
    parser.add_argument("--save", type=Path)
    parser.add_argument("--resume", action="store_true", help="continue an interrupted matching report")
    args = parser.parse_args()
    if args.report:
        for path in args.report:
            print(path)
            display(json.loads(path.read_text()))
        return
    if not args.input or not args.command or not args.save:
        parser.error("measurements require --command, --input and --save")
    if not TIME.exists() or not shutil.which("stat"):
        parser.error("measurements require Linux, GNU time and stat")
    if args.save.exists() != args.resume or args.save.is_symlink():
        parser.error("choose a new result file or use --resume with a prior checkpoint")
    if min(args.chunk, args.samples, *args.threads) < 1 or len(set(args.threads)) != len(args.threads):
        parser.error("sizes and thread counts must be positive, with no duplicate thread counts")
    if args.bgzf_workers is not None and (args.bgzf_workers < 1 or args.command == "merge-adjacent"):
        parser.error("--bgzf-workers requires a positive count and a depth command")
    if args.expected is not None and not re.fullmatch(r"[0-9a-f]{64}", args.expected):
        parser.error("expected a lowercase hexadecimal SHA-256")
    if args.individual and args.command != "only-depth":
        parser.error("--individual is for only-depth")
    if args.fast and (args.command != "only-depth" or args.mates):
        parser.error("--fast is for only-depth without --mates")
    if args.command == "merge-adjacent" and (args.reference or args.mates or args.bed):
        parser.error("merge-adjacent does not take --mates, --reference or --bed")
    if args.seqair and args.command != "base-depth":
        parser.error("--seqair is for base-depth only")
    if args.plain:
        if args.command != "merge-adjacent":
            parser.error("--plain is for merge-adjacent")
        args.threads = [1]
    if args.pin and max(args.threads) > len(os.sched_getaffinity(0)):
        parser.error("--pin needs as many available CPUs as the largest thread count")
    names = programs(args.blood, args.program, parser)
    if any(key not in names for key in args.seqair):
        parser.error("--seqair requires an existing program label")
    targets = {}
    for spec in args.channel:
        label, _, amount = spec.partition("=")
        if args.command == "merge-adjacent" or label not in names or label in targets:
            parser.error("--channel needs a unique depth program label")
        try:
            size = float(amount)
        except ValueError:
            parser.error("--channel needs LABEL=GB")
        if not 0 < size <= 1000000:
            parser.error("--channel size must be in (0, 1000000] GB")
        targets[label] = amount
    args.channel = targets
    display(run(args, names))


if __name__ == "__main__":
    main()
