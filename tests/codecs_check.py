"""Check Blood entropy decoders against an independent HTSCodecs library."""

import argparse
import ctypes as c
from ctypes.util import find_library
from pathlib import Path
import random
import struct
import subprocess

ROOT = Path(__file__).resolve().parents[1]
FREE = c.CDLL(None).free
FREE.argtypes = [c.c_void_p]
FREE.restype = None


def compression(fn, payload, flags):
    fn.argtypes = [c.c_void_p, c.c_uint, c.POINTER(c.c_uint), c.c_int]
    fn.restype = c.c_void_p
    size = c.c_uint()
    data = c.create_string_buffer(payload)
    ptr = fn(data, len(payload), c.byref(size), flags)
    if not ptr:
        raise ValueError(f"HTSCodecs compression failed for {fn.__name__} / {flags}")
    try:
        return c.string_at(ptr, size.value)
    finally:
        FREE(ptr)


class FqzSlice(c.Structure):
    _fields_ = [("count", c.c_int), ("lengths", c.POINTER(c.c_uint32)), ("flags", c.POINTER(c.c_uint32))]


def quality_blocks(lib, program):
    fn = lib.fqz_compress
    fn.argtypes = [c.c_int, c.POINTER(FqzSlice), c.c_void_p, c.c_size_t, c.POINTER(c.c_size_t),
                   c.c_int, c.c_void_p]
    fn.restype = c.c_void_p
    rng = random.Random(2171)
    cases = []
    for varying in [False, True]:
        for palette in ([30], [2, 20, 37], range(50), [0, 1, 10, 33, 90, 255]):
            lengths = [rng.randint(1, 200) if varying else 150 for _ in range(512)]
            parts = [bytes(rng.choices(palette, k=n)) for n in lengths]
            if not varying:
                for i in range(1, len(lengths), 4):
                    parts[i] = parts[i - 1]
            payload = b"".join(parts)
            for strategy in range(4):
                flags = [rng.choice([0, 16, 128, 144]) for _ in lengths]
                vector = c.c_uint32 * len(lengths)
                source = FqzSlice(len(lengths), vector(*lengths), vector(*flags))
                size = c.c_size_t()
                buf = c.create_string_buffer(payload)
                ptr = fn(3, c.byref(source), buf, len(payload), c.byref(size), strategy, None)
                if not ptr:
                    raise ValueError("FQZ encoding failed")
                try:
                    zipped = c.string_at(ptr, size.value)
                finally:
                    FREE(ptr)
                cases.append((7, zipped, payload, f"{len(palette)} varying={varying} strategy={strategy}"))
    verify(program, cases)
    print(f"FQZComp matched {len(cases)} blocks with fixed and variable lengths")
    return cases


def name_blocks(lib, program):
    fn = lib.tok3_encode_names
    fn.argtypes = [c.c_void_p, c.c_int, c.c_int, c.c_int, c.POINTER(c.c_int), c.POINTER(c.c_int)]
    fn.restype = c.c_void_p
    names = []
    for i in range(5000):
        name = f"prefix-{i % 7}:{i // 10:07d}:{1000 + i}:{i % 499}-{i % 37:02d}/1"
        names.extend([name] * (1 + (i % 5 == 0)))
    payload = ("\n".join(names) + "\n").encode()
    cases = []
    for level in (1, 3, 5, 7, 9):
        for arithmetic in (0, 1):
            size, end = c.c_int(), c.c_int()
            source = c.create_string_buffer(payload)
            ptr = fn(source, len(payload), level, arithmetic, c.byref(size), c.byref(end))
            if not ptr:
                raise ValueError("Tok3 encoding failed")
            try:
                zipped = c.string_at(ptr, size.value)
            finally:
                FREE(ptr)
            assert end.value == len(payload)
            cases.append((8, zipped, payload.replace(b"\n", b"\0"), f"level={level} arith={arithmetic}"))
    verify(program, cases)
    print(f"Tok3 matched {len(cases)} blocks with {len(names)} names each")
    return cases


