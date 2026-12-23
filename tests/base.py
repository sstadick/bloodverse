"""Independent small pileup oracle and end-to-end checks for base-depth."""

import argparse
from collections import defaultdict
from dataclasses import dataclass
from functools import partial
import gzip
import hashlib
from pathlib import Path
import random
import re
from struct import pack
import tempfile

from bam_fixture import record, write
from bgzf_fixture import END, member
from depth_common import BIN, run as depth, same

run = partial(depth, command="base-depth")
REFS = (("a", 103), ("empty", 14), ("b", 61))
COLS = "DEPTH A C G T N R Y S W K M INS DEL REF_SKIP FAIL COUNT_OF_MATE_RESOLUTIONS NEAR_MAX_DEPTH"
CIGARS = ("11M", "2S5M2I3M", "1H3=2X3M", "2M13N6M", "6M3D2M", "4I", "6M1P2M")
STRATEGIES = ["Original", "N", "IUPAC", *(a + b for a in ("BaseQualMapQual", "MapQualBaseQual")
                                        for b in ("FirstInPair", "N", "IUPAC"))]
AMBIGUITY = {"AG": "R", "CT": "Y", "CG": "S", "AT": "W", "GT": "K", "AC": "M"}


@dataclass
class Read:
    name: str
    tid: int
    start: int
    seq: str
    cigar: str
    quals: list
    flags: int = 0
    mapq: int = 60

    def encode(self):
        return record(self.name, self.tid, self.start, self.seq, self.cigar, qual=self.quals,
                      flags=self.flags, mapq=self.mapq)

    def cells(self):
        """Expand this tiny alignment into one cell per reference base."""
        q = 0
        cells = []
        for raw, op in re.findall(r"(\d+)([A-Z=])", self.cigar):
            n = int(raw)
            if op in "M=X":
                cells.extend((self.seq[i], self.quals[i], False) for i in range(q, q + n))
            elif op in "DN":
                cells.extend([(op.lower(), 255, False)] * n)
            elif op == "I" and cells:
                cells[-1] = (*cells[-1][:2], True)
            if op in "MIS=X":
                q += n
        return cells


def generate(seed, grouped=False):
    rng = random.Random(seed)
    reads = []
    for i in range(76):
        tid = rng.choice([0, 2])
        start = rng.randrange(REFS[tid][1] - 22)
        cigar = CIGARS[i % len(CIGARS)]
        length = sum(int(n) for n, op in re.findall(r"(\d+)([A-Z=])", cigar) if op in "MIS=X")
        seq = "".join(rng.choices("ACGTNMR=SVWYHKDB", k=length))
        quals = rng.choices([0, 19, 20, 21, 40], k=length) if i % 7 else [255] * length
        flags = rng.choice([0, 16, 256, 512, 1024, 2048])
        reads.append(Read(f"r{i}", tid, start, seq, cigar, quals, flags, rng.choice([0, 19, 20, 21, 60, 255])))
    reads.sort(key=lambda r: (r.tid, r.start))
    if grouped:
        for i, r in enumerate(reads):
            r.name = f"{r.tid}_{i // 3}"
            r.flags |= 64 if not i % 3 else 128
    return reads


def resolve(group, strategy):
    def better(left, right):
        a, ab, aq, _, ap = left
        b, bb, bq, _, bp = right
        if not ap or not bp:
            return ap or not bp
        fallback = strategy == "Original" or ab.islower() or bb.islower()
        def key(r, quality):
            first = bool(r.flags & 64)
            if fallback:
                return (r.mapq, first)
            score = [r.mapq, quality] if strategy.startswith("Map") else [quality, r.mapq]
            if strategy in ("IUPAC", "N"):
                score = []
            if strategy.endswith("FirstInPair"):
                score.append(first)
            return tuple(score)
        return key(a, aq) >= key(b, bq)

    # The preference switches for gaps. Compare each incoming read with
    # its predecessors, preserving the order of the other reads.
    ranked = []
    for cell in group:
        at = len(ranked)
        while at and better(cell, ranked[at - 1]):
            at -= 1
        ranked.insert(at, cell)
    r, b, q, ins, passed = ranked[0]
    code = b if b in "ACGTdn" else "N"
    if (len(ranked) > 1 and b not in "dn" and ranked[1][1] not in "dn" and ranked[1][4]
            and strategy.endswith(("N", "IUPAC"))):
        other, base, quality, _, _ = ranked[1]
        if strategy in ("IUPAC", "N") or (r.mapq == other.mapq and q == quality):
            if b != base:
                code = AMBIGUITY.get("".join(sorted([b, base])), "N") if strategy.endswith("IUPAC") else "N"
    return code, q, ins, passed


