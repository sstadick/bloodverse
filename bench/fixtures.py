#!/usr/bin/env python3
"""Regenerate the two chromosome 20 BAMs, their merge inputs and the chromosome 1 BED."""

import argparse
from itertools import islice
import json
from pathlib import Path
import subprocess
import tempfile

from scaling import BLOOD, file_id


REPORTS = Path(__file__).resolve().parent / "results/2026-12-23/scaling"


def subset(bam, output, chrom, begin, end):
    """Keep the original alignment header, including references with no records."""
    import pysam

    with pysam.AlignmentFile(bam, "rb", require_index=True) as source:
        with pysam.AlignmentFile(output, "wb", header=source.header) as target:
            for item in source.fetch(chrom, begin, end):
                target.write(item)
    pysam.index(str(output))


def prefix(path, destination, rows):
    """Include exactly the first N data rows plus the header."""
    with path.open("rb") as source, destination.open("xb") as out:
        count = 0
        for row in islice(source, rows + 1):
            out.write(row)
            count += 1
        if count != rows + 1:
            raise ValueError(f"expected at least {rows} data rows in {path}")


def identities():
    def config(name):
        return json.loads((REPORTS / f"{name}.json").read_text())["config"]

    result = {"depth.tsv": config("merge")["input"], "first-1m.tsv": config("ports/merge")["input"],
              "region.bed": config("region/base")["bed"]}
    for name, key in (("chr20", "base"), ("window", "ports/bam-only")):
        cfg = config(key)
        result[name + ".bam"] = cfg["input"]
        idx = cfg["index"]
        result[name + ".bam.bai"] = {k: idx[k] for k in ("bytes", "sha256")}
    return result


def prepare(bam, root, binary, expected):
    subset(bam, root / "chr20.bam", "chr20", 0, 64444167)
    subset(bam, root / "window.bam", "chr20", 10000000, 20000000)
    (root / "region.bed").write_bytes(b"chr1\t125000000\t126000000\n")
    depth = root / "depth.tsv"
    subprocess.run([binary, "only-depth", root / "chr20.bam", "-t", "8", "-c", "1000000",
                    "-o", depth], check=True)
    prefix(depth, root / "first-1m.tsv", 1000000)
    result = {name: file_id(root / name) for name in expected}
    if result["chr20.bam"] == expected["chr20.bam"] and result["depth.tsv"] != expected["depth.tsv"]:
        raise ValueError("only-depth output differs for the original BAM")
    return result


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("bam", type=Path, help="indexed HG00157.final.bam")
    parser.add_argument("out", type=Path, help="new folder for the derived files")
    parser.add_argument("--blood", type=Path, default=BLOOD)
    args = parser.parse_args()
    if args.out.exists() or args.out.is_symlink():
        parser.error("choose a new output directory")
    if not args.bam.is_file() or not args.blood.is_file():
        parser.error("supply an existing BAM and build the Blood executable first")
    import pysam

    expected = identities()
    args.out.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(prefix="bloodverse-fixtures-", dir=args.out.parent) as tmp:
        root = Path(tmp) / "data"
        root.mkdir()
        result = prepare(args.bam, root, args.blood.resolve(), expected)
        root.rename(args.out)
    print(f"pysam {pysam.__version__}, samtools {pysam.__samtools_version__}")
    for name, info in sorted(result.items()):
        verdict = "match" if info == expected[name] else "different"
        print(f"{name:18} {info['bytes']:11}  {verdict:9}  {info['sha256']}")
    if result != expected:
        print("Some derived files differ from the saved inputs. See bench/fixtures.md before timing.")


if __name__ == "__main__":
    main()
