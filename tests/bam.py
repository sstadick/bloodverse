"""Check the example with handcrafted BAM, BAI, CSI, split records and corrupt input."""

import os
from pathlib import Path
import subprocess
import tempfile

from bam_fixture import bam, record, sample
from bgzf_fixture import encode

EXAMPLE = Path(os.environ.get("BLOODVERSE_BAM", Path(__file__).resolve().parents[1] / "target/bam"))
ROWS = [
    b"first\t0\t0\t4\t0\t60\t1S2M1I1D1=\tA=NTG\t10\n",
    b"next\t0\t4\t14\t16\t5\t1M7N2X\tCAG\t90\n",
    b"last\t2\t9\t11\t256\t60\t2M\tMA\t510\n",
    b"unplaced\t-1\t-1\t0\t4\t0\t\t\t0\n",
]


def expect(path, args, indexes=None):
    p = subprocess.run([EXAMPLE, path, *args], capture_output=True, timeout=5)
    if indexes is None:
        assert p.returncode and p.stderr, (args, p)
    else:
        assert p.returncode == 0, (args, p)
        assert p.stdout == b"".join(ROWS[i] for i in indexes), (args, p.stdout)


def build(root):
    path = root / "source.bam"
    for kind in ("bai", "csi"):
        cmd = [EXAMPLE, f"--{kind}", path]
        index = Path(f"{path}.{kind}")
        path.write_bytes(bam(sample(), block_size=11)[0])
        index.write_bytes(b"old")
        index.chmod(0o640)
        subprocess.run(cmd, check=True, timeout=5)
        assert index.stat().st_mode & 0o777 == 0o640
        expect(path, ["chr1", "3", "5", "empty", "2", "5", "chr2", "10", "11"], [0, 1, 2])
        data = index.read_bytes()
        for rows in ([sample()[1], sample()[0]], [sample()[3], sample()[0]], [sample()[0][:-1]]):
            path.write_bytes(bam(rows)[0])
            result = subprocess.run(cmd, capture_output=True, timeout=5)
            assert result.returncode == 1 and result.stderr
            assert index.read_bytes() == data
        index.unlink()
        index.symlink_to(path)
        original = bam([])[0]
        path.write_bytes(original)
        assert subprocess.run(cmd, capture_output=True, timeout=5).returncode == 1
        assert path.read_bytes() == original and index.is_symlink()
        index.unlink()
        subprocess.run(cmd, check=True, timeout=5)
        expect(path, ["chr1", "1", "2"], [])
        index.unlink()
    pos = 2 ** 29 + 5
    path.write_bytes(bam([record("late", 0, pos, "G")], refs=(("big", pos + 100),))[0])
    assert subprocess.run([EXAMPLE, "--bai", path], capture_output=True, timeout=5).returncode == 1
    subprocess.run([EXAMPLE, "--csi", path], check=True, timeout=5)
    out = subprocess.check_output([EXAMPLE, path, "big", str(pos), str(pos + 1)], timeout=5)
    assert out.startswith(b"late\t0\t")
    print("Index creation passed sorted, oversized, empty, damaged and aliased inputs")


def main(root):
    path = root / "data.bam"
    for csi in [False, True]:
        data, index = bam(sample(), csi=csi, block_size=11)
        path.write_bytes(data)
        expect(path, [], [0, 1, 2, 3])
        expect(path, ["chr1", "0", "4"])
        ext = ".csi" if csi else ".bai"
        for index_path in (path.with_suffix(ext), path.with_suffix(".bam" + ext)):
            index_path.write_bytes(index)
            expect(path, ["chr1", "0", "4", "chr2", "0", "13", "empty", "0", "12",
                          "chr1", "4", "5", "chr1", "3", "5", "chr1", "3", "3"], [0, 2, 1, 0, 1])
            expect(path, ["chr1", "14", "16"], [])
            for args in [["chr1", "5", "1"], ["unknown", "0", "3"], ["chr1", "-1", "5"]]:
                expect(path, args)
            index_path.write_bytes(index[:9])
            expect(path, ["chr1", "0", "5"])
            index_path.unlink()
    path.write_bytes(bam([])[0])
    expect(path, [], [])
    for data in [b"", encode(b"BAM\1\xfe\xff\xff\xff"), encode(b"bad!"), encode(b"BAM\1\0"),
                 bam([sample()[0][:-1]])[0], bam([record("invalid", 5, 0, "G")])[0]]:
        path.write_bytes(data)
        expect(path, [])
    unsorted, index = bam([record("r2", 0, 17, "G"), record("r1", 0, 1, "T")])
    path.write_bytes(unsorted)
    path.with_suffix(".bai").write_bytes(index)
    expect(path, ["chr1", "0", "21"])
    path.with_suffix(".bai").write_bytes(bam([], refs=())[1])
    expect(path, ["chr1", "0", "21"])
    print("BAM, BAI and CSI examples passed split blocks, alias paths, random access and rejection checks")


if __name__ == "__main__":
    with tempfile.TemporaryDirectory(prefix="bloodverse-bam-") as tmp:
        main(Path(tmp))
        build(Path(tmp))
