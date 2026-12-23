#!/usr/bin/env python3
"""Repeat saved Perbase workloads with local inputs and a new choice of executables."""

import argparse
from functools import cache
import json
import os
from pathlib import Path
import tempfile

from compare import compare
from scaling import BLOOD, COMMANDS, display, file_id, flags, index_info, outputs, programs, run, summary


@cache
def identify(path):
    return file_id(path)


def find(files, identity):
    for path in files:
        if path.stat().st_size == identity["bytes"] and identify(path)["sha256"] == identity["sha256"]:
            return path
    raise ValueError(f"missing --data input with SHA-256 {identity['sha256']}")


def workload(path, args, names):
    info = json.loads(path.read_text())
    # Validate round count, checksums and engine coverage before trusting a result.
    list(summary(info))
    cfg = info["config"]
    if cfg["command"] not in COMMANDS:
        raise ValueError(f"{path} is not a Perbase report")
    source = find(args.data, cfg["input"])
    if "index" in cfg and index_info(source) != cfg["index"]:
        raise ValueError(f"missing or mismatched index for {source}")
    reference = None
    if "reference" in cfg:
        reference = find(args.data, cfg["reference"])
        for suffix in (".fai", ".gzi"):
            if suffix in cfg["reference"] and identify(Path(str(reference) + suffix)) != cfg["reference"][suffix]:
                raise ValueError(f"mismatched reference index for {reference}")
    # Reconstruct only the driver's recognized options. No executable paths or
    # arbitrary CLI arguments are taken from the original report.
    first = next(iter(cfg["flags"].values()))

    def number(flag, default=None):
        return int(first[first.index(flag) + 1]) if flag in first else default

    merge = cfg["command"] == "merge-adjacent"
    save = args.out / path.name
    if save.resolve() == path.resolve():
        raise ValueError("the source and destination reports must be different")
    if save.is_symlink() or save.exists() and not args.resume:
        raise ValueError(f"choose a new output or use --resume for {save}")
    spec = argparse.Namespace(
        input=source, reference=reference, command=cfg["command"], save=save,
        bed=find(args.data, cfg["bed"]) if "bed" in cfg else None,
        discard="output_mode" in cfg,
        threads=list(map(int, cfg["flags"])), samples=args.samples or cfg["rounds"],
        expected=outputs(info)[0]["output_sha256"], scratch=args.scratch,
        resume=save.exists(), pin="affinity_by_budget" in cfg, chunk=number("-c", 1000000),
        mates="-m" in first, fast="-x" in first, individual="-n" in first,
        bgzf_workers=None if merge else number("-T"), plain=merge and not first,
        level=number("-L", 2), seqair=[], channel={},
    )
    if spec.pin and max(spec.threads) > len(os.sched_getaffinity(0)):
        raise ValueError(f"{path} needs at least {max(spec.threads)} allowed CPUs")
    if {str(t): flags(spec, t) for t in spec.threads} != cfg["flags"]:
        raise ValueError(f"{path} contains unsupported flags")
    for name in names:
        extra = list(cfg["extra"].get(name, []))
        if spec.command == "base-depth" and extra[:1] == ["--seqair"]:
            spec.seqair.append(name)
            extra.pop(0)
        if not merge and len(extra) == 2 and extra[0] == "-C" and 0 < float(extra[1]) <= 1000000:
            spec.channel[name] = extra[1]
        elif extra:
            raise ValueError(f"unsupported extra options for {name} in {path}")
    return spec


def require_lead(report, peer):
    """Use the same workload and checksum checks as a standalone comparison."""
    _, rows = compare(report, report, "Blood", peer)
    for _, command, threads, other, blood, *_ in rows:
        if blood >= other:
            raise SystemExit(
                f"{report} · {command} at {threads} · Blood {blood:.9f} s, {peer} {other:.9f} s. "
                f"Blood must be faster than {peer} at every budget to continue."
            )


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("reports", type=Path, nargs="+")
    parser.add_argument("--data", type=Path, action="append", required=True,
                        help="input or reference file, matched by size and SHA-256. Repeat for each file.")
    parser.add_argument("--blood", type=Path, default=BLOOD)
    parser.add_argument("--program", action="append", default=[], metavar="LABEL=PATH")
    parser.add_argument("--require-faster-than", metavar="LABEL",
                        help="stop after a report if Blood ties or exceeds this program's median at any budget")
    parser.add_argument("--scratch", type=Path, default=Path(tempfile.gettempdir()))
    parser.add_argument("--samples", type=int, help="override the original number of samples")
    parser.add_argument("--out", type=Path, required=True, help="directory for new reports")
    parser.add_argument("--resume", action="store_true", help="allow matching partial or completed reports")
    args = parser.parse_args()
    if len({p.name for p in args.reports}) != len(args.reports):
        parser.error("reports must have distinct file names")
    if args.samples is not None and args.samples <= 0:
        parser.error("use a positive sample count")
    names = programs(args.blood, args.program, parser)
    peer = args.require_faster_than
    if peer is not None and (peer == "Blood" or peer not in names):
        parser.error("--require-faster-than needs a comparison label from --program")
    specs = [workload(path, args, names) for path in args.reports]
    if peer is not None:
        for spec in specs:
            if (("Blood" in spec.seqair) != (peer in spec.seqair)
                    or spec.channel.get("Blood") != spec.channel.get(peer)):
                parser.error(f"{spec.save.name} uses different options for Blood and {peer}")
    args.out.mkdir(exist_ok=True, parents=True)
    for spec in specs:
        print(spec.save, flush=True)
        display(run(spec, names))
        if peer is not None:
            require_lead(spec.save, peer)


if __name__ == "__main__":
    main()