def expected(reads, *, mapq=0, baseq=0, include=0, exclude=0, zero=False, zeros=False,
             mates=None, limit=100000, reference=None, jobs=None):
    lines = []
    if jobs is None:
        jobs = [(tid, 0, n) for tid, (_, n) in enumerate(REFS)]
    for tid, begin, end in jobs:
        pos_cells = defaultdict(list)
        ends = []
        previous = 0 if tid == 0 else -1
        for read in reads:
            if read.tid != tid or read.start >= end or read.flags & 4:
                continue
            cells = read.cells()
            if read.start + max(1, len(cells)) <= begin:
                continue
            ends = [e for e in ends if e >= read.start]
            if previous == read.start and len(ends) >= limit:
                continue
            if cells or previous != read.start:
                ends.append(read.start + len(cells))
            previous = read.start
            ok = read.mapq >= mapq and read.flags & include == include and not read.flags & exclude
            for pos, cell in enumerate(cells, read.start):
                pos_cells[pos].append((read, *cell, ok))
        for pos in range(begin, end):
            cells = pos_cells[pos]
            if not cells and not zeros:
                continue
            groups = defaultdict(list)
            for i, cell in enumerate(cells):
                groups[cell[0].name if mates else i].append(cell)
            counts = [0] * 17
            for group in groups.values():
                b, q, ins, passed = resolve(group, mates or "Original")
                if not passed:
                    counts[15] += 1
                    continue
                counts[16] += len(group) > 1
                if b == "n":
                    counts[14] += 1
                else:
                    counts[0] += 1
                    if b == "d":
                        counts[13] += 1
                    else:
                        counts[1 + "ACGTNRYSWKM".index(b if q >= baseq else "N")] += 1
                        counts[12] += ins
            cols = [REFS[tid][0], str(pos + int(not zero))]
            if reference:
                cols.append(reference[tid][pos])
            near = len(cells) > limit - limit // 100
            lines.append("\t".join([*cols, *map(str, counts), str(near).lower()]))
    header = ("REF POS " + ("REF_BASE " if reference else "") + COLS).replace(" ", "\t")
    return ("\n".join([header, *lines]) + "\n").encode() if lines else b""

def exercise(path, args, wanted, compare):
    for exe in [BIN, *compare]:
        same(run(path, *args, exe=exe), wanted, (exe, args))


def check_columns(root, compare):
    cases = [
        ([], {}),
        (["-k", "-z"], dict(zeros=True, zero=True)),
        (["-F", 3848, "-q", 20, "-Q", 20], dict(exclude=3848, mapq=20, baseq=20)),
        (["-f", 16, "-Q", 21], dict(include=16, baseq=21)),
        (["-F", 256, "-q", 255, "-Q", 255], dict(exclude=256, mapq=255, baseq=255)),
        (["-f", 65535, "-k"], dict(include=65535, zeros=True)),
    ]
    count = 0
    for seed, csi in [(71, True), (217, False)]:
        reads = generate(seed)
        path = write(root / f"base-{seed}.bam", [r.encode() for r in reads], REFS, csi=csi, block_size=227)
        for flags, filters in cases:
            want = expected(reads, **filters)
            for chunk, threads in ((1000000, 1), (7, 6), (19, 4)):
                exercise(path, [*flags, "-c", chunk, "-t", threads], want, compare)
                count += 1
    print(f"{count} base-depth cases matched independent CIGAR expansion on {len(compare)+1} engine(s)")


