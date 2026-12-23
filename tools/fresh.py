#!/usr/bin/env python3
"""Build an optimized Blood executable with a new compiler database and print its identity."""

import argparse
from hashlib import sha256
from pathlib import Path
import subprocess
import tempfile


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("entry", help="Blood entry point, e.g. perbase.main")
    parser.add_argument("-o", "--output", type=Path, required=True)
    parser.add_argument("--lto", choices=("off", "thin", "full"))
    args = parser.parse_args()
    args.output.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(prefix="bloodverse-build-") as folder:
        command = ["blood", "build", args.entry, "--opt", "3", "--db", folder, "-o", args.output]
        if args.lto:
            command.extend(["--lto", args.lto])
        subprocess.run(command, check=True)
    print(sha256(args.output.read_bytes()).hexdigest(), args.output)


if __name__ == "__main__":
    main()
