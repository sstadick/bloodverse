"""Exercise optional CRAM methods and a process without decoder entry points."""

import argparse
import bz2
import lzma
import os
from pathlib import Path
import random
import struct
import subprocess
import sys
import tempfile


def frame(method, payload, length):
    return struct.pack("<BII", method, len(payload), length) + payload


def uint7(n):
    result = [n & 127]
    while n >= 128:
        n >>= 7
        result.append(128 | (n & 127))
    return bytes(reversed(result))


def run(program, data, expected=b"", error=b"", env=None):
    p = subprocess.run([program], input=data, capture_output=True, env=env, timeout=20)
    if (p.returncode, p.stdout, p.stderr.strip()) != (int(bool(error)), expected, error):
        raise AssertionError((data[:16], p.returncode, p.stdout[:32], p.stderr[:1000]))


def check(program):
    rng = random.Random(1337)
    packets, answers = [], []
    methods = {2: bz2.compress, 3: lzma.compress, 6: lambda x: b"\4" + uint7(len(x)) + bz2.compress(x)}
    for size in [0, 1, 7, 127, 128, 4097, 65535]:
        raw = rng.randbytes(size)
        for method, compress in methods.items():
            data = compress(raw)
            packets.append(frame(method, data, size))
            answers.append(raw)
    run(program, b"".join(packets), b"".join(answers))
    for method, compress in methods.items():
        data = compress(b"payload")
        for packet in (frame(method, data[:-5], 7), frame(method, data, 8), frame(method, data, 6)):
            run(program, packet, error=b"malformed")
        run(program, frame(method, data, 1 << 28), error=b"limit")
    print(f"{len(packets)} optional codec frames matched Python, size and truncation checks passed")

    if not sys.platform.startswith("linux"):
        return
    # Simulate a loader finding libraries without the requested entry points.
    with tempfile.TemporaryDirectory(prefix="bloodverse-codec-") as tmp:
        lib = Path(tmp) / "libbz2.so.1.0"
        subprocess.run(["cc", "-shared", "-fPIC", "-x", "c", "-", "-o", lib],
                       input=b"void placeholder(void) {}\n", check=True)
        (Path(tmp) / "liblzma.so.5").symlink_to(lib)
        env = dict(os.environ, LD_LIBRARY_PATH=tmp)
        for method, compress in methods.items():
            run(program, frame(method, compress(b"x"), 1), error=b"unsupported method", env=env)
        run(program, frame(5, b"\x20\x04data", 4), b"data", env=env)
    print("Missing system codec symbols report Unsupported, built-in methods still work")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--program", type=Path, default=Path("target/codec"))
    check(parser.parse_args().program)