def check_mates(root, compare):
    count = 0
    for seed in (47, 351):
        reads = generate(seed, True)
        path = write(root / f"mates-{seed}.bam", [r.encode() for r in reads], REFS)
        for strategy in STRATEGIES:
            for flags, options in [([], {}), (["-F", 256, "-q", 20, "-Q", 21],
                                            dict(exclude=256, mapq=20, baseq=21))]:
                args = ["-m", "--mate-resolution-strategy", strategy, "-t", 6, "-c", 7, *flags]
                want = expected(reads, mates=strategy, **options)
                exercise(path, args, want, compare)
                count += 1
        # Equal-quality conflicts with all six two-base ambiguity codes.
        pairs = [Read(f"pair-{i}", 0, i, b, "1M", [30], flag)
                 for i, pair in enumerate(AMBIGUITY) for b, flag in zip(pair, [65, 129])]
        path = write(root / "ties.bam", [r.encode() for r in pairs], REFS)
        for strategy in STRATEGIES:
            want = expected(pairs, mates=strategy)
            exercise(path, ["-t", 1, "-m", "--mate-resolution-strategy", strategy], want, compare)
            same(run(path, "-m", "--mate-resolution-strategy", strategy.swapcase()), want, strategy)
    print(f"{count} overlap cases and all six IUPAC ties matched across nine strategies")


def check_mixed_ties(root):
    # C and A tie under IUPAC. Comparing either with a deletion uses MAPQ,
    # which places the gap between C and A. This is not a total order.
    # Rust 1.4.1 can select the deletion. Goose and Zig agree with the
    # input-order insertion rule in the independent oracle.
    reads = [
        Read("shared", 0, 0, "CCC", "3M", [30] * 3, mapq=20),
        Read("shared", 0, 0, "AAA", "3M", [30] * 3, mapq=0),
        Read("shared", 0, 0, "GG", "1M1D1M", [30] * 2, mapq=10),
    ] * 7
    path = write(root / "mixed.bam", [r.encode() for r in reads], REFS)
    want = expected(reads, mates="IUPAC")
    fields = want.decode().splitlines()
    assert len(fields) == 4
    for row, base in zip(fields[1:], "RCR"):
        assert row.split("\t")[fields[0].split("\t").index(base)] == "1"
    for budget in (["-t1"], ["-t6", "-c1"]):
        flags = ["-m", "--mate-resolution-strategy", "IUPAC", *budget]
        same(run(path, *flags), want, ("mixed gap and base ties", flags))
    print("IUPAC ties across 21 same-name reads with deletions retained input order")


def check_components(root, compare):
    # The same name reappears after touching and disjoint half-open spans.
    # The first read outlives the second. A third overlapping read should
    # keep the first group together, including across a chunk boundary.
    pairs = [
        Read("repeat", 0, 1, "A" * 10, "10M", [20] * 10, 65, 30),
        Read("repeat", 0, 4, "CC", "2M", [21, 4], 129, 40),
        Read("repeat", 0, 11, "GGGT", "2M1D2M", [25] * 4, 129, 45),
        Read("repeat", 0, 12, "AAAAAA", "6M", [35] * 6, 65, 3),
        Read("repeat", 0, 30, "CGCG", "4M", [5] * 4, 65, 50),
        Read("repeat", 0, 32, "TCT", "3M", [22] * 3, 129, 50),
    ]
    third = Read("repeat", 0, 5, "TTGTGT", "6M", [18] * 6, 65, 29)
    for label, reads in (("pairs", pairs), ("triple", [*pairs[:2], third, *pairs[2:]])):
        path = write(root / f"components-{label}.bam", [r.encode() for r in reads], REFS)
        for strategy in STRATEGIES:
            for flags, options in [([], {}), (["-q", 10, "-Q", 19], dict(mapq=10, baseq=19))]:
                args = ["-m", "--mate-resolution-strategy", strategy, *flags]
                want = expected(reads, mates=strategy, **options)
                exercise(path, [*args, "-t", 1], want, compare)
                same(run(path, *args, "-t6", "-c5"), want, (label, strategy, "split job"))
    print("Touching, separated and overlapping reads with reused names matched all nine strategies")


def check_pair_masks(root, compare):
    # A losing interval can start or end inside any reference-consuming
    # operation. Its bases outside the overlap must still count, and the
    # near-depth flag sees the original number of admitted alignments.
    reads = []
    for i, cigar in enumerate(("1M2I4M", "2M2D3M", "1M4N4M", "2S5M", "3=2X")):
        n = sum(int(n) for n, op in re.findall(r"(\d+)([A-Z=])", cigar) if op in "MIS=X")
        x = i * 15
        reads.extend([
            Read(f"p{i}", 0, x, "A" * n, cigar, list(range(5, 5 + n)), 129, 8 if i == 4 else 20),
            Read(f"p{i}", 0, x + 1, "CT", "2M", [20, 15], 65, 8 if i >= 3 else 40),
        ])
    path = write(root / "masked.bam", [r.encode() for r in reads], REFS)
    for limit in (1, 100):
        want = expected(reads, mates="Original", mapq=10, baseq=7, limit=limit)
        if limit == 1:
            assert b"\ttrue\n" in want
        exercise(path, ["-t", 1, "-m", "-q", 10, "-Q", 7, "-D", limit], want, compare)
        same(run(path, "-t6", "-m", "-q10", "-Q7", "-D", limit, "-c5"), want, "pair clipping")
    print("Paired insertions, deletions, skips, filtering and raw near-depth counts matched")


