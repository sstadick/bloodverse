"""Check the example output, including non-text bytes crossing refills."""

import subprocess
import tempfile
from pathlib import Path

BIN = Path(__file__).resolve().parents[1] / "target"

assert subprocess.check_output([BIN / "bytes"]) == b"a\\0b\n\\xFF\n"
record = b"ERROR" + b"\xff\x00" * 65536
data = b"ok\n" + record + b"\r\nignored\nERROR\r"
assert subprocess.check_output([BIN / "lines"], input=data) == record + b"\nERROR\r\n"
print("Byte and stream examples matched expected output")

with tempfile.TemporaryDirectory() as tmp:
    folder = Path(tmp) / "example files"
    cmd = ["sh", "tools/demo.sh", folder]
    result = subprocess.run(cmd, cwd=BIN.parent, check=True, capture_output=True)
    assert result.stdout == (b"REF\tPOS\tEND\tDEPTH\ntoy\t0\t1\t0\ntoy\t1\t3\t1\ntoy\t3\t5\t2\n"
                             b"toy\t5\t7\t1\ntoy\t7\t8\t0\n")
    assert (folder / "runs.tsv").read_bytes() == result.stdout
    assert len((folder / "depth.tsv").read_bytes().splitlines()) == 9
    counts = (folder / "bam.tsv").read_bytes()
    assert counts == (folder / "cram.tsv").read_bytes()
    assert counts.splitlines()[4].startswith(b"toy\t3\t2\t0\t0\t2\t0\t")
    assert subprocess.run(cmd, cwd=BIN.parent, capture_output=True).returncode != 0
    assert (folder / "bam.tsv").read_bytes() == counts
print("Demo counts matched for BAM and CRAM and eight positions merged into five intervals")
