"""Check the standalone reference indexer and range reader with independent BGZF members."""

import os
import subprocess
import tempfile
from pathlib import Path
from struct import pack

from bgzf_fixture import END, member

BIN = Path(os.environ.get("BLOODVERSE_FAIDX", Path(__file__).resolve().parents[1] / "target/faidx"))


def invoke(*args, ok=True):
    result = subprocess.run([BIN, *map(str, args)], capture_output=True, timeout=10)
    assert result.returncode == (0 if ok else 1), (args, result.stderr[:400])
    if not ok:
        assert result.stderr
    return result.stdout


def check(root):
    seq = b"gNTacA" * 40113
    raw = b">ref note\r\n" + b"\r\n".join(seq[i:i + 71] for i in range(0, len(seq), 71))
    layout = f"ref\t{len(seq)}\t11\t71\t73\n".encode()
    for compress in (False, True):
        path = root / ("ref.bgz" if compress else "ref.fa")
        fai = Path(str(path) + ".fai")
        gzi = Path(str(path) + ".gzi")
        if compress:
            blocks = bytearray()
            offsets = []
            for i in range(0, len(raw), 30971):
                if i:
                    offsets.append(pack("<QQ", len(blocks), i))
                blocks += member(raw[i:i + 30971])
            path.write_bytes(blocks + END)
        else:
            path.write_bytes(raw)
        assert invoke("--index", path) == b""
        assert fai.read_bytes() == layout
        if compress:
            assert gzi.read_bytes() == pack("<Q", len(offsets)) + b"".join(offsets)
        else:
            assert not gzi.exists()
        ranges = [(200, 200), (31001, 119093), (0, 1), (0, len(seq)), (69, 141)]
        out = invoke(path, *(v for a, b in ranges for v in ["ref", a, b]))
        assert out == b"".join(seq[a:b] + b"\n" for a, b in ranges)
        for arg in [("unknown", 1, 1), ("ref", 9, 4), ("ref", 0, len(seq) + 1)]:
            invoke(path, *arg, ok=False)
        if compress:
            path.write_bytes(blocks[:-9])
        else:
            path.write_bytes(b">ref\nAA\nA\nAA\n")
        before = {p: p.read_bytes() for p in root.iterdir()}
        invoke("--index", path, ok=False)
        assert before == {p: p.read_bytes() for p in root.iterdir()}

    path = root / "alias.fa"
    target = root / "alias.fa.fai"
    target.write_bytes(raw)
    path.symlink_to(target)
    invoke("--index", path, ok=False)
    assert target.read_bytes() == raw
    print("Standalone FASTA indexing, shuffled slices and failure cleanup passed")


if __name__ == "__main__":
    with tempfile.TemporaryDirectory(prefix="bloodverse-faidx-") as temp:
        check(Path(temp))
