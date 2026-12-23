"""Compile one changed copy of the workspace without touching production sources."""

from pathlib import Path
from shutil import copytree, copyfile, ignore_patterns
from subprocess import run
import tempfile

ROOT = Path(__file__).resolve().parents[2]
TARGET = ROOT / "target"


def change(work, path, before, after):
    file = work / path
    source = file.read_text()
    if source.count(before) != 1:
        raise ValueError(f"{path} changed, update the benchmark control for {before!r}")
    file.write_text(source.replace(before, after))


def build(entry, output, edit):
    TARGET.mkdir(exist_ok=True)
    with tempfile.TemporaryDirectory(prefix="control-", dir=TARGET) as temp:
        work = Path(temp)
        for folder in ("packages", "examples", "bins", "bench", "tests/codec", "tests/snapshot"):
            copytree(ROOT / folder, work / folder,
                     ignore=ignore_patterns("results", "target", ".blood", "__pycache__"))
        for file in ("workspace.blood", "package.lock"):
            copyfile(ROOT / file, work / file)
        edit(work)
        run(["blood", "build", entry, "--opt", "3", "-o", "control"], cwd=work, check=True)
        (work / "control").replace(TARGET / output)
