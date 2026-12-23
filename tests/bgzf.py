"""Exercise Blood's BGZF encoder and decoder against zlib and optional Perbase binaries."""

import argparse
import gzip
import struct
import tempfile
import zlib
from pathlib import Path

from bgzf_fixture import END, PREFIX, encode, member
from merge import BIN, HEADER, generated, invoke


def check_blocks(data, expected):
    assert data.endswith(END)
    assert gzip.decompress(data) == expected
    pos, parts = 0, []
    while pos < len(data):
        assert data[pos:pos + 4] == PREFIX[:4]
        assert data[pos + 10:pos + 16] == b"\x06\x00BC\x02\x00"
        size = struct.unpack_from("<H", data, pos + 16)[0] + 1
        assert 28 <= size <= 65536 and pos + size <= len(data)
        block = data[pos:pos + size]
        codec = zlib.decompressobj(wbits=31)
        plain = codec.decompress(block)
        assert codec.eof and not codec.unused_data and len(plain) <= 65536
        assert struct.unpack("<II", block[-8:]) == (zlib.crc32(plain), len(plain))
        parts.append(plain)
        pos += size
    assert b"".join(parts) == expected


def in_place_change(data, i, value):
    return data[:i] + value + data[i + len(value):]


def check(directory, others):
    src = directory / "in.tsv.gz"
    dst = directory / "out.bgzf"
    raw, expected = generated()
    independent = encode(raw)
    src.write_bytes(independent)
    assert invoke(BIN, b"", src) == expected
    assert invoke(BIN, raw, "-o", dst) == b"" and dst.read_bytes() == expected
    for level in [0, 1, 2, 6, 9]:
        coded = invoke(BIN, b"", src, "-Z", "-L", str(level))
        check_blocks(coded, expected)
        assert invoke(BIN, raw, "--bgzip", f"--compression-level={level}", "-o", dst) == b""
        assert dst.read_bytes() == coded
        for threads in ["-T1", "--compression-threads=2", "-T4"]:
            assert invoke(BIN, raw, "-Z", f"-L{level}", threads) == coded
    for exe in others:
        assert invoke(exe, b"", dst) == expected
        reference = invoke(exe, raw, "-Z", "-T", "1")
        assert gzip.decompress(reference) == expected
        dst.write_bytes(reference)
        assert invoke(BIN, b"", dst) == expected
        dst.write_bytes(coded)
    check_blocks(invoke(BIN, HEADER, "-Z"), b"")

    # The BOM, quote pairs, CRLF and individual UTF-8 scalars may span members.
    line = '"a""b\tcafé"\t1\t2\t3\n'.encode()
    tiny = b"\xef\xbb\xbf" + HEADER + line
    each = b"".join(member(bytes([c]), extra=b"XY\x02\x00ab") + END for c in tiny)
    for suffix in [".gz", ".gzip", ".bgz", ".bgzf"]:
        small = directory / ("small" + suffix)
        small.write_bytes(each)
        assert invoke(BIN, b"", small) == HEADER + line
    huge = b"Z" * 65536
    src.write_bytes(member(HEADER) + member(huge) + member(b"\t1\t2\t3") + END)
    assert invoke(BIN, b"", src) == HEADER + huge + b"\t1\t2\t3\n"

    # Complete data blocks are readable without the recommended EOF marker.
    valid = member(HEADER + b"a\t0\t1\t1\n")
    src.write_bytes(valid)
    assert invoke(BIN, b"", src) == HEADER + b"a\t0\t1\t1\n"
    old = b"previous output\n"
    dst.write_bytes(old)
    invalid = [
        gzip.compress(HEADER), b"plain", valid[:12], valid[:17], valid[:-1],
        in_place_change(valid, 12, b"XX"), in_place_change(valid, 14, b"\x03"),
        in_place_change(valid, 16, b"\x03\x00"), in_place_change(valid, 18, b"\xff"),
        member(HEADER, extra=b"BC\x02\x00\xff\x00"),
        in_place_change(valid, len(valid) - 8, b"\x00" * 4),
        in_place_change(valid, len(valid) - 4, struct.pack("<I", 65537)),
        in_place_change(valid, len(valid) - 4, struct.pack("<I", 2)),
        independent + b"truncated",
    ]
    for data in invalid:
        src.write_bytes(data)
        before = set(directory.iterdir())
        invoke(BIN, b"", src, "-Z", "-o", dst, ok=False)
        assert dst.read_bytes() == old and set(directory.iterdir()) == before
    for flags in [
        ("-L", "10"), ("-L",), ("-L", "-1"), ("--compression-level=",),
        ("-L", "1", "-L", "2"), ("-T", "0"), ("-T", "X"), ("-T1", "-T2"),
        ("-T",), ("--compression-threads=18446744073709551616",),
    ]:
        invoke(BIN, b"", *flags, ok=False)
    print(f"BGZF verified with zlib and {len(others)} other Perbase binaries, {len(invalid)} malformed files rejected")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--compare", action="append", type=Path, default=[])
    args = parser.parse_args()
    with tempfile.TemporaryDirectory(prefix="bloodverse-bgzf-") as tmp:
        check(Path(tmp), args.compare)
