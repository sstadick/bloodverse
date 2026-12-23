"""Compare Blood CRAM 3 readers and both Perbase depth commands with HTSlib."""

import argparse
import gzip
import itertools
import os
from pathlib import Path
import random
import subprocess
import tempfile

import pysam

from depth_common import run, same

ROOT = Path(__file__).resolve().parents[1]
EXAMPLE = Path(os.environ.get("BLOODVERSE_CRAM", ROOT / "target/cram"))
FIELDS = ("query_name flag reference_id reference_start mapping_quality cigarstring "
          "next_reference_id next_reference_start template_length query_sequence query_qualities").split()


def generate(root):
    """Write a deterministic sorted BAM with interleaved mates, tags and varied CIGARs."""
    rng = random.Random(817)
    reference = root / "reads.fa"
    bam = root / "reads.bam"
    bases = {name: "".join(rng.choices("ACGT", k=n)) for name, n in
             [("a", 4096), ("empty", 137), ("b", 2759), ("c", 501)]}
    with reference.open("w") as out:
        for name, seq in bases.items():
            print(">" + name, file=out)
            for i in range(0, len(seq), 63):
                print(seq[i:i + 63], file=out)
    pysam.faidx(str(reference))
    header = {"HD": {"VN": "1.6", "SO": "coordinate"},
              "SQ": [{"SN": k, "LN": len(v)} for k, v in bases.items()],
              "RG": [{"ID": "one", "SM": "red"}, {"ID": "two", "SM": "blue"}]}
    shapes = ("41M", "1H5S7M2I4M2D6M2S", "5M14N6M", "4M1P9M", "2M1I3M", "7M2D9M")
    with pysam.AlignmentFile(bam, "wb", header=header) as out:
        for tid, (name, ref) in enumerate(bases.items()):
            if name == "empty":
                continue
            rows = []
            for i, pos in enumerate(range(0, len(ref) - 83, 11)):
                row = pysam.AlignedSegment(out.header)
                row.query_name = f"read:{tid}:0:{i:05}"
                row.reference_id = tid
                row.reference_start = pos
                row.mapping_quality = rng.randrange(62)
                row.flag = (0, 0, 16, 256, 512, 1024, 2048)[i % 7]
                row.cigarstring = shapes[i % len(shapes)]
                length = row.infer_query_length()
                row.query_sequence = (ref[pos:pos + length] if i % 3 == 0
                                      else "".join(rng.choices("ACGTN", k=length)))
                if i % 8:
                    row.query_qualities = [rng.randrange(45) for _ in range(length)]
                row.set_tag("RG", ("one", "two")[i % 2])
                row.set_tag("AS", -i)
                row.set_tag("ZR", "note " + str(i))
                if i % 3:
                    row.set_tag("XB", [0, 67, 519])
                    row.set_tag("XD", 12.5)
                    row.set_tag("XA", "y", "A")
                rows.append(row)
                if i % 7:
                    continue
                for k in (0, 1):
                    pair = pysam.AlignedSegment(out.header)
                    pair.query_name = f"pair:{tid}:{i:05}"
                    pair.flag = (99, 147)[k]
                    pair.reference_id = pair.next_reference_id = tid
                    pair.reference_start = pos + 18 * k
                    pair.next_reference_start = pos + 18 * (1 - k)
                    pair.template_length = (60, -60)[k]
                    pair.mapping_quality = 60
                    pair.cigarstring = "42M"
                    pair.query_sequence = ref[pair.reference_start:pair.reference_start + 42]
                    # The second mate has higher quality and disagrees on
                    # an overlapping base. Dropped quality scores change
                    # the winning allele even when the filter is off.
                    if k:
                        seq = pair.query_sequence
                        pair.query_sequence = ("A" if seq[0] != "A" else "C") + seq[1:]
                    pair.query_qualities = [27 + k] * 42
                    rows.append(pair)
            for row in sorted(rows, key=lambda r: r.reference_start):
                out.write(row)
        for i in range(3):
            row = pysam.AlignedSegment(out.header)
            row.query_name = f"unplaced-{i}"
            row.flag = 4
            row.query_sequence = "AGNT" if i else None
            out.write(row)
    pysam.index(str(bam))
    return bam, reference


