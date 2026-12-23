"""Check only-depth against per-position counts and optionally Rust or Goose Perbase."""

import argparse
import gzip
import os
from pathlib import Path
import random
import re
import tempfile

from bam_fixture import record, write
from bgzf_fixture import encode, END
from depth_common import BIN, run, same

HEADER = b"REF\tPOS\tEND\tDEPTH\n"
REFS = (("a", 353), ("empty", 11), ("b", 190))
SHAPES = ("12M", "3S4M1I5M", "1H6M7N2=4X", "9M4D3M", "4=2X8M", "2M1P3M", "3I")


def generate(seed):
    rng = random.Random(seed)
    data = []
    for i in range(120):
        tid = rng.choice([0, 2])
        start = rng.randrange(REFS[tid][1] - 32)
        cigar = rng.choice(SHAPES)
        ops = [(int(n), op) for n, op in re.findall(r"(\d+)([A-Z=])", cigar)]
        flags = rng.choice([0, 16, 256, 512, 1024, 2048, 272])
        mapq = rng.choice([0, 19, 20, 21, 60, 255])
        name = f"r{i}"
        bases = "A" * sum(n for n, op in ops if op in "MIS=X")
        body = record(name, tid, start, bases, cigar, flags=flags, mapq=mapq)
        data.append((tid, start, ops, flags, mapq, body))
    return sorted(data, key=lambda row: row[:2])


def expected(data, *, include=0, exclude=0, mapq=0, fast=False, merge=True, zeros=False,
             zero=False, bed=False, chunk=1000000, jobs=None, refs=REFS):
    depths = [[0] * n for _, n in refs]
    for tid, pos, ops, flags, quality, _ in data:
        if flags & include != include or flags & exclude or quality < mapq:
            continue
        begin = pos
        for n, op in ops:
            if op in "MDN=X":
                if op != "N" or fast:
                    for i in range(pos, pos + n):
                        depths[tid][i] += 1
                pos += n
        if fast and pos == begin:
            depths[tid][pos] += 1
    if jobs is None:
        jobs = [(i, begin, min(begin + chunk, n)) for i, (_, n) in enumerate(refs)
                for begin in range(0, n, chunk)]
    lines = []
    base = int(not zero)
    tab = "\t\t" if bed else "\t"
    for tid, begin, end in jobs:
        at = begin
        while at < end:
            d = depths[tid][at]
            stop = at + 1
            while merge and stop < end and depths[tid][stop] == d:
                stop += 1
            if merge or zeros or d:
                lines.append(f"{refs[tid][0]}\t{at+base}\t{stop+base}{tab}{d}\n")
            at = stop
    return (HEADER if lines and not bed else b"") + "".join(lines).encode()


def check_counts(root, compare):
    cases = [
        ([], {}),
        (["-z", "-q", 20, "-F", 256], dict(zero=True, mapq=20, exclude=256)),
        (["-n", "-z", "-k", "-f", 16], dict(merge=False, zero=True, zeros=True, include=16)),
        (["-n", "-F", 3848, "-q", 21], dict(merge=False, exclude=3848, mapq=21)),
        (["-x", "-n", "-k", "-z", "-q", 20], dict(fast=True, merge=False, zeros=True, zero=True, mapq=20)),
        (["--bed-format", "-x", "-z"], dict(bed=True, fast=True, zero=True)),
        (["--bed-format", "-n", "-k"], dict(bed=True, merge=False, zeros=True)),
        (["-n", "-f", 65535], dict(merge=False, include=65535)),
    ]
    count = 0
    for seed, csi in ((471, False), (59, True)):
        data = generate(seed)
        path = write(root / f"s{seed}.bam", [row[-1] for row in data], REFS, csi=csi, block_size=167)
        for flags, settings in cases:
            for chunk, threads in ((1000000, 1), (7, 6), (19, 4)):
                args = [*flags, "-c", chunk, "-t", threads]
                want = expected(data, chunk=chunk, **settings)
                for exe in [BIN, *compare]:
                    same(run(path, *args, exe=exe), want, (exe, seed, args))
                count += 1
        zipped = run(path, "-nkz", "-Z", "-T2", "-L1", "-t6", "-c19", "-C0.0001")
        assert zipped.endswith(END)
        same(gzip.decompress(zipped), expected(data, merge=False, zeros=True, zero=True), "compressed")
        same(run(path, "--threads=6", "--chunksize=19", "--zero-base", "--no-merge", "--keep-zeros",
                 "--channel-size-modifier=1e-10"), gzip.decompress(zipped), "short/long options")
    print(f"{count} only-depth cases matched an independent coverage model on {len(compare)+1} engine(s)")