def check_limits(root, compare):
    reads = [Read(f"r{i}", 0, pos, "GT", "2M", [10, 20], flags=16 if i % 2 else 0)
             for i, pos in enumerate([0] * 6 + [1] * 9 + [3] * 3 + [7] * 199)]
    path = write(root / "caps.bam", [r.encode() for r in reads], REFS)
    for limit in (0, 1, 5, 7, 100, 199, 200, 201, 4294967295):
        for threads in (1, 6):
            want = expected(reads, limit=limit, exclude=16)
            exercise(path, ["-t", threads, "-D", limit, "-F", 16], want, compare)
    assert b"\ttrue\n" in expected(reads, limit=200)
    data = record("payload", 0, 4, "A", aux=b"ZZZ" + b"x" * 48 + b"\0")
    path = write(root / "payload.bam", [data], REFS)
    want = run(path)
    for threads in (1, 6):
        same(run(path, "-t", threads, "--max-region-bytes", 13), want, "exact payload fit")
        for opts in ([], ["-D0"]):
            run(path, "-t", threads, "--max-region-bytes", 12, *opts, ok=False)
    print("Whole-read admission, near-depth reporting and exact payload limits passed")


def check_admission_changes(root, compare):
    # Many short-lived ends precede a dense group. Later starts must free
    # the correct slots. An end equal to the current start stays active.
    reads = []
    for tid in (0, 2):
        for pos in range(50):
            amount = {28: 195, 29: 45, 31: 390, 34: 224, 40: 149}.get(pos, 13)
            for i in range(amount):
                n = 1 + (pos + i * 5) % 7
                seq = "ACGTTGC"[:n]
                reads.append(Read(f"r{len(reads)}", tid, pos, seq, f"{n}M", [20] * n,
                                  flags=16 if i % 5 == 0 else 0))
    path = write(root / "admission.bam", [r.encode() for r in reads], REFS)
    for limit in (127, 128, 129, 256, 512):
        want = expected(reads, limit=limit, exclude=16)
        for extra in ([], ["-m"]):
            exercise(path, ["-t", 1, "-F", 16, "-D", limit, *extra], want, compare)
    print("Sparse and dense starts matched the per-read depth-limit oracle")


def fasta(root, seqs, compressed):
    path = root / ("ref.fa.gz" if compressed else "ref.fa")
    data = bytearray()
    index = []
    for (name, _), seq in zip(REFS, seqs):
        data.extend(f">{name} description\n".encode())
        index.append(f"{name}\t{len(seq)}\t{len(data)}\t11\t12\n")
        for i in range(0, len(seq), 11):
            data.extend(seq[i:i + 11].encode() + b"\n")
    Path(str(path) + ".fai").write_text("".join(index))
    if compressed:
        blocks = bytearray()
        entries = []
        for i in range(0, len(data), 29):
            if i:
                entries.append(pack("<QQ", len(blocks), i))
            blocks.extend(member(data[i:i + 29]))
        Path(str(path) + ".gzi").write_bytes(pack("<Q", len(entries)) + b"".join(entries))
        data = blocks + END
    path.write_bytes(data)
    return path