def encode(bam, ref, name, options):
    path = bam.with_name(name + ".cram")
    args = [arg for value in options for arg in ("--output-fmt-option", value)]
    pysam.view("--no-PG", "-C", "-T", str(ref), *args, "-o", str(path), str(bam), catch_stdout=False)
    pysam.index(str(path))
    return path


def queries(f):
    rng = random.Random(449)
    requests = []
    for name, length in list(zip(f.references, f.lengths))[:12]:
        if length == 0:
            continue
        requests += [(name, 0, length), (name, 0, 0), (name, length - 1, length)]
        for _ in range(6):
            start = rng.randrange(length)
            requests.append((name, start, min(length, start + rng.randrange(1, 177))))
    rng.shuffle(requests)
    return requests + requests[:3]


def read(path, ref, requests, output, error=None):
    argv = [EXAMPLE, path, ref or "-", *(str(x) for q in requests for x in q)]
    with output.open("wb") as out:
        proc = subprocess.run(argv, stdout=out, stderr=subprocess.PIPE, timeout=60)
    expected = 1 if error else 0
    assert proc.returncode == expected, (path.name, proc.returncode, proc.stderr[:400])
    if error:
        assert error in proc.stderr, (path.name, error, proc.stderr[:400])


def compare(path, ref, root, self_contained=False):
    tmp = root / "result.sam"
    n = 0
    with pysam.AlignmentFile(path, "rc", reference_filename=str(ref.resolve()), check_sq=False) as src:
        requests = queries(src)
        for regions in ([], requests):
            if regions is requests and not requests:
                continue
            read(path, None if self_contained else ref, regions, tmp)
            expected = (itertools.chain.from_iterable(src.fetch(*q) for q in regions)
                        if regions else iter(src))
            with pysam.AlignmentFile(tmp, "r", check_sq=False) as found:
                assert src.references == found.references and src.lengths == found.lengths
                for a, b in itertools.zip_longest(expected, found):
                    n += 1
                    assert a is not None and b is not None, (path.name, n, "count mismatch")
                    for key in FIELDS:
                        x, y = getattr(a, key), getattr(b, key)
                        assert x == y, (path.name, n, a.query_name, key, str(x)[:110], str(y)[:110])
                    assert sorted(a.get_tags()) == sorted(b.get_tags()), (path.name, n, a.get_tags(), b.get_tags())
    print(f"{path.name} matched all fields and tags on {n:,} records across a scan and {len(requests)} queries",
          flush=True)


def build_index(path, error=None):
    ret = subprocess.run([EXAMPLE, "--crai", path], capture_output=True, timeout=30)
    assert ret.returncode == int(error is not None) and not ret.stdout, (path.name, ret.returncode, ret.stderr)
    if error is not None:
        assert error in ret.stderr, ret.stderr
    return Path(str(path) + ".crai")


def reindex(path, ref, root, self_contained):
    """Test a Blood index against the HTSlib one before swapping in the new file."""
    index = Path(str(path) + ".crai")
    original = gzip.decompress(index.read_bytes())
    with pysam.AlignmentFile(path, "rc", reference_filename=str(ref)) as src:
        requests = queries(src)
        expected = [[r.to_string() for r in src.fetch(*q)] for q in requests]
    tmp = root / "before.sam"
    read(path, None if self_contained else ref, requests, tmp)
    before = tmp.read_bytes()
    index.chmod(0o640)
    build_index(path)
    assert index.stat().st_mode & 0o777 == 0o640
    actual = gzip.decompress(index.read_bytes())
    # HTSlib uses either 0 or 1 for the unplaced span. Compare placed rows
    # in full and retain unplaced locations, including multi-reference slices.
    def normalized(raw):
        for line in raw.splitlines():
            fields = list(map(int, line.split(b"\t")))
            assert len(fields) == 6
            if fields[0] == -1:
                assert fields[1] == 0 and fields[2] in (0, 1)
                fields[2] = 0
            yield fields
    assert list(normalized(original)) == list(normalized(actual)), (path.name, original[:180], actual[:180])
    with pysam.AlignmentFile(path, "rc", reference_filename=str(ref)) as src:
        for q, rows in zip(requests, expected):
            assert [r.to_string() for r in src.fetch(*q)] == rows, (path.name, q)
    read(path, None if self_contained else ref, requests, tmp)
    same(tmp.read_bytes(), before, [path.name, "Blood CRAI"])