def check_regions(root, compare):
    data = generate(59)
    reads = root / "s59.bam"
    bed = root / "ranges.bed"
    bed.write_bytes(b"b\t37\t42\na\t11\t30\na\t4\t23\na\t6\t8\na\t4\t23\n")
    vcf = root / "positions.vcf.gz"
    vcf.write_bytes(encode(b"##fileformat=VCFv4.3\n##contig=<ID=a,length=353>\n##contig=<ID=b,length=190>\n"
                           b"#CHROM\tPOS\tID\tREF\tALT\tQUAL\tFILTER\tINFO\n"
                           b"a\t31\t.\tA\tT\t.\t.\t.\nb\t40\t.\tAG\tG\t.\t.\t.\nb\t89\t.\tC\tT\t.\t.\t.\n"))
    for flags, targets in [
        (["-b", bed], [(0, 4, 30), (2, 37, 42)]),
        (["-B", vcf], [(0, 30, 31), (2, 39, 40), (2, 88, 89)]),
        (["-b", bed, "-B", vcf], [(0, 4, 31), (2, 37, 42), (2, 88, 89)]),
        (["-b", bed, "-M"], [(0, 4, 23), (0, 4, 23), (0, 6, 8), (0, 11, 30), (2, 37, 42)]),
    ]:
        for chunk, threads in ((7, 1), (7, 6), (1000000, 1)):
            width = chunk * max(1, min(len(os.sched_getaffinity(0)), threads) - 2)
            jobs = [(tid, max(begin, start), min(end, start + width)) for tid, (_, size) in enumerate(REFS)
                    for start in range(0, size, width) for i, begin, end in targets
                    if i == tid and end > start and begin < start + width]
            want = expected(data, jobs=jobs)
            args = [*flags, "-c", chunk, "-t", threads]
            for exe in [BIN, *compare]:
                same(run(reads, *args, exe=exe), want, (exe, args))
    selected = run(reads, "-b", bed, "-t6")
    packed = root / "ranges.bgz"
    packed.write_bytes(encode(b"# comment\n" + bed.read_bytes() + b"b\t191\t300\n"))
    same(run(reads, "-b", packed), selected, "BGZF BED clipping")
    bed.write_bytes(b"# only comments\n")
    assert run(reads, "-b", bed) == b""
    for bad in [b"x\t0\t1\n", b"a\t6\t4\n", b"a\t1\n", b"a\t1\tz\n"]:
        bed.write_bytes(bad)
        run(reads, "-b", bed, ok=False)
    print("Region union, duplicate and nested ranges, clipping, BGZF BED and VCF selection passed")


