#!/usr/bin/env python3
"""Build Perbase twice with the same sources, once using a local training profile."""

import argparse
import json
import os
from pathlib import Path
import re
import shutil
import subprocess
import sys
import tempfile

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "bench"))
from scaling import file_id, host_cpu, index_info, verify_stream


def tool_path():
    clang = shutil.which("clang")
    if clang:
        version = subprocess.check_output([clang, "--version"], text=True)
        match = re.search(r"clang version (\d+)", version)
        if match and (path := shutil.which("llvm-profdata-" + match.group(1))):
            return path
    return shutil.which("llvm-profdata")


def train(bam, bed, root, tool):
    """Accumulate a profile on one selection and verify the two optimized builds."""
    output = root / "out"
    output.mkdir()
    raw = root / "profiles"
    raw.mkdir()
    trainer = root / "train"
    control = output / "control"
    trained = output / "blood-perbase"
    profile = output / "perbase.profdata"
    merge_input = root / "depth.tsv"
    selector = ["-b", bed] if bed else []
    depth = [bam, *selector, "-t", "1", "-c", "1000000"]
    flags = ["--opt", "3"]

    def build(program, *args):
        subprocess.run(["blood", "build", "perbase.main", "--db", root / "store",
                        *flags, *args, "-o", program], cwd=ROOT, check=True)

    build(trainer, "--pgo", f"generate={raw}")
    env = {**os.environ, "LLVM_PROFILE_FILE": str(raw / "%m-%p.profraw")}
    with merge_input.open("xb") as stream:
        subprocess.run([trainer, "only-depth", *depth], stdout=stream, env=env, check=True)
    for args in (["base-depth", *depth], ["base-depth", *depth, "-m"],
                 ["merge-adjacent", merge_input], ["merge-adjacent", merge_input, "-Z", "-T", "1", "-L", "2"]):
        subprocess.run([trainer, *args], stdout=subprocess.DEVNULL, env=env, check=True)
    profiles = sorted(raw.glob("*.profraw"))
    if not profiles:
        raise RuntimeError("no profiles written by the training executable")
    subprocess.run([tool, "merge", *profiles, "-o", profile], check=True)
    build(trained, "--pgo", f"use={profile}")
    build(control)
    identity = file_id(merge_input)
    for binary in (control, trained):
        result = verify_stream([binary, "only-depth", *depth], root)
        if (result["output_bytes"], result["output_sha256"]) != (identity["bytes"], identity["sha256"]):
            raise ValueError(f"{binary.name} disagrees with the training build")
    manifest = {
        "toolchain": subprocess.check_output(["blood", "--version"], text=True).strip(),
        "llvm_profdata": subprocess.check_output([tool, "--version"], text=True).strip(),
        "cpu": host_cpu(), "blood_cpu": os.environ.get("BLOOD_CPU"), "flags": flags,
        "input": file_id(bam), "index": index_info(bam), "bed": file_id(bed) if bed else None,
        "training_tsv": identity, "profiles": len(profiles), "instrumented": file_id(trainer),
        "files": {path.name: file_id(path) for path in (profile, trained, control)},
        "driver": file_id(Path(__file__)),
    }
    (output / "build.json").write_text(json.dumps(manifest, indent=2) + "\n")
    return output


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("bam", type=Path, help="small indexed training BAM")
    parser.add_argument("out", type=Path, help="new directory for both builds, profile and manifest")
    parser.add_argument("--bed", type=Path, help="limit training to BED intervals")
    parser.add_argument("--llvm-profdata", help="override the tool selected from PATH")
    args = parser.parse_args()
    tool = shutil.which(args.llvm_profdata) if args.llvm_profdata else tool_path()
    if not tool:
        parser.error("install llvm-profdata for the Clang version used by Blood")
    if args.out.is_symlink() or args.out.exists():
        parser.error("choose a new output directory")
    if not args.bam.is_file() or args.bed and not args.bed.is_file():
        parser.error("supply an indexed BAM and a readable BED when restricting training")
    args.out.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(prefix="bloodverse-pgo-", dir=args.out.parent) as work:
        output = train(args.bam.resolve(), args.bed.resolve() if args.bed else None, Path(work).resolve(), tool)
        output.rename(args.out)
    print("Profiled program, unprofiled control and build metadata in", args.out)


if __name__ == "__main__":
    main()
