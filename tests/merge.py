#!/usr/bin/env python3
"""Plain TSV integration tests. Optionally check valid fixtures with other Perbase builds."""

import argparse
import csv
import functools
import io
import os
import random
import subprocess
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
BIN = Path(os.environ.get("BLOODVERSE_PERBASE", ROOT / "target/blood-perbase"))
HEADER = b"REF\tPOS\tEND\tDEPTH\n"


def invoke(exe, data, *args, ok=True):
    return cli(exe, data, "merge-adjacent", *args, ok=ok)


def cli(exe, data, *args, ok=True):
    proc = subprocess.run(
        [exe, *args], input=data, capture_output=True, timeout=30
    )
    if (proc.returncode == 0) != ok or (not ok and (proc.returncode != 1 or not proc.stderr)):
        raise AssertionError((exe, args, proc.returncode, proc.stderr[:512]))
    return proc.stdout


def rows_to_bytes(rows):
    text = io.StringIO(newline="")
    csv.writer(text, delimiter="\t", lineterminator="\r\n").writerows(rows)
    return text.getvalue().encode()


@functools.cache
def generated():
    rng = random.Random(1731)
    rows, merged = [], []
    names = ["a", "b\tc", 'd"e', "f\rg", "h\nj", "é", "z" * 131072 + '"\nend']
    for name in names:
        pos = 0
        for _ in range(4000 if len(name) < 100 else 3):
            pos += rng.randrange(4)
            end = pos + rng.randrange(1, 6)
            depth = rng.randrange(3)
            rows.append([name, pos, end, depth])
            # Match Perbase's replacement of END even for a nested interval.
            if merged and merged[-1][0] == name and merged[-1][3] == depth and merged[-1][2] >= pos:
                merged[-1][2] = end
            else:
                merged.append([name, pos, end, depth])
    return HEADER + rows_to_bytes(rows), HEADER + rows_to_bytes(merged).replace(b"\r\n", b"\n")


