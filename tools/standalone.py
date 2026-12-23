#!/usr/bin/env python3
"""Create a small Blood workspace with a runnable example and its local dependencies."""

import argparse
import json
from pathlib import Path
import re
import shutil
import subprocess
import tempfile

ROOT = Path(__file__).resolve().parents[1]
PACKAGES = ROOT / "packages"
LIBRARIES = sorted(p.parent.name for p in PACKAGES.glob("*/package.blood"))


def resolve(names):
    """Follow public workspace metadata, including capabilities and FFI declarations."""
    packages = {}
    todo = list(names)
    while todo:
        name = todo.pop()
        if name in packages:
            continue
        if name not in LIBRARIES:
            raise ValueError(f"unknown local library {name}")
        info = json.loads(subprocess.check_output(["blood", "pkg", "info", name, "--json"], cwd=ROOT))
        source = info["source"]
        if source["kind"] != "workspace" or source["path"] != f"packages/{name}" or info["name"] != name:
            raise ValueError(f"expected the workspace copy of {name}")
        packages[name] = info
        todo.extend(info["deps"])
    return dict(sorted(packages.items()))


def capabilities(values):
    return "[" + ", ".join("." + cap for cap in sorted(values)) + "]"


def manifest(packages):
    lines = ['Package {', '    name: "example"', '    entry: "example.main"']
    caps = {c for info in packages.values() for c in info["caps"]}
    if caps:
        lines.append("    caps: " + capabilities(caps))
    lines.append("    deps: [")
    for name, info in packages.items():
        attrs = [f'name: "{name}"']
        if info["caps"]:
            attrs.append("caps: " + capabilities(info["caps"]))
        if info["allow_ffi"]:
            attrs.append("allow_ffi: true")
        lines.append("        Dep { " + ", ".join(attrs) + " }")
    return "\n".join([*lines, "    ]", "}", ""])


def run_example(library):
    command = "blood run --release example.main"
    if library in {"alignments", "pileup", "seqair"}:
        return command + " < reads.bam"
    if library == "bgzf":
        return command + " < data.bgz | wc -c"
    inputs = {"io": r"one\ntwo\n", "tsv": r"a\tb\n1\t2\n",
              "fastx": r">a\nACG\n", "regions": r"a\t1\t3\n"}
    return f"printf '{inputs[library]}' | {command}" if library in inputs else command


def write_guides(root, library, packages, version):
    command = run_example(library)
    lines = [f"# {library} example", "", f"Open [app/main.blood](app/main.blood) and run it with Blood {version}."]
    if "< " in command:
        lines.extend(["", "Supply your own input file for the first command."])
    lines += ["", "```sh", command, "blood test --release", "```", "",
              "## Use a library", "",
              "The [application manifest](app/package.blood) already names the local",
              "libraries below. Edit their code here to try changes. Paths marked",
              "Bloodverse in the guides refer to files in the original repository.", ""]
    for name in packages:
        lines.append(f"- [{name}](packages/{name}/README.md) · [License](packages/{name}/LICENSE)")
    (root / "README.md").write_text("\n".join(lines) + "\n")

    for name in packages:
        guide = root / "packages" / name / "README.md"

        def local_link(match):
            label, path = match.groups()
            target = (guide.parent / path.split("#")[0]).resolve()
            if target.is_file():
                return match[0]
            source = target.relative_to(root.resolve())
            return f"{label} (Bloodverse `{source}`)"

        # Preserve links inside the copied project. External web links and
        # library sources remain unchanged.
        guide.write_text(re.sub(r"\[([^\[\]]+)\]\((\.\./[^)]+)\)", local_link, guide.read_text()))


def create(library, destination, extra=()):
    if destination.is_symlink() or destination.exists():
        raise ValueError(f"destination already exists: {destination}")
    if destination.resolve().is_relative_to(PACKAGES):
        raise ValueError("create the workspace outside the source package tree")
    packages = resolve([library, *extra])
    guide = (PACKAGES / library / "README.md").read_text()
    snippet = re.search(r"^```blood\n(namespace example\n.*?)^```$", guide, re.S | re.M)
    if not snippet:
        raise ValueError(f"missing standalone example in {library}")
    version = re.search(r'toolchain: "([^"]+)"', (ROOT / "workspace.blood").read_text())
    if not version:
        raise ValueError("missing workspace toolchain")
    destination.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(prefix=".bloodverse-", dir=destination.parent) as temp:
        root = Path(temp) / "workspace"
        app = root / "app"
        app.mkdir(parents=True)
        (root / "workspace.blood").write_text(
            'Workspace {\n    members: ["app", "packages/*"]\n    toolchain: "' + version[1] + '"\n}\n')
        (app / "package.blood").write_text(manifest(packages))
        (app / "main.blood").write_text(snippet[1])
        for name in packages:
            shutil.copytree(PACKAGES / name, root / "packages" / name,
                            ignore=shutil.ignore_patterns(".blood", "target", "__pycache__", ".git"))
        write_guides(root, library, packages, version[1])
        root.rename(destination)
    return list(packages)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("library", choices=LIBRARIES, help="use this library's example as the entry point")
    parser.add_argument("destination", type=Path, help="new workspace directory")
    parser.add_argument("--with", dest="extra", choices=LIBRARIES, action="append", default=[],
                        help="also include this library and its dependencies")
    args = parser.parse_args()
    try:
        packages = create(args.library, args.destination, args.extra)
    except (OSError, ValueError, subprocess.CalledProcessError) as exc:
        parser.error(str(exc))
    print(f"Created {args.destination} with " + ", ".join(packages))
    print("Run in the new workspace")
    print(run_example(args.library))


if __name__ == "__main__":
    main()