def check_tiles(root, compare):
    # Cover every side of a 64 KiB cut with constant, changing, skipped,
    # and zero runs. Keep the real chunk edges even for equal depths.
    refs = (("span", 420017), ("gap", 170000))
    starts = [(1, "1M270000D2M"), (65533, "6M"), (65536, "1M132001N4M"),
              (131069, "3M"), (131072, "3M"), (196606, "6M"),
              (262141, "1M4D1M"), (327680, "8M"), (393211, "10M")]
    data = []
    for i, (pos, cigar) in enumerate(starts):
        ops = [(int(n), op) for n, op in re.findall(r"(\d+)([MDN])", cigar)]
        text = "A" * sum(n for n, op in ops if op == "M")
        body = record(f"r{i}", 0, pos, text, cigar, aux=b"ZZZok\0XYc\x01")
        data.append((0, pos, ops, 0, 60, body))
    bed = root / "cuts.bed"
    bed.write_text("span\t19\t409011\nspan\t19\t409011\nspan\t65536\t327680\n")
    ranges = [(0, 19, 409011)] * 2 + [(0, 65536, 327680)]
    cases = [
        ([], {}),
        (["-q61"], dict(mapq=61)),
        (["-x", "-z", "--bed-format"], dict(fast=True, bed=True, zero=True)),
        (["-c103977", "-z"], dict(chunk=103977, zero=True)),
        (["-M", "-b", bed], dict(jobs=ranges)),
        (["-n", "-q61"], dict(merge=False, mapq=61)),
    ]
    for csi in (False, True):
        path = write(root / f"tiles{int(csi)}.bam", [d[-1] for d in data], refs, csi=csi, block_size=101)
        for flags, options in cases:
            wanted = expected(data, refs=refs, **options)
            for count in (1, 8, 32):
                same(run(path, *flags, "-t", count), wanted, (csi, flags, count))
            for exe in compare:
                same(run(path, *flags, "-t8", exe=exe), wanted, (csi, flags, exe))
            zipped = run(path, *flags, "-t16", "-C0.0001", "-Z", "-T2", "-L2")
            same(gzip.decompress(zipped), wanted, (csi, flags, "compressed"))
        plain = run(path, "-nkz", "-t1")
        assert plain.count(b"\n") == sum(n for _, n in refs) + 1
        same(run(path, "-nkz", "-t16"), plain, (csi, "individual and zeros"))
        output = root / "tiles.tsv"
        assert not run(path, "-o", output, "-t1")
        same(output.read_bytes(), expected(data, refs=refs), (csi, "ordered file"))
    print("BAI and CSI coverage, BED duplicates, chunk boundaries and BGZF matched across tile cuts")


def check_coordinates(root, compare):
    # Isolate digit carries without allocating a count for every base
    # of a long reference. Cover both sides of the short-name path.
    cases = [("a", 0), ("xyz", 999940), ("abcd", 1800090), ("chr20", 9999947),
             ("abcdef", 11200093), ("abcdefg", 15000999), ("abcdefgh", 99999950),
             ("abcdefghijk", 268435000)]
    refs = [(name, start + 600) for name, start in cases]
    records = []
    bed = root / "decimal.bed"
    targets = []
    for i, (name, start) in enumerate(cases):
        targets.append(f"{name}\t{start}\t{start + 451}\n")
        for j, offset in enumerate([0, 301]):
            records.append(record(f"r{i}-{j}", i, start + offset, "G" * 150))
    bed.write_text("".join(targets))
    path = write(root / "decimal.bam", records, refs, csi=True)
    for args, zero, keep, as_bed in [([], False, False, False), (["-z"], True, False, False),
                                      (["--bed-format", "-k"], False, True, True)]:
        rows = [] if as_bed else [HEADER.decode()]
        tab = "\t\t" if as_bed else "\t"
        for name, start in cases:
            for j in range(451):
                covered = int(j < 150 or j >= 301)
                if covered or keep:
                    a = start + j + int(not zero)
                    rows.append(f"{name}\t{a}\t{a + 1}{tab}{covered}\n")
        want = "".join(rows).encode()
        for exe in [BIN, *compare]:
            same(run(path, "-n", "-t", 1, "-b", bed, *args, exe=exe), want, (exe, args))
        same(run(path, "-n", "-t8", "-b", bed, *args), want, ("parallel", args))
    print("Individual positions across decimal carries, gaps and reference-name lengths matched")


