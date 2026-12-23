"""Run depth commands and show the first differing output line."""

import itertools
import os
from pathlib import Path
import subprocess

BIN = Path(os.environ.get("BLOODVERSE_PERBASE", Path(__file__).resolve().parents[1] / "target/blood-perbase"))


def run(path, *args, exe=BIN, ok=True, command="only-depth", timeout=15):
    proc = subprocess.run([exe, command, path, *map(str, args)], capture_output=True, timeout=timeout,
                          env=dict(os.environ, RUST_LOG="error"))
    if ok:
        assert proc.returncode == 0, (exe, args, proc.stderr[:300])
    else:
        assert proc.returncode == 1 and proc.stderr, (exe, args, proc.returncode, proc.stderr[:300])
    return proc.stdout


def same(actual, wanted, args):
    if actual == wanted:
        return
    for i, (a, b) in enumerate(itertools.zip_longest(actual.splitlines(), wanted.splitlines()), 1):
        if a != b:
            raise AssertionError(f"{args!r}, row {i}, got {a!r}, expected {b!r}")
    raise AssertionError(f"trailing newline mismatch {args!r}")
