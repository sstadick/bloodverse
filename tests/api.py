"""Check library docs and optionally compare exported bstr names to the sibling ports."""

import argparse
import re
import subprocess
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--goose", type=Path, help="goose-bstr checkout")
    parser.add_argument("--mojo", type=Path, help="mojo-bstr package directory")
    parser.add_argument("--jai", type=Path, help="Jaiverse modules/bstr directory")
    args = parser.parse_args()
    lines = subprocess.check_output(
        ["blood", "map", "--sig", "--docs", "packages"], cwd=ROOT, text=True
    ).splitlines()
    exports = set()
    methods = set()
    package = ""
    for line in lines:
        if line.startswith("packages/"):
            package = line.split("/")[1]
        if not line.startswith("  pub "):
            continue
        if "  // " not in line:
            raise SystemExit(f"missing {package} documentation: {line}")
        if package == "bstr":
            match = re.match(r"  pub (?:fn|struct) (\w+)", line)
            if match:
                exports.add(match[1])
            if method := re.match(r"  pub fn (\w+\.\w+)", line):
                methods.add(method[1])
    if "find" not in exports:
        raise SystemExit("could not read Blood's public API")
    print(f"{len(exports)} bstr names, public library declarations documented")
    if args.goose:
        names = set(re.findall(r"^bstr::(\w+)", (args.goose / "api.txt").read_text(), re.M))
        compare("Goose", exports, names)
    if args.mojo:
        names = set(re.findall(r"^    (\w+),", (args.mojo / "bstr/__init__.mojo").read_text(), re.M))
        compare("Mojo", exports, names)
    if args.jai:
        # The files loaded by module.jai expose their leading declarations
        # and switch to module scope for helper functions.
        public = "\n".join(f.read_text().split("#scope_module")[0] for f in args.jai.glob("*.jai"))
        names = set(re.findall(r"^([a-z_]\w*)\s*::", public, re.M))
        compare("Jai function", exports, names - {"next", "for_expansion"})
        cursors = set(re.findall(r"^next\s*::.*?\(c:\s*\*(\w+)", public, re.M))
        translations = {"Char_Indices": "CharIndices", "Utf8_Chunks": "Utf8Chunks", "Pieces": "Split"}
        compare("Jai cursor", methods, {translations.get(c, c) + ".next" for c in cursors})


def compare(label, exports, names):
    if not names:
        raise SystemExit(f"could not parse {label} exports")
    if missing := names - exports:
        raise SystemExit(f"missing {label} names: {sorted(missing)}")
    print(f"All {len(names)} {label} names present")


if __name__ == "__main__":
    main()