def check_reused_names(root, compare):
    # Thousands of distinct names force table growth. Queries in later
    # chunks reuse a subset in a different order. Include short and long
    # names with the same prefix, split matches and disjoint pairs.
    size = 20000
    alignments = []
    counts = [0] * size
    for i in range(4096):
        name = f"machine:0000:0123:00000:{i}"
        if i % 13 == 0:
            name = name.ljust(254, "a")
        begin = 2 * i
        shapes = [(begin, "8M"), (begin + i % 12, "3M2N3M"),
                  (13000 + (4096 - i), "1M2D3M")]
        seen = set()
        for j, (pos, cigar) in enumerate(shapes):
            seq = ""
            at = pos
            for n, op in re.findall(r"(\d+)([MDN])", cigar):
                if op == "M":
                    seq += "T" * int(n)
                if op != "N":
                    seen.update(range(at, at + int(n)))
                at += int(n)
            flags = 129 if j == 1 else 65
            alignments.append((pos, record(name, 0, pos, seq, cigar, flags=flags, mate=(0, pos, 0))))
        for x in seen:
            counts[x] += 1
    alignments.sort(key=lambda pair: pair[0])
    path = write(root / "names.bam", [r for _, r in alignments], (("a", size),))
    want = HEADER + "".join(f"a\t{x}\t{x+1}\t{count}\n" for x, count in enumerate(counts)).encode()
    for exe in [BIN, *compare]:
        for chunk in [10000, 20000]:
            same(run(path, "-m", "-n", "-k", "-z", "-t", 1, "-c", chunk, exe=exe), want, (exe, chunk))
    print("4,096 query names with split, touching and disjoint spans matched across chunks")


def check_late_tags(root):
    # A warmed tag layout may not mask a bad field of the same length.
    path = root / "bad-tags.bam"
    output = root / "intact"
    output.write_bytes(b"prior contents")
    good = [record(str(i), 0, i * 1000, "A", aux=b"ZZZabc\0") for i in range(150)]
    for aux in (b"ZZZabcd", b"ZZZ\0bc\0", b"ZZBabc\0"):
        write(path, [*good, record("bad", 0, 150000, "A", aux=aux)], (("span", 315000),))
        for threads in (1, 16, 32):
            run(path, "-o", output, "-t", threads, ok=False)
            assert output.read_bytes() == b"prior contents"
    print("Late malformed fields rejected without replacing output")


def check_mates(root, compare):
    # A split pair, an equal-start tie, a singleton, and an ineligible read.
    shapes = [(0, "p", "5M"), (1, "s", "2M3N4M2D3M"), (2, "p", "4M1I3M"),
              (4, "s", "6M"), (5, "t", "5M"), (5, "t", "6M"), (7, "s", "3M"),
              (9, "other", "1M"), (13, "s", "3M")]
    parts = []
    covered = {}
    for i, (start, name, cigar) in enumerate(shapes):
        ops = re.findall(r"(\d+)([MIDN])", cigar)
        bases = "A" * sum(int(n) for n, op in ops if op in "MI")
        parts.append(record(name, 0, start, bases, cigar, flags=65 if i % 2 else 129,
                            mate=(0, 1, 0), mapq=10 if i == 3 else 60))
        pos = start
        for raw, op in ops:
            n = int(raw)
            if op in "MD":
                covered.setdefault(name, set()).update(range(pos, pos + n))
            if op != "I":
                pos += n
    path = write(root / "paired.bam", parts, (("pair", 30),))
    oracle = HEADER + "".join(f"pair\t{i}\t{i+1}\t{sum(i in p for p in covered.values())}\n"
                              for i in range(30)).encode()
    same(run(path, "-mnkz"), oracle, "mate union")
    for args in [["-m"], ["-m", "-q", 20], ["-m", "--bed-format", "-z"], ["-m", "-n", "-k"]]:
        for size in [1, 5, 7, 1000000]:
            got = run(path, *args, "-c", size, "-t6")
            same(got, run(path, *args, "-c", size, "-t1"), (args, size))
            for exe in compare:
                same(got, run(path, *args, "-c", size, "-t", 6, exe=exe), (exe, args, size))
    print("Mate union, skipped spans, insertions, deletions and clipped endpoints passed")