def corpus(directory, program):
    count = 0
    for method, subdir in enumerate(["dat/r4x8", "dat/r4x16", "dat/arith", "dat/fqzcomp", "names/tok3"], 4):
        tests = []
        for path in sorted((directory / subdir).glob("*")):
            plain = (path.parent.parent / path.stem).read_bytes()
            if method == 8:
                plain = plain.replace(b"\n", b"\0")
            elif path.stem.startswith("q"):
                plain = b"".join(line.split(b"\t", 1)[0] for line in plain.splitlines())
                if method == 7:
                    plain = bytes(x - 33 for x in plain)
            tests.append((method, path.read_bytes(), plain, path.name))
        if not tests:
            raise ValueError(f"no {subdir} fixtures")
        verify(program, tests)
        count += len(tests)
    print(f"Matched all {count} precompressed HTSCodecs corpus files")


def verify(program, cases):
    frames = bytearray()
    original = bytearray()
    for method, compressed, expected, label in cases:
        frames.extend(struct.pack("<BII", method, len(compressed), len(expected)))
        frames.extend(compressed)
        original.extend(expected)
    result = subprocess.run([program], input=frames, capture_output=True, timeout=30)
    if result.returncode == 0 and result.stdout == original:
        return
    for method, compressed, expected, label in cases:
        check(program, method, compressed, expected, label)
    raise AssertionError(f"cross-block error after {len(result.stdout)} bytes: {result.stderr[:500]}")


def check(program, method, compressed, expected, label):
    frame = struct.pack("<BII", method, len(compressed), len(expected)) + compressed
    result = subprocess.run([program], input=frame, capture_output=True, timeout=10)
    if result.returncode != 0 or result.stdout != expected:
        i = next((i for i, b in enumerate(result.stdout) if i >= len(expected) or b != expected[i]), None)
        raise AssertionError(f"method {method}, {label}, encoded {compressed[:30].hex()}, "
                             f"output {len(result.stdout)}/{len(expected)}, mismatch at {i}: {result.stderr[:500]}")
    return frame


def inputs():
    rng = random.Random(309)
    for n in (1, 7, 16, 37, 273, 4097, 65535):
        yield "constant", b"x" * n
        yield "binary", bytes(rng.choices([0, 255], weights=[9, 1], k=n))
        yield "periodic", (b"BANANA" * (n // 6 + 1))[:n]
        yield "ramp", (bytes(range(256)) * (n // 256 + 1))[:n]
        yield "mixed", bytes(rng.choices(range(30, 60), k=n))
        yield "high", rng.randbytes(n)


def test(lib, program, method, flags):
    encode = {4: lib.rans_compress, 5: lib.rans_compress_4x16, 6: lib.arith_compress}[method]
    cases = []
    for name, payload in inputs():
        for mode in flags:
            zipped = compression(encode, payload, mode)
            cases.append((method, zipped, payload, f"{name}-{len(payload)} flags={mode}"))
    verify(program, cases)
    print(f"CRAM method {method} matched HTSCodecs on {len(cases)} encoded blocks", flush=True)
    return cases


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--library", default=find_library("htscodecs"))
    parser.add_argument("--program", type=Path, default=ROOT / "target/codec")
    parser.add_argument("--corpus", type=Path, help="optional HTSCodecs tests directory")
    args = parser.parse_args()
    if not args.library:
        parser.error("supply --library /path/to/libhtscodecs.so")
    lib = c.CDLL(args.library)
    blocks = test(lib, args.program, 4, [0, 1])
    blocks += test(lib, args.program, 5, [0, 1, 4, 5, 8, 9, 64, 65, 128, 129, 192, 193, 196, 197])
    blocks += test(lib, args.program, 6, [0, 1, 8, 9, 64, 65, 128, 129, 192, 193])
    blocks += quality_blocks(lib, args.program)
    blocks += name_blocks(lib, args.program)
    random.Random(311).shuffle(blocks)
    verify(args.program, blocks)
    print(f"All {len(blocks)} blocks also matched in shuffled order with one decoder")
    if args.corpus:
        corpus(args.corpus, args.program)