def check_reference(root, compare, compare_bgzf):
    reads = generate(71)
    path = root / "base-71.bam"
    seqs = [("AcgTN" * n)[:n] for _, n in REFS]
    bed = root / "targets.bed"
    targets = [(0, 1, 30), (0, 1, 30), (0, 3, 7), (1, 1, 9), (2, 12, 34)]
    bed.write_text("".join(f"{REFS[i][0]}\t{start}\t{end}\n" for i, start, end in targets))
    for compressed in (False, True):
        ref = fasta(root, seqs, compressed)
        # Rust 1.4.1 reads the compressed bytes as FASTA and its zero-capacity
        # cache can panic. Compare those cases only to supporting programs.
        supported = compare_bgzf if compressed else compare
        for cache in (0, 1, 10):
            args = ["-r", ref, "-k", "-z", "-b", bed, "-M", "--ref-cache-size", cache]
            want = expected(reads, zero=True, zeros=True, reference=seqs, jobs=targets)
            same(run(path, *args, "-t6", "-C0.00000001"), want, "reference cache")
            exercise(path, [*args, "-t", 1], want, supported if cache else compare_bgzf)
        want = expected(reads, reference=seqs, zeros=True)
        exercise(path, ["-r", ref, "-k", "-c", 7, "-t", 6], want, supported)
        out = root / "depth.bgz"
        assert not run(path, "-kZ", "-t6", "-c7", "-T2", "-r", ref, "-o", out)
        data = out.read_bytes()
        assert data.endswith(END)
        same(gzip.decompress(data), want, "compressed depth")
        for ext in ("", ".fai", ".gzi"):
            original = Path(str(ref) + ext)
            run(path, "-r", ref, "-o", original, ok=False)
            if original.exists():
                link = root / "alias"
                link.hardlink_to(original)
                run(path, "-r", ref, "-o", link, ok=False)
                link.unlink()
    print("Plain and BGZF references, nested windows, disabled caching and file protection passed")


def check_batches(root, compare):
    # Enough data to compact the store more than once. The read pairs
    # on either side of each boundary must still meet at the right bases.
    size = 13500
    ref = root / "batch.fa"
    sequence = ("acGtN" * size)[:size]
    ref.write_text(">a\n" + sequence + "\n")
    Path(str(ref) + ".fai").write_text(f"a\t{size}\t3\t{size}\t{size+1}\n")
    parts = []
    counts = [[0] * 17 for _ in range(size)]
    for i in range(6500):
        pos = 2 * i
        for offset, base, flag in [(0, "A", 65), (32, "C", 129)]:
            data = record(f"p{i}", 0, pos + offset, base * 80, flags=flag)
            parts.append((pos + offset, data))
        for j in range(112):
            c = counts[pos + j]
            c[0] += 1
            if 32 <= j < 80:
                c[11] += 1
                c[16] += 1
            else:
                c[1 if j < 32 else 2] += 1
    parts.sort(key=lambda part: part[0])
    path = write(root / "batch.bam", [r for _, r in parts], (("a", size),))
    for strategy in ("IUPAC", "Original"):
        flags = ["-m", "--mate-resolution-strategy", strategy, "-r", ref, "-k", "-z"]
        lines = [("REF POS REF_BASE " + COLS).replace(" ", "\t")]
        for pos, c in enumerate(counts):
            if strategy == "Original":
                # Equal MAPQ selects the first read in the pair.
                c[1] += c[11]
                c[11] = 0
            lines.append("\t".join(["a", str(pos), sequence[pos], *map(str, c), "false"]))
        want = ("\n".join(lines) + "\n").encode()
        exercise(path, [*flags, "-t", 1], want, compare)
        same(run(path, *flags, "-t6", "-c1003"), want, ("batched pairs", strategy))
    out = root / "partial.tsv"
    run(path, *flags, "--max-region-bytes", 2000000, "-o", out, ok=False)
    assert not out.exists()
    print("6,500 overlapping pairs matched independent counts across batches and jobs")