def check_extreme_counts(root, compare):
    # Both boundaries exceed 16 bits. The shared endpoint cancels.
    path = root / "high.bam"
    n = 65537
    records = [record("a", 0, 1, "AAA", "3M")] * n + [record("b", 0, 4, "CC", "2M")] * n
    write(path, records, (("high", 9), ("next", 7)))
    want = HEADER + b"high\t0\t1\t0\nhigh\t1\t6\t65537\nhigh\t6\t9\t0\nnext\t0\t7\t0\n"
    for exe in [BIN, *compare]:
        for threads in (1, 6):
            same(run(path, "-z", "-t", threads, exe=exe), want, (exe, threads, "high coverage"))
    print("High counts on both sides of a shared boundary matched across workers")


def check_failures(root):
    path = root / "s471.bam"
    for args in [
        ["-t0"], ["-c0"], ["-c4294967296"], ["-q256"], ["-f65536"], ["-F65536"],
        ["-L10"], ["-T0"], ["-C0"], ["-CNaN"], ["-Cinf"], ["-C-0.1"], ["-C1000001"],
        ["-mx"], ["--bad"], ["-q"], ["--zero-base=1"], ["-q1", "--min-mapq", 2],
        ["--no-header"], ["-Q1"], [path], ["-o", path], ["-o", path.with_suffix(".bam.bai")],
    ]:
        run(path, *args, ok=False)
    run("-", ok=False)
    alias = root / "alias"
    alias.hardlink_to(path.with_suffix(".bam.bai"))
    run(path, "-o", alias, ok=False)
    source = root / "target.bed"
    source.write_bytes(b"a\t1\t20\n")
    run(path, "-b", source, "-o", source, ok=False)
    assert source.read_bytes() == b"a\t1\t20\n"
    missing = root / "missing.bam"
    missing.write_bytes(path.read_bytes())
    run(missing, ok=False)
    # The fifth region is corrupt. Earlier workers can have filled the
    # ordered output queues and written several batches before it fails.
    broken = write(root / "broken.bam", [record("first", 0, 0, "A"), record("last", 1, 1, "A")[:-1]],
                   (("long", 100000), ("bad", 25000)))
    dst = root / "out"
    dst.write_bytes(b"untouched\n")
    before = set(root.iterdir())
    for threads in (1, 6, 32):
        for flags in ([], ["-Z", "-T2"]):
            run(broken, "-t", threads, "-C0.0001", "-nk", "-c25000", *flags, "-o", dst, ok=False)
            assert set(root.iterdir()) == before and dst.read_bytes() == b"untouched\n"
    print("Argument, missing index, input alias and late worker error checks passed")


def check_output(root):
    path = write(root / "large.bam", [record("span", 0, 700, "A", "1M12000D")], (("long", 235411),))
    want = run(path, "-nkz", "-c23000", "-t1")
    assert want.count(b"\n") == 235412
    for threads in (4, 6, 20):
        args = ["-nkz", "-c23000", "-t", threads, "-C0.0001"]
        same(run(path, *args), want, (threads, "plain"))
        dst = root / "output.bgz"
        assert not run(path, *args, "-Z", "-L2", "-T4", "-o", dst)
        same(gzip.decompress(dst.read_bytes()), want, (threads, "bgzf"))
    print("Ordered output and compressed files matched across 235,411 positions")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--compare", type=Path, action="append", default=[])
    args = parser.parse_args()
    with tempfile.TemporaryDirectory(prefix="bloodverse-only-") as tmp:
        root = Path(tmp)
        check_counts(root, args.compare)
        check_regions(root, args.compare)
        check_tiles(root, args.compare)
        check_coordinates(root, args.compare)
        check_reused_names(root, args.compare)
        check_late_tags(root)
        check_mates(root, args.compare)
        check_extreme_counts(root, args.compare)
        check_failures(root)
        check_output(root)


if __name__ == "__main__":
    main()
