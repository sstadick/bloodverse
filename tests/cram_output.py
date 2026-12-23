"""Verify Blood CRAM output using pysam, random access and both depth commands."""

import argparse
import gzip
import itertools
from pathlib import Path
from struct import pack
import tempfile

import pysam

from bam_fixture import bam, record
from cram import FIELDS, compare, depth, generate, reindex, build_index
from cram_writer import encode, check_frames, NORMAL, RICH, UNMAPPED, HEADER


def equivalent(expected, actual):
    for i, (a, b) in enumerate(itertools.zip_longest(expected, actual)):
        assert a is not None and b is not None, (i, "record count")
        for name in FIELDS:
            first, second = getattr(a, name), getattr(b, name)
            assert first == second, (i, a.query_name, name, str(first)[:100], str(second)[:100])
        # This writer preserves tag order. Integer storage widths can differ
        # between SAM (text) and BAM or CRAM (binary).
        assert a.get_tags() == b.get_tags(), (a.query_name, a.get_tags(), b.get_tags())


def special(root):
    long = HEADER + b"a\t0\tq\t3\t3\t" + b"1M1I" * 32769 + b"\t*\t0\t0\t" + b"A" * 65538 + b"\t*\tZZ:i:-9\n"
    cases = [(HEADER, HEADER), (UNMAPPED, UNMAPPED), (RICH, NORMAL), (long, long)]
    for index, (source, expected) in enumerate(cases):
        path = root / f"special-{index}.cram"
        path.write_bytes(encode(source, 1, 1, 2))
        sam = root / "expected.sam"
        # HTSlib requires a SAM header for iteration, including a file of unmapped reads.
        sam.write_bytes((HEADER if expected == UNMAPPED else b"") + expected)
        build_index(path)
        with pysam.AlignmentFile(sam, "r", check_sq=False) as a, pysam.AlignmentFile(path, "rc", check_sq=False) as b:
            equivalent(a, b.fetch(until_eof=True))


def binary_fields(root):
    """Check NaN payloads, long tag dictionaries and detached mate coordinates."""
    path = root / "tags.cram"
    nan = b"Naf" + pack("<I", 0x7fc01975) + b"AbBf" + pack("<III", 2, 0x7fc12345, 0x80000000)
    raw = bam([record("nan", 0, 1, "A", aux=nan)])[0]
    path.write_bytes(encode(raw, 6, 0, source="bam"))
    decoded = gzip.decompress(pysam.view("-b", "--no-PG", str(path)))
    assert nan in decoded
    items = []
    for i in range(201):
        tag = bytes((65 + i // 26, 65 + i % 26)) + b"S" + pack("<H", i)
        aux = b"MDZ1\0" + tag + b"NMC\0"
        items.append(record(str(i), 0, i, "A", aux=aux, mate=(1, 100 + i, 0), flags=97))
    items += [record("edge", 1, 2147483646, "C", mate=(0, 2147483646, -268435456), flags=145)]
    original = root / "tags.bam"
    original.write_bytes(bam(items, (("a", 2147483647), ("b", 2147483647)), csi=True)[0])
    path.write_bytes(encode(original, 2, 1, source="bam"))
    build_index(path)
    with pysam.AlignmentFile(original) as source, pysam.AlignmentFile(path, "rc") as dest:
        equivalent(source, dest)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--compare", action="append", type=Path, default=[])
    options = parser.parse_args()
    with tempfile.TemporaryDirectory(prefix="bloodverse-writer-oracle-") as tmp:
        root = Path(tmp)
        bam, ref = generate(root)
        total = pysam.view("-c", str(bam)).strip()
        for minor, level, count in ((0, 0, 17), (0, 6, 37), (1, 1, 10000), (1, 9, 52)):
            raw = encode(bam, level, minor, count, source="bam")
            sizes, _ = check_frames(raw, minor, level)
            assert sum(sizes) == int(total) and max(sizes) <= count
            path = root / f"blood-3.{minor}-L{level}.cram"
            path.write_bytes(raw)
            pysam.quickcheck(str(path))
            pysam.index(str(path))
            with pysam.AlignmentFile(bam, "rb") as original, pysam.AlignmentFile(path, "rc") as encoded:
                assert original.header.to_dict() == encoded.header.to_dict()
                equivalent(original, encoded)
            compare(path, ref, root, self_contained=True)
            reindex(path, ref, root, True)
            depth(path, bam, ref, True, options.compare)
        special(root)
        binary_fields(root)
        print(f"Blood wrote four layouts of {total} records each. HTSlib, CRAI and 20 depth checks passed.")


if __name__ == "__main__":
    main()