def check_output_queues(root):
    # Force workers to send several batches for each small region.
    # Reads crossing multiple regions test the order at slot reuse.
    refs = (("long", 173421),)
    records = [record("shared", 0, 15, "AC", "1M140001N1M", flags=65),
               record("shared", 0, 4800, "GT", "1M120002D1M", flags=129)]
    path = write(root / "ordered.bam", records, refs)
    for extra in ([], ["-m"]):
        opts = ["-kz", *extra, "-c4700"]
        wanted = run(path, *opts, "-t1")
        assert wanted.count(b"\n") == refs[0][1] + 1
        for threads, budget in ((8, "0.0001"), (16, "0.002"), (32, "0.15")):
            flags = [*opts, "-t", threads, "-C", budget]
            same(run(path, *flags), wanted, flags)
            dst = root / "ordered.tsv.gz"
            assert not run(path, *flags, "-Z", "-T4", "-o", dst)
            same(gzip.decompress(dst.read_bytes()), wanted, flags)
    # Each complete job produces over 2 MiB. Exercise the wait for
    # earlier output, permit reuse and cancellation of parked workers.
    width = 18000
    refs = (("ref" * 24, 36 * width + 3),)
    blank = write(root / "ahead.bam", [], refs)
    result = root / "ahead.tsv"
    def digest(encoded):
        h = hashlib.sha256()
        with (gzip.open if encoded else open)(result, "rb") as source:
            while block := source.read(1 << 20):
                h.update(block)
        return h.digest()
    for threads, extra in [(1, []), (16, ["-m"]), (32, []), (32, ["-m", "-Z", "-T4"])]:
        run(blank, "-k", "-c", width, "-t", threads, "-o", result, *extra, timeout=60)
        if threads == 1:
            assert result.stat().st_size > 36 * (2 << 20)
            expected_hash = digest(False)
        else:
            assert digest("-Z" in extra) == expected_hash
    late = write(root / "blocked.bam", [record("exceeds", 0, 6 * width + 1, "G")], refs)
    result.write_bytes(b"previous")
    before = set(root.iterdir())
    for extra in ([], ["-m", "-Z", "-T4"]):
        run(late, "-k", "-t32", "-c", width, "--max-region-bytes", 1, "-o", result,
            *extra, ok=False, timeout=60)
        assert result.read_bytes() == b"previous" and set(root.iterdir()) == before
    print("Ordered base counts and cancellation passed at 1, 8, 16 and 32 threads")


def check_failures(root):
    path = root / "base-217.bam"
    for args in [
        ["-Q256"], ["-D-1"], ["-D4294967296"], ["--ref-cache-size", 1048577],
        ["--mate-resolution-strategy", "FirstInPair"], ["--mate-resolution-strategy", "neither"],
        ["--max-region-bytes", 0], ["--max-region-bytes", 4294967296],
        ["-x"], ["-n"], ["--no-header"], ["--bed-format"], ["-o", path],
    ]:
        run(path, *args, ok=False)
    no_sites = root / "absent.bed"
    no_sites.write_bytes(b"")
    for threads in (1, 8):
        run(path, "-t", threads, "-r", root / "no.fa", "-b", no_sites, ok=False)
    out = root / "existing.tsv"
    out.write_bytes(b"keep")
    ref = fasta(root, ["A" * 103, "C" * 14, "T" * 60], False)
    before = set(root.iterdir())
    for threads in (1, 6):
        for flags in ([], ["-Z", "-T2"]):
            run(path, "-k", "-r", ref, "-t", threads, "-c7", "-o", out, *flags, ok=False)
            assert out.read_bytes() == b"keep" and set(root.iterdir()) == before
    blank = write(root / "blank.bam", [], REFS)
    assert run(blank) == b""
    same(run(blank, "-k"), expected([], zeros=True), "uncovered positions")
    special = write(root / "special.bam", [record("unmapped", 0, 0, "CC", flags=4),
                    record("missing", 0, 4, "", "2M"), record("clip", 0, 6, "AC", "2S")], REFS)
    missing = [Read("missing", 0, 4, "NN", "2M", [255, 255])]
    same(run(special), expected(missing), "missing sequence")
    quoted = write(root / "quoted.bam", [record("q", 0, 0, "A")], (('a"b', 1),))
    assert run(quoted).splitlines()[1].startswith(b'"a""b"\t1\t1\t1\t')
    print("Bad options, missing sequence, empty input, quoted names and late reference errors passed")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--compare", action="append", type=Path, default=[])
    parser.add_argument("--compare-bgzf", action="append", type=Path, default=[],
                        help="also compare compressed references and zero cache on a supporting executable")
    args = parser.parse_args()
    with tempfile.TemporaryDirectory(prefix="bloodverse-base-") as tmp:
        root = Path(tmp)
        check_columns(root, args.compare)
        check_mates(root, args.compare)
        check_mixed_ties(root)
        check_components(root, args.compare)
        check_pair_masks(root, args.compare)
        check_limits(root, args.compare)
        check_admission_changes(root, args.compare)
        check_reference(root, args.compare, args.compare_bgzf)
        check_batches(root, args.compare)
        check_output_queues(root)
        check_failures(root)


if __name__ == "__main__":
    main()
