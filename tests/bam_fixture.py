"""Encode small BAM files and intentionally coarse BAI or CSI indexes with struct and zlib."""

import re
from struct import pack, unpack_from

from bgzf_fixture import END, encode, member

ALPHABET = "=ACMGRSVTWYHKDBN"
OPS = "MIDNSHP=X"
REFERENCES = (("chr1", 42), ("empty", 12), ("chr2", 17))


def record(name, tid, start, bases, cigar=None, *, qual=None, flags=0, mapq=60,
           mate=(-1, -1, 0), aux=b""):
    name = name.encode() + b"\0"
    if cigar is None:
        cigar = f"{len(bases)}M" if bases else ""
    words = [int(n) << 4 | OPS.index(op) for n, op in re.findall(r"(\d+)([MIDNSHP=X])", cigar)]
    codes = [ALPHABET.index(b) for b in bases] + [0]
    seq = bytes(a << 4 | b for a, b in zip(codes[::2], codes[1::2]))
    qualities = bytes(qual if qual is not None else [30] * len(bases))
    assert len(qualities) == len(bases)
    body = (pack("<iiBBHHHIiii", tid, start, len(name), mapq, 0, len(words), flags,
                 len(bases), *mate) + name + pack(f"<{len(words)}I", *words) + seq + qualities + aux)
    return pack("<I", len(body)) + body


def sample():
    return [
        record("first", 0, 0, "A=NTG", "1S2M1I1D1=", qual=[0, 1, 2, 3, 4], aux=b"ZZZtest\0"),
        record("next", 0, 4, "CAG", "1M7N2X", flags=16, mapq=5),
        record("last", 2, 9, "MA", flags=256, qual=[255, 255]),
        record("unplaced", -1, -1, "", flags=4, mapq=0),
    ]


def bam(records, refs=REFERENCES, *, csi=False, block_size=65280):
    text = "@HD\tVN:1.6\tSO:coordinate\n" + "".join(f"@SQ\tSN:{name}\tLN:{n}\n" for name, n in refs)
    header = (b"BAM\1" + pack("<I", len(text)) + text.encode() + pack("<I", len(refs))
              + b"".join(pack("<I", len(name) + 1) + name.encode() + b"\0" + pack("<I", n)
                         for name, n in refs))
    raw = header + b"".join(records)
    compressed = bytearray()
    offsets = []
    for i in range(0, len(raw), block_size):
        offsets.append(len(compressed))
        compressed.extend(member(raw[i:i + block_size]))
    def virtual(at):
        if at == len(raw):
            return len(compressed) << 16
        return offsets[at // block_size] << 16 | at % block_size

    # Each root bin spans one reference. Include duplicate chunks to
    # verify that the reader filters hits and never reports a record twice.
    bounds = {}
    at = len(header)
    for body in records:
        tid, = unpack_from("<i", body, 4)
        first = bounds.get(tid, (virtual(at), 0))[0]
        at += len(body)
        bounds[tid] = first, virtual(at)
    payload = b"CSI\1" + pack("<III", 14, 5, 0) if csi else b"BAI\1"
    payload += pack("<I", len(refs))
    for i, (_, length) in enumerate(refs):
        if i not in bounds:
            payload += pack("<I", 0) if csi else pack("<II", 0, 0)
            continue
        first, last = bounds[i]
        payload += (pack("<II", 1, 0) + (pack("<Q", first) if csi else b"")
                    + pack("<IQQQQ", 2, first, last, first, last))
        if not csi:
            windows = (length + 16383) // 16384
            payload += pack("<I", windows) + pack("<Q", first) * windows
    compressed.extend(END)
    return bytes(compressed), encode(payload) if csi else payload


def write(path, records, refs=REFERENCES, *, csi=False, **kwargs):
    data, index = bam(records, refs, csi=csi, **kwargs)
    path.write_bytes(data)
    path.with_suffix(".bam.csi" if csi else ".bam.bai").write_bytes(index)
    return path
