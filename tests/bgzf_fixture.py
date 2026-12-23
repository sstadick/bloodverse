"""Build independent BGZF fixtures with Python zlib."""

import struct
import zlib

END = bytes.fromhex("1f8b08040000000000ff0600424302001b0003000000000000000000")
PREFIX = bytes.fromhex("1f8b08040000000000ff")


def member(data, level=2, extra=b""):
    codec = zlib.compressobj(level, wbits=-15)
    body = codec.compress(data) + codec.flush()
    size = len(extra) + 18 + len(body) + 8
    if size > 65536 or len(data) > 65536:
        raise ValueError("block too long")
    return (
        PREFIX + struct.pack("<H", 6 + len(extra)) + extra + b"BC\x02\x00"
        + struct.pack("<H", size - 1) + body + struct.pack("<II", zlib.crc32(data), len(data))
    )


def encode(data):
    return b"".join(member(data[i:i + 65280]) for i in range(0, len(data), 65280)) + END