def depth(path, bam, ref, self_contained, peers):
    tests = [
        ("only-depth", ["-t", 1]),
        ("only-depth", ["-t", 3, "-c", 113, "-n", "-k", "-m", "-q", 12]),
        ("only-depth", ["-t", 3, "-x", "-z"]),
        ("base-depth", ["-t", 1, "-q", 10, "-Q", 15]),
        ("base-depth", ["-t", 3, "-c", 177, "-k", "-m"]),
        ("base-depth", ["-t", 1]),
        ("base-depth", ["-t", 4, "-m", "-Q", 28]),
        ("base-depth", ["-t", 4, "-m", "--mate-resolution-strategy", "IUPAC"]),
        ("base-depth", ["-t", 4, "-m", "--mate-resolution-strategy", "BaseQualMapQualFirstInPair"]),
        ("base-depth", ["-t", 4, "-m", "--mate-resolution-strategy", "MapQualBaseQualN"]),
    ]
    by_mode = {}
    for command, args in tests:
        common = args if self_contained else [*args, "-r", ref]
        wanted = run(bam, *common, command=command)
        if "--mate-resolution-strategy" in args:
            by_mode[args[-1]] = wanted
        same(run(path, *common, command=command), wanted, [command, path.name, *common])
        for engine in peers:
            same(run(path, *common, command=command, exe=engine), wanted, [command, engine, path.name, *common])
    assert by_mode["IUPAC"] != by_mode["BaseQualMapQualFirstInPair"]
    assert by_mode["MapQualBaseQualN"] == by_mode["BaseQualMapQualFirstInPair"]
    return len(tests)


def index_edges(bam, root):
    """Empty input is valid. Decreasing positions fail across slice boundaries."""
    with pysam.AlignmentFile(bam) as source:
        left = next(source)
        right = next(row for row in source if row.reference_start > left.reference_start)
        for label, rows in (("empty", []), ("unsorted", [right, left])):
            path = root / f"{label}.cram"
            with pysam.AlignmentFile(path, "wc", template=source, format_options=[
                    b"no_ref=1", b"seqs_per_slice=1", b"multi_seq_per_slice=0"]) as out:
                for row in rows:
                    out.write(row)
            if rows:
                index = Path(str(path) + ".crai")
                index.write_bytes(b"saved")
                build_index(path, b"unsorted")
                assert index.read_bytes() == b"saved"
            else:
                index = build_index(path)
                assert gzip.decompress(index.read_bytes()) == b""


