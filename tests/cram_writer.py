"""Exercise CRAM output, independent framing, record order and failure paths."""

import gzip
from io import BytesIO
import os
from pathlib import Path
from struct import unpack
import subprocess
import tempfile
import zlib

from transcode import HEADER, SIMPLE, ROW, TAGS, transcode

ROOT = Path(__file__).resolve().parents[1]
EXAMPLE = Path(os.environ.get("BLOODVERSE_CRAM", ROOT / "target/cram"))
EOF = bytes.fromhex("0f000000ffffffff0fe0454f4600000000010005bdd94f0001000606010001000100ee63014b")
ABSENT = b"missing\t0\tq\t16\t30\t4M2D2I5M\t*\t0\t0\t*\t*\n"
UNMAPPED = b"free\t4\t*\t0\t0\t*\t*\t0\t0\tACNG\t*\n"
RICH = HEADER + ROW + TAGS.split(b"\tD0:")[0] + b"\n" + ABSENT + UNMAPPED
NORMAL = RICH.replace(b"2=1X", b"3M")


def encode(data, *options, source="sam", ok=True):
    stdin = data if isinstance(data, bytes) else None
    path = "-" if stdin is not None else data
    args = [EXAMPLE, "--from-" + source, path, *map(str, options)]
    p = subprocess.run(args, input=stdin, capture_output=True, timeout=30)
    assert p.returncode == (0 if ok else 1), (args, p.returncode, p.stderr[:400])
    if not ok:
        assert p.stderr and not p.stdout.endswith(EOF)
    return p.stdout


def number(src, wide=False):
    first = src.read(1)[0]
    extra = 8 - (first ^ 255).bit_length()
    if extra >= 4 and not wide:
        return ((first & 15) << 28) | (int.from_bytes(src.read(3), "big") << 4) | (src.read(1)[0] & 15)
    high = 0 if extra >= 7 else first & ((128 >> extra) - 1)
    return (high << (8 * extra)) | int.from_bytes(src.read(extra), "big")


def check_frames(raw, minor, level):
    """Independently parse CRAM container lengths, checksums and external blocks."""
    src = BytesIO(raw)
    assert src.read(26) == b"CRAM\x03" + bytes([minor]) + bytes(20)
    assert raw.endswith(EOF)
    sizes = []
    methods = set()
    counter = 0
    while src.tell() < len(raw) - len(EOF):
        begin = src.tell()
        length, = unpack("<I", src.read(4))
        tid, start, span, count = [number(src) for _ in range(4)]
        assert number(src, True) == counter
        bases = number(src, True)
        blocks = number(src)
        marks = [number(src) for _ in range(number(src))]
        assert zlib.crc32(raw[begin:src.tell()]) == unpack("<I", src.read(4))[0]
        body = src.tell()
        assert start == span == 0
        if begin == 26:
            assert tid == 0xffffffff and bases == count == 0 and not marks and blocks == 1
        else:
            assert tid == 0xfffffffe and count and len(marks) == 1
            counter += count
            sizes.append(count)
        ids = set()
        for index in range(blocks):
            at = src.tell()
            method, kind = src.read(2)
            methods.add(method)
            key, encoded, decoded = [number(src) for _ in range(3)]
            data = src.read(encoded)
            assert zlib.crc32(raw[at:src.tell()]) == unpack("<I", src.read(4))[0]
            if method:
                assert method == 1 and level and encoded < decoded
                data = gzip.decompress(data)
            assert len(data) == decoded
            if begin == 26:
                assert kind == key == 0 and unpack("<I", data[:4])[0] == len(data) - 4
            elif index == 0:
                assert kind == 1 and key == 0
            elif index == 1:
                assert kind == 2 and key == 0 and at - body == marks[0]
            elif index == 2:
                assert kind == 5 and key == 0
            else:
                assert kind == 4 and key > 0 and key not in ids
                ids.add(key)
        assert src.tell() == body + length
    assert src.read() == EOF
    return sizes, methods


def decode(raw, root):
    path = root / "round.cram"
    path.write_bytes(raw)
    return subprocess.check_output([EXAMPLE, path, "-"], timeout=15)


def check(root):
    for text in (b"", HEADER, UNMAPPED, HEADER + SIMPLE + b"\n", RICH):
        raw = encode(text)
        assert raw == encode(transcode("sam", "bam", text), source="bam")
        assert decode(raw, root) == (NORMAL if text == RICH else text)
    lines = (SIMPLE + b"\n") * 91
    text = HEADER + lines
    source = root / "sample.sam"
    source.write_bytes(text)
    for minor in (0, 1):
        for level in (0, 1, 2, 6, 9):
            raw = encode(source, level, minor, 40)
            sizes, methods = check_frames(raw, minor, level)
            assert sizes == [40, 40, 11] and methods == ({0, 1} if level else {0})
            assert decode(raw, root) == text
    assert encode(text, 0, 1, 1) == encode(transcode("sam", "bam", text), 0, 1, 1, source="bam")
    long = HEADER + b"a\t0\tq\t3\t3\t" + b"1M1I" * 32769 + b"\t*\t0\t0\t" + b"A" * 65538 + b"\t*\tZZ:i:-9\n"
    assert decode(encode(long), root) == long
    for options in ((10,), (-1,), (1, 2), (0, 0, 0), (0, 1, 2**32), ("x",), (2, 1, 1, 1)):
        encode(text, *options, ok=False)
    for bad in (SIMPLE + b"\tcF:i:1", SIMPLE + b"\tDX:d:1.5", SIMPLE.replace(b"1M", b"*"),
                SIMPLE.replace(b"1M", b"0M"), b"bad", b"r\t4\t*\t0\t1\t*\t*\t0\t0\tN\t*",
                b"x\t4\tq\t3\t0\t1M\t*\t0\t0\tC\t*", b"b\t0\tq\t1\t3\t1M\t=\t1\t0\tN\t*",
                b"y\t0\tq\t1\t1\t268435455M\t*\t0\t0\t*\t*", b"x\t0\tq\t2147483648\t1\t1M\t*\t0\t0\tN\t*"):
        encode(text + bad + b"\n", 0, 0, 1, ok=False)
    encode(b"invalid", source="bam", ok=False)
    if Path("/dev/full").exists():
        with open("/dev/full", "wb") as out:
            p = subprocess.run([EXAMPLE, "--from-sam", "-"], input=text, stdout=out,
                               stderr=subprocess.PIPE, timeout=10)
            assert p.returncode == 1 and p.stderr
    print("CRAM 3.0/3.1 writer framing, CRCs, gzip, SAM, BAM, long CIGAR and error cases passed")


if __name__ == "__main__":
    with tempfile.TemporaryDirectory(prefix="bloodverse-cram-writer-") as td:
        check(Path(td))
