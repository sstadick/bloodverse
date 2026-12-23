"""Build the documented examples from fresh workspaces using only the requested packages."""

import argparse
from functools import partial
import re
import subprocess
import sys
import tempfile
from pathlib import Path
from zipfile import ZipFile

from bam_fixture import bam, sample
from bgzf_fixture import encode

ROOT = Path(__file__).resolve().parents[1]
PACKAGES = ROOT / "packages"
GENERATOR = ROOT / "tools" / "standalone.py"
checked = set()


def check_program(names, data, expected, *, archives):
    name = names[-1]
    with tempfile.TemporaryDirectory(prefix="bloodverse-example-") as tmp:
        if archives:
            root = Path(tmp) / f"{name}-example"
            with ZipFile(archives / f"{name}.zip") as archive:
                assert all(path.startswith(root.name + "/") for path in archive.namelist())
                archive.extractall(tmp)
        else:
            root = Path(tmp) / "fresh workspace"
            subprocess.run([sys.executable, GENERATOR, name, root], cwd=tmp, check=True, stdout=subprocess.PIPE)
        copied = {p.name for p in (root / "packages").iterdir()}
        assert set(names) == copied, (name, names, copied)
        checked.add(name)
        assert (root / "README.md").is_file()
        for guide in root.rglob("README.md"):
            for url in re.findall(r"\]\(([^)]+)\)", guide.read_text()):
                if "://" in url:
                    continue
                name_or_path, _, fragment = url.partition("#")
                target = (guide.parent / name_or_path).resolve() if name_or_path else guide
                assert target.is_relative_to(root) and target.is_file(), (guide, url)
                if fragment and target.suffix == ".md":
                    headings = re.findall(r"^#{1,6} (.+)$", target.read_text(), re.MULTILINE)
                    anchors = {re.sub(r"[^\w-]", "", "-".join(h.lower().split())) for h in headings}
                    assert fragment in anchors, (guide, url)
        assert all((root / "packages" / lib / "LICENSE").is_file() for lib in names)
        binary = root / "example"
        subprocess.run(["blood", "build", "example.main", "-o", binary], check=True, cwd=root)
        output = subprocess.check_output([binary], input=data, cwd=root, timeout=20)
        if name in {"alignments", "pileup", "seqair"}:
            assert (root / "reads.bam").read_bytes() == bam(sample())[0]
        if name == "bgzf":
            assert subprocess.check_output([binary], input=(root / "data.bgz").read_bytes(), timeout=20) == b"one\ntwo\n"
        if output != expected:
            raise AssertionError(f"{names[-1]} example returned {output!r}")
        print(f"{names[-1]} README built and ran with {', '.join(names)}")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--archives", type=Path, help="test published ZIPs instead of generating new workspaces")
    args = parser.parse_args()
    check = partial(check_program, archives=args.archives)
    check(["bstr"], b"", b"")
    check(["bstr", "io"], b"one\r\n\nzero\x00\xff\nend", b"one\n\nzero\x00\xff\nend\n")
    check(["bitvec"], b"", b"")
    check(["radix"], b"", b"")
    check(["opts"], b"", b"")
    check(["bitvec", "coverage"], b"", b"")
    check(["intervals"], b"", b"")
    check(["deflate"], b"", b"")
    check(["bstr", "io", "fastx"], b">a note\nACG\n@b\nNN\n+\n!!\n", b"a\t3\nb\t2\n")
    check(["bstr", "io", "tsv"], b'a\tb\nx\n"a\tb"\t""\r\n', b"2\n")
    payload = b"record\0\xff\t42\n" * 20000
    check(["bstr", "io", "deflate", "bgzf"], encode(payload), payload)
    check(["bstr", "io", "intervals", "deflate", "bgzf", "regions"],
          b"a\t1\t3\na\t99\t222\na\t101\t111\n", b"2\n")
    check(["bstr", "io", "deflate", "bgzf", "faidx"], b"", b"")
    check(["bstr", "io", "deflate", "bgzf", "seqair", "pileup"], bam(sample())[0], b"14\n")
    check(["bstr", "io", "deflate", "bgzf", "seqair"], bam(sample())[0],
          b"first\nnext\nlast\nunplaced\n")
    check(["cramcodecs"], b"", b"")
    check(["cramcodecs", "cramextras"], b"", b"")
    readers = ["bstr", "io", "deflate", "bgzf", "seqair", "faidx", "cramcodecs", "cram"]
    check(readers, b"", b"")
    check(readers + ["alignments"], bam(sample())[0], b"first\nnext\nlast\nunplaced\n")

    assert checked == {p.parent.name for p in PACKAGES.glob("*/package.blood")}
    with tempfile.TemporaryDirectory(prefix="bloodverse-extra-") as tmp:
        root = Path(tmp) / "extra"
        cmd = [sys.executable, GENERATOR, "bstr", root, "--with", "tsv", "--with", "io"]
        subprocess.run(cmd, cwd=tmp, check=True, stdout=subprocess.PIPE)
        assert {p.name for p in (root / "packages").iterdir()} == {"bstr", "io", "tsv"}
        subprocess.run(["blood", "check"], cwd=root, check=True)
        main = root / "app/main.blood"
        main.write_text("keep")
        result = subprocess.run(cmd, capture_output=True, cwd=tmp)
        assert result.returncode == 2 and b"already exists" in result.stderr and main.read_text() == "keep"
        link = Path(tmp) / "dangling"
        link.symlink_to("absent")
        cmd[3] = link
        result = subprocess.run(cmd, capture_output=True, cwd=tmp)
        assert result.returncode == 2 and b"already exists" in result.stderr and link.is_symlink()
    print(f"All {len(checked)} library guides ran in standalone workspaces")
