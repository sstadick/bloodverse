# Binaries

Choose a program for its build instructions, input formats, options and
examples. Build from the repository root with the
[pinned Blood compiler](../README.md#get-started).

| Program | Purpose | Build |
| --- | --- | --- |
| [`blood-perbase`](perbase/README.md) | Count bases or depth in indexed BAM and CRAM files and merge adjacent TSV intervals | `make build` |

Each program lives in its own directory under `bins/` with a manifest,
entry point, tests and guide. The [package catalog](../README.md#packages)
lists the libraries you can use directly in your own programs.
