#!/usr/bin/env python3
"""Compare public operations with Rust bstr. Requires Blood, Cargo and Python 3."""

import itertools
import random
import subprocess
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def corpus():
    # Every one- and two-byte input, then UTF-8 boundaries and longer data.
    yield b""
    for n in (1, 2):
        for values in itertools.product(range(256), repeat=n):
            yield bytes(values)
    for cp in (0, 0x7F, 0x80, 0x7FF, 0x800, 0xD7FF, 0xE000, 0xFFFF, 0x10000, 0x10FFFF, 0xFFFD, 0x1F986):
        encoded = chr(cp).encode()
        for n in range(len(encoded) + 1):
            yield encoded[:n]
            yield b"a" + encoded[:n] + b"!"
            yield encoded[:n] + b"\xff"
    for cp in (
        9,
        10,
        11,
        12,
        13,
        32,
        0x85,
        0xA0,
        0x1680,
        *range(0x2000, 0x200C),
        0x2028,
        0x2029,
        0x202F,
        0x205F,
        0x3000,
        0xFEFF,
    ):
        space = chr(cp).encode()
        yield space + b"a" + space + b"\xffb" + space
    for data in (
        b"ababa",
        b"aaaaaaa",
        b"a\r\n\nb\rc\n",
        b"\n",
        b"\r\n",
        b"\xed\xa0\x80",
        b"\xf4\x90\x80\x80",
        b"\xf0\x80\x80\x80",
    ):
        # Repeat so every needle/limit choice below is exercised.
        yield from itertools.repeat(data, 30)
    # Hex-escape failures consume the offending character, even a backslash.
    for n in range(4):
        for suffix in itertools.product(b"x0aFZ\\nt", repeat=n):
            yield b"\\" + bytes(suffix)
    for suffix in ("é\\n", "A雪\\t", "\\n", "A\\n"):
        yield b"\\x" + suffix.encode()
    rng = random.Random(0xB57)
    for _ in range(4000):
        alphabet = rng.choice([bytes(range(256)), b"ab\0\r\n", "aé雪🦆 　".encode()])
        yield bytes(rng.choice(alphabet) for _ in range(rng.randrange(3, 100)))
    for _ in range(1000):
        yield "".join(
            chr(rng.choice([0x20, 0xE9, 0x96EA, 0x1F986, 0xFFFD, 0xA0]))
            for _ in range(rng.randrange(1, 30))
        ).encode()


def long_cases():
    # Corrupt each byte value in turn in a long multilingual buffer. The
    # suffix contains intact text so both recovery and resumption matter.
    mixed = "café=雪\t🦆　β\r\n".encode() * 20
    for value in range(256):
        at = 32 + (value * 113) % 256
        yield mixed[:at] + bytes([value]) + mixed[at + 1 :], b"\r\n", 2
    # Put invalid prefixes and multibyte scalars on both sides of SIMD loads.
    for size in (16, 32, 64, 128, 256, 512, 1024):
        for offset in range(-3, 4):
            prefix = b"a" * (size + offset)
            yield prefix + b"\xf0\x9f\x92!\0\r\n" + prefix, b"\xf0\x9f", 3
            yield prefix + "雪🦆".encode() + b"\xe2\x82", b"a", 2
    # Force matches and dense false positives around prepared-search cutoffs.
    for size in (2, 3, 4, 15, 16, 17, 31, 32, 33, 127, 128, 129, 511, 512, 513, 2048):
        needle = b"a" * (size // 2) + b"b" + b"a" * (size - size // 2 - 1)
        padding = b"a" * (size + 129)
        yield padding + needle + padding, needle, 1
        yield padding + padding, needle, 0
        yield b"\xff" * (8 * size) + needle + b"\xff", needle, 2


def cases():
    for i, data in enumerate(corpus()):
        needles = [b"", b"a", b"ab", b"aba", data[:2], data[len(data) // 2 :]]
        yield data, needles[i % len(needles)], i % 5
    yield from long_cases()
    # Repeated binary prefixes trigger the pair filter's Two-Way fallback.
    rng = random.Random(44)
    for i in range(1000):
        size = rng.randrange(3, 128)
        needle = bytes(rng.choice(b"ab") for _ in range(size))
        text = bytes(rng.choice(b"ab") for _ in range(256))
        pos = rng.randrange(256)
        yield text[:pos] + (needle if i % 3 else b"") + text[pos:], needle, i % 5


def main():
    build = ROOT / "target" / "oracle"
    subprocess.run(
        [
            "cargo", "build", "--locked", "--release", "--quiet",
            "--target-dir", build, "--manifest-path", ROOT / "tests/oracle/Cargo.toml",
        ],
        check=True,
    )
    snapshot = ROOT / "target" / "snapshot"
    subprocess.run(["blood", "build", "snapshot.main", "-o", snapshot], check=True, cwd=ROOT)
    oracle = build / "release" / "blood-bstr-oracle"
    stream = iter(cases())
    count = 0
    while batch := list(itertools.islice(stream, 2048)):
        data = "".join(f"{s.hex()}|{p.hex()}|{n}\n" for s, p, n in batch).encode()
        expected = subprocess.check_output([oracle], input=data).splitlines()
        actual = subprocess.check_output([snapshot], input=data).splitlines()
        if len(expected) != len(batch) or len(actual) != len(batch):
            raise AssertionError(f"{len(batch)} cases, {len(actual)} Blood and {len(expected)} Rust results")
        for got, want in zip(actual, expected):
            if got != want:
                at = next((i for i, (a, b) in enumerate(zip(got, want)) if a != b), min(len(got), len(want)))
                part = slice(max(0, at - 40), at + 80)
                raise AssertionError(
                    f"case {count}: {batch[count % 2048]!r}, byte {at}\n"
                    f" Blood: {got[part]!r}\n  bstr: {want[part]!r}"
                )
            count += 1
    print(f"{count:,} differential cases matched bstr 1.13.1")


if __name__ == "__main__":
    main()