def failures(path, ref, root):
    tmp = root / "result.sam"
    query = [("a", 0, 4096)]
    index = Path(str(path) + ".crai")
    plain = gzip.decompress(index.read_bytes())
    data = path.read_bytes()
    dest = root / "existing.tsv"
    dest.write_bytes(b"saved\n")
    read(path, None, [], tmp, b"reference")
    read(path, ref, [("a", 0, 4097)], tmp, b"invalid query")
    for thread in (1, 4):
        run(path, "-t", thread, "-o", dest, ok=False)
        assert dest.read_bytes() == b"saved\n"
    wrong = root / "wrong.fa"
    wrong.write_bytes(ref.read_bytes().replace(b"AC", b"TT"))
    pysam.faidx(str(wrong))
    read(path, wrong, [], tmp, b"reference")
    for sidecar in (index, Path(str(ref) + ".fai")):
        alias = root / "other"
        alias.hardlink_to(sidecar)
        run(path, "-r", ref, "-o", alias, ok=False)
        run(path, "-r", ref, "-o", sidecar, ok=False)
        alias.unlink()
    index.unlink()
    read(path, ref, query, tmp, b"CRAI")
    run(path, "-r", ref, ok=False)
    short = path.with_suffix(".crai")
    short.write_bytes(plain)
    read(path, ref, query, tmp)
    expected = tmp.read_bytes()
    for raw in (plain + plain, gzip.compress(plain[:9]) + gzip.compress(plain[9:])):
        short.write_bytes(raw)
        read(path, ref, query, tmp)
        same(tmp.read_bytes(), expected, ["repeated slices or concatenated gzip"])
    for malformed in (plain.rstrip() + b"\textra\n", b"0\t1\t1\t26\t1\t1\n",
                      b"1\t0\t1\t1\t0\t0\n", gzip.compress(plain)[:-2]):
        short.write_bytes(malformed)
        read(path, ref, query, tmp, b"CRA")
    short.write_bytes(plain)
    bad = root / "corrupt.cram"
    Path(str(bad) + ".crai").write_bytes(plain)
    for length in (0, 10, 26, len(data) - 1):
        bad.write_bytes(data[:length])
        read(bad, ref, [], tmp, b"truncated")
    bad.write_bytes(data[:4] + b"\x02" + data[5:])
    read(bad, ref, [], tmp, b"unsupported")
    # Corrupt the CRC of the last data slice containing placed records.
    locations = sorted({int(line.split(b"\t")[3]) for line in plain.splitlines()})
    assert len(locations) > 2
    offset = locations[-1] - 1
    bad.write_bytes(data[:offset] + bytes([data[offset] ^ 1]) + data[offset + 1:])
    read(bad, ref, [], tmp, b"checksum")
    bad_index = Path(str(bad) + ".crai")
    build_index(bad, b"checksum")
    assert bad_index.read_bytes() == plain
    bad_index.unlink()
    bad_index.symlink_to(bad)
    build_index(bad, b"Invalid")
    assert bad_index.is_symlink()
    bad_index.unlink()
    bad_index.hardlink_to(bad)
    build_index(bad, b"Invalid")
    assert bad_index.samefile(bad)
    for thread in (1, 3):
        before = set(root.iterdir())
        run(bad, "-t", thread, "-r", ref, "-o", dest, "-Z", command="base-depth", ok=False)
        assert dest.read_bytes() == b"saved\n" and set(root.iterdir()) == before
    print("Reference, index, checksum, truncation and atomic output checks passed")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--compare", action="append", type=Path, default=[], help="another Perbase executable")
    parser.add_argument("--fixture", action="append", type=Path, nargs=2, default=[], metavar=("CRAM", "FASTA"))
    args = parser.parse_args()
    with tempfile.TemporaryDirectory(prefix="bloodverse-cram-") as tmp:
        root = Path(tmp)
        bam, ref = generate(root)
        options = {
            "v30": ["version=3.0"],
            "v31": ["version=3.1"],
            "slices": ["version=3.1", "seqs_per_slice=13", "slices_per_container=3", "multi_seq_per_slice=0"],
            "multi": ["version=3.1", "multi_seq_per_slice=1"],
            "lossy": ["version=3.1", "lossy_names=1"],
            "no_ref": ["version=3.1", "no_ref=1"],
            "embedded": ["version=3.1", "embed_ref=2", "multi_seq_per_slice=0"],
        }
        checks = 0
        for name, opts in options.items():
            path = encode(bam, ref, name, opts)
            internal = name in ("no_ref", "embedded")
            compare(path, ref, root, internal)
            reindex(path, ref, root, internal)
            checks += depth(path, bam, ref, internal, args.compare)
        print("7 Blood CRAIs matched HTSlib and all indexed queries in both readers")
        print(f"{checks} depth checks matched equivalent BAM output")
        index_edges(bam, root)
        failures(root / "slices.cram", ref, root)
        for path, fasta in args.fixture:
            compare(path, fasta, root)


if __name__ == "__main__":
    main()
