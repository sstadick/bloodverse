"""SAM and BAM round trips, BGZF boundaries and malformed alignments."""

import gzip
import os
from pathlib import Path
from struct import pack
import subprocess
import tempfile

from bam_fixture import bam, sample
from bgzf_fixture import END, encode, member

ROOT = Path(__file__).resolve().parents[1]
EXE = Path(os.environ.get("BLOODVERSE_TRANSCODE", ROOT / "target/transcode"))
HEADER = b"@HD\tVN:1.6\tSO:coordinate\n@SQ\tSN:q\tLN:5000000\n@SQ\tSN:e\tLN:2\n@CO\tnote\n"
SIMPLE = b"r\t0\tq\t1\t60\t1M\t*\t0\t0\tA\t!"
ROW = b"t:15\t99\tq\t13\t40\t2H1S2=1X3I2D1P7N9M\t=\t203\t-70000\t=ACMGRSVTWYHKDBN\t!#~?ABCD0123G7KZ"
TAGS = (b"\tZZ:Z:note here\tXX:A:?\tAB:H:03ABFF\tBC:i:4294967295\tAD:i:-2147483648"
        b"\tX0:i:0\tBA:B:c,-128,0,127\tBB:B:C,0,255\tBE:B:s,-32768,32767"
        b"\tBF:B:S,0,65535\tBG:B:i,-2147483648,2147483647\tBH:B:I,0,4294967295"
        b"\tBI:B:f,0.5,-1.25\tF0:f:3.125\tD0:d:0.0625")


def transcode(src, dst, data, workers=1, ok=True):
    stdin = data if isinstance(data, bytes) else None
    path = "-" if stdin is not None else data
    result = subprocess.run([EXE, src, dst, path, str(workers)], input=stdin, capture_output=True, timeout=20)
    if result.returncode != (0 if ok else 1) or (not ok and not result.stderr):
        raise AssertionError((src, dst, len(stdin or b""), result.returncode, result.stderr[:600]))
    return result.stdout


def check():
    text = HEADER + ROW + TAGS + b"\n" + b"end\t4\t*\t0\t0\t*\t*\t0\t0\tN\t*\n"
    expected = transcode("sam", "bam", text)
    assert expected.endswith(END) and gzip.decompress(expected).startswith(b"BAM\1")
    assert transcode("bam", "sam", expected) == text
    assert transcode("sam", "sam", text) == text
    for raw in (text, text.replace(b"\n", b"\r\n").rstrip(b"\r\n"), text.rstrip(b"\n")):
        assert transcode("sam", "bam", raw) == expected
        blocked = b"".join(member(raw[i:i + 3]) for i in range(0, len(raw), 3)) + END
        assert transcode("sam", "bam", blocked) == expected
    assert transcode("sam", "sam", b"") == b""
    assert transcode("sam", "sam", HEADER) == HEADER
    unmapped = b"free\t4\t*\t0\t0\t*\t*\t0\t0\tNA\t*\n"
    assert transcode("sam", "sam", unmapped) == unmapped
    assert transcode("sam", "sam", unmapped.replace(b"NA", b".a")) == unmapped
    raw = bam(sample())[0]
    assert gzip.decompress(transcode("bam", "bam", raw)) == gzip.decompress(raw)
    # Missing textual dictionary, including NUL-padded headers.
    textless = b"BAM\1" + pack("<I", 3) + b"\0\0\0" + pack("<II", 1, 2) + b"x\0" + pack("<I", 91)
    assert transcode("bam", "sam", encode(textless)) == b"@SQ\tSN:x\tLN:91\n"
    placeholder = b"r\t0\tq\t1\t60\t3S3N\t*\t0\t0\tAAA\tIII"
    cg = placeholder + b"\tZZ:Z:abc\tCG:B:I,16,32\tNL:i:90"
    assert transcode("sam", "sam", HEADER + cg) == HEADER + placeholder.replace(b"3S3N", b"1M2M") + b"\tZZ:Z:abc\tNL:i:90\n"
    for n in (65535, 65536, 65537):
        text = HEADER + b"a\t0\tq\t3\t3\t" + b"1M" * n + b"\t*\t0\t0\t" + b"A" * n + b"\t*\tZZ:i:-9\n"
        raw = transcode("sam", "bam", text)
        assert (b"CGBI" in gzip.decompress(raw)) == (n > 65535)
        assert transcode("bam", "sam", raw) == text
        assert transcode("sam", "bam", encode(text), 4) == raw
    with tempfile.TemporaryDirectory(prefix="bloodverse-transcode-") as tmp:
        path = Path(tmp) / "stream.dat"
        data = HEADER + (ROW + TAGS + b"\n") * 6000
        path.write_bytes(encode(data))
        assert transcode("sam", "sam", path) == data
        raw = transcode("sam", "bam", data, 4)
        assert raw == transcode("sam", "bam", path)
        assert transcode("bam", "sam", raw) == data
    for case in (b"@SQ\tSN:r\tLN:0", b"@SQ\tSN:r\tLN:1\n@SQ\tSN:r\tLN:2", b"@CO\t\0",
                 gzip.compress(HEADER), encode(HEADER)[:24], b"", b"bad"):
        transcode("sam", "bam", case if case else HEADER + b"\n", ok=False)
    for tag in [b"AB:Z:\0", b"XA:H:ABC", b"XA:H:zz", b"xz:Q:q", b"AA:i:", b"AA:i:--2", b"AA:i:-+1",
                b"ZA:i:4294967296", b"ZA:i:-2147483649", b"ZZ:B:c,-129", b"ZZ:B:C,-0", b"ZZ:B:S,",
                b"AB:f:foo", b"AB:A:xx", b"XA:B:I,4294967296", b"BB:B:x", b"AF:A:", b"", b"5a:i:3"]:
        transcode("sam", "bam", HEADER + SIMPLE + b"\t" + tag, ok=False)
    for i, replacement in [(0, b"a" * 255), (1, b"-1"), (1, b"65536"), (1, b"03"), (2, b"unknown"), (3, b"2147483649"),
                          (4, b"256"), (5, b"2M"), (5, b"268435456H1M"), (5, b"1B"), (5, b"1M4"), (5, b"M"),
                          (8, b"2147483648"), (9, b"?"), (10, b"!!"), (10, b" ")]:
        fields = SIMPLE.split(b"\t")
        fields[i] = replacement
        transcode("sam", "bam", HEADER + b"\t".join(fields), ok=False)
    print("SAM and BAM round trips passed including BGZF, signed and floating tags, long CIGAR and malformed records")


if __name__ == "__main__":
    check()