def fixtures():
    yield b"", [], b""
    yield HEADER, [], b""
    yield b"\n\r\n", ["-n"], b""
    yield HEADER + b"a\t0\t1\t3\na\t1\t4\t3\na\t5\t6\t3\nb\t5\t6\t3", [], (
        HEADER + b"a\t0\t4\t3\na\t5\t6\t3\nb\t5\t6\t3\n"
    )
    yield b"a\t0\t10\t2\na\t1\t3\t2\na\t4\t6\t2", ["--no-header"], HEADER + b"a\t0\t3\t2\na\t4\t6\t2\n"
    yield b"COV\tchrom\tchromStart\r\n2\ta\t0\r\n2\ta\t1\r\n", [], HEADER + b"a\t0\t2\t2\n"
    yield b"a\t+0\t\t18446744073709551615\textra\n", ["-n"], HEADER + b"a\t0\t1\t18446744073709551615\n"
    quoted = b'"a\t""b\nc"\t0\t1\t2\n'
    yield b"\xef\xbb\xbf" + HEADER + quoted, [], HEADER + quoted
    # A plain row can initially pass through, then be replaced by a
    # merged interval. Normalize signs, padding, missing ends and quotes.
    yield HEADER + (b"a\t1\t2\t9\na\t2\t5\t9\r\n"
                    b"a\t0005\t0007\t+4\nb\t+9\t\t0\n"
                    b'"name"\t0\t1\t3\nname\t1\t2\t3\n'
                    b"z\t0\t1\t0\nz\t4\t6\t0"), [], HEADER + (
        b"a\t1\t5\t9\na\t5\t7\t4\nb\t9\t10\t0\nname\t0\t2\t3\nz\t0\t1\t0\nz\t4\t6\t0\n"
    )
    yield b"DEPTH\tEND\tPOS\tREF\n1\t9\t0\ta\n2\t10\t9\ta\n", [], HEADER + b"a\t0\t9\t1\na\t9\t10\t2\n"
    # Several consecutive runs cross both input and output buffers.
    rows = [b"x\t%d\t%d\t%d\n" % (i, i + 1, i // 3 % 100) for i in range(36000)]
    runs = [b"x\t%d\t%d\t%d\n" % (i, i + 3, i // 3 % 100) for i in range(0, 36000, 3)]
    yield HEADER + b"".join(rows), [], HEADER + b"".join(runs)
    data, expected = generated()
    yield data, [], expected


def check_cli(others):
    count = 0
    with tempfile.TemporaryDirectory(prefix="bloodverse-") as tmp:
        directory = Path(tmp)
        src = directory / "in.tsv"
        dest = directory / "out.tsv"
        for data, flags, expected in fixtures():
            for exe in [BIN, *others]:
                assert invoke(exe, data, *flags) == expected, (exe, count)
            assert invoke(BIN, data, "-", *flags, "-o", "-") == expected
            src.write_bytes(data)
            assert invoke(BIN, b"", src, *flags, f"--output={dest}") == b""
            assert dest.read_bytes() == expected
            assert src.read_bytes() == data
            count += 1

        old = b"do not overwrite\n"
        dest.write_bytes(old)
        invalid = [
            (b"a\t0\t2\n", "-n"),
            (HEADER + b"a\t-1\t2\t3\n",),
            (HEADER + b"a\t1x\t2\t3\n",),
            (HEADER + b"a\t0\t2\t18446744073709551616\n",),
            (HEADER + b"a\t18446744073709551615\t\t3\n",),
            (HEADER + b"a\t0\t1\n",),
            (HEADER + b"\xff\t0\t1\t2\n",),
            (HEADER + b"x\t0\t1\t7\n" * 20 + b"\xff\t1\t2\t7\n" + b"x\t2\t3\t7\n" * 20,),
            (HEADER + b'"open\t0\t1\t2\n',),
            (HEADER + b'"name"! \t0\t1\t2\n',),
            (b"REF\tPOS\tDEPTH\tCOV\n",),
            (b"REF\tPOS\n",),
            # Fail after writing several full batches to the staging file.
            (generated()[0] + b"x\tbad\t2\t3\n",),
        ]
        for data, *flags in invalid:
            invoke(BIN, data, *flags, "-o", dest, ok=False)
            assert dest.read_bytes() == old
        assert set(directory.iterdir()) == {src, dest}
        for flags in [["--bad"], ["-o"], ["-o", "-Z"], ["--output="], ["-o", dest, "-o", dest],
                      [src, src], [src, "-o", src]]:
            invoke(BIN, b"", *flags, ok=False)
        alias = directory / "alias"
        alias.hardlink_to(src)
        invoke(BIN, b"", src, "-o", alias, ok=False)
        symlink = directory / "link"
        symlink.symlink_to(src)
        invoke(BIN, b"", src, "-o", symlink, ok=False)
        invoke(BIN, b"", symlink, "-o", src, ok=False)
        assert symlink.is_symlink()
        assert invoke(BIN, b"", "--", symlink) == generated()[1]
        assert src.read_bytes() == generated()[0]
        help_text = cli(BIN, b"", "--help")
        assert b"merge-adjacent" in help_text and help_text == cli(BIN, b"", "help")
        version = cli(BIN, b"", "--version")
        assert version.startswith(b"blood-perbase ") and version == cli(BIN, b"", "-V")
        for cmd in ("only-depth", "base-depth", "merge-adjacent"):
            assert cli(BIN, b"", "help", cmd) == cli(BIN, b"", cmd, "-h")
            assert version == cli(BIN, b"", cmd, "--version")
        cli(BIN, b"", "help", "bogus", ok=False)
        cli(BIN, b"", "help", "only-depth", "unused", ok=False)
    print(f"{count} TSV fixtures matched on {1 + len(others)} engine(s), including long quoted rows")
    print("Invalid records, CLI errors, output aliases and atomic cleanup passed")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--compare", action="append", type=Path, default=[], metavar="PERBASE")
    options = parser.parse_args()
    check_cli(options.compare)
