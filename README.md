# Bloodverse

Blood libraries for working with bytes, streams, intervals and alignments. One
[Blood workspace](workspace.blood) builds the libraries, examples, benchmarks
and [Perbase](bins/perbase/README.md) commands together.

[Get started](#get-started) · [Use a library](#use-a-library) ·
[API reference](https://sstadick.github.io/bloodverse/api.html) ·
[Interactive benchmarks](https://sstadick.github.io/bloodverse/bench/results/index.html#current)

## Packages

| Package | What it does | Depends on |
| --- | --- | --- |
| [`bstr`](packages/bstr/README.md) | Search, split, intern, validate, repair and transform arbitrary bytes | Blood only |
| [`io`](packages/io/README.md) | Read borrowed records, buffer writes and atomically replace files | `bstr` |
| [`tsv`](packages/tsv/README.md) | Stream quoted or unquoted tab-separated records and escape fields | `io`, `bstr` |
| [`deflate`](packages/deflate/README.md) | Encode and decode raw DEFLATE, zlib and gzip buffers | Blood only |
| [`bgzf`](packages/bgzf/README.md) | Seek by virtual offset and compress ordered blocks in parallel | `io`, `deflate` |
| [`bitvec`](packages/bitvec/README.md) | Set, query and visit packed flags and ranges | Blood only |
| [`coverage`](packages/coverage/README.md) | Count interval overlap and emit equal-depth runs | `bitvec` |
| [`radix`](packages/radix/README.md) | Stable integer-key sorting with reusable scratch buffers | Blood only |
| [`intervals`](packages/intervals/README.md) | Sort, union and index half-open ranges on multiple references | Blood only |
| [`opts`](packages/opts/README.md) | Parse positional arguments, switches and option values | Blood only |
| [`regions`](packages/regions/README.md) | Parse BED intervals and VCF or BCF positions | `bgzf`, `bstr`, `io`, `intervals` |
| [`fastx`](packages/fastx/README.md) | Stream wrapped FASTA and FASTQ records or build `.fai` indexes | `io`, `bstr` |
| [`faidx`](packages/faidx/README.md) | Fetch FASTA and FASTQ ranges from plain or BGZF files | `bgzf`, `bstr`, `io` |
| [`seqair`](packages/seqair/README.md) | Read and write SAM and BAM, build and query BAI and CSI indexes | `bgzf`, `bstr`, `io` |
| [`cramcodecs`](packages/cramcodecs/README.md) | Decode rANS, arithmetic, FQZComp and Tok3 blocks | Blood only |
| [`cramextras`](packages/cramextras/README.md) | Load optional system bzip2 and XZ decoders for CRAM | `cramcodecs`, C loader |
| [`cram`](packages/cram/README.md) | Read and write CRAM 3.0 and 3.1, build and query CRAI, select fields | `cramcodecs`, `seqair`, `faidx`, `deflate`, `bgzf`, `io`, `bstr` |
| [`alignments`](packages/alignments/README.md) | Read BAM and CRAM through the same cursor | `seqair`, `cram`, `cramcodecs`, `bgzf`, `io`, `bstr` |
| [`pileup`](packages/pileup/README.md) | Walk alignment columns in order and apply optional read limits | `seqair` |
| [`blood-perbase`](bins/perbase/README.md) | Compute depth from indexed BAM or CRAM and merge adjacent TSV intervals | [Manifest](bins/perbase/package.blood) |

[Development](docs/development.md) · [Benchmark results](bench/results/README.md) · [How to measure](bench/README.md)
· [Road to Perbase](docs/roadmap.md)

## Get started

The workspace pins [Blood 0.0.19](https://github.com/anomalyco/blood/releases/tag/v0.0.19).
On Linux use the upstream installer and put Blood on your path. Skip the
installation if the matching toolchain is already installed.

```sh
installer=$(mktemp)
curl -fsSL https://raw.githubusercontent.com/anomalyco/blood/2d107f137191b2c89b36998034017627a48fbf34/tools/install/install.sh -o "$installer"
sh "$installer" --version 0.0.19
rm "$installer"
export PATH="$HOME/.blood/bin:$PATH"
blood --version
```

Clone the repository and build from its root. The examples and application
run as native binaries. The checks use Make, Python 3.10+ and a C toolchain
with Clang.

```sh
git clone https://github.com/sstadick/bloodverse.git
cd bloodverse
blood run --release bytes_example.main
printf 'ok\nERROR 42\n' | blood run --release lines_example.main
make verify
printf 'chr1\t0\t1\t7\nchr1\t1\t3\t7\n' | target/blood-perbase merge-adjacent -n
```

The last command writes one interval.

```text
REF	POS	END	DEPTH
chr1	0	3	7
```

For a complete run without external data, try `make demo`. The
[demo script](tools/demo.sh) creates a small sorted SAM, writes and
indexes BAM and CRAM copies, and verifies that `base-depth` gives the
same counts for both. It runs `only-depth -z -n -k` and `merge-adjacent`
to show where two reads overlap. Positions start at zero and `END` is
exclusive.

```text
REF	POS	END	DEPTH
toy	0	1	0
toy	1	3	1
toy	3	5	2
toy	5	7	1
toy	7	8	0
```

The script prints the name of a new directory under `target/`. Open
`bam.tsv` there to inspect the per-base counts and `depth.tsv` to see the
eight individual positions.

### Own data

Use `blood build perbase.main --opt 3 -o blood-perbase` to build just the
command. For a coordinate-sorted BAM with a matching BAI or CSI index,
use `target/blood-perbase only-depth reads.bam -z -o runs.tsv`.
For per-base counts, use `target/blood-perbase base-depth reads.bam`.
For CRAM 3, create a CRAI with `make cram-example` and
`target/cram --crai reads.cram` if needed. Then run
`target/blood-perbase base-depth reads.cram -r reference.fa`.
External references must have a local FASTA index. See the
[CRAM guide](packages/cram/README.md) for supported encodings and limits.
The optional system libraries `libbz2` and `liblzma` are loaded only if
the file uses the corresponding compression methods.
The [BAM example](examples/bam/main.blood) also streams unsorted files.
For SAM input, convert the file and create a coordinate index first.

```sh
make transcode-example bam-example
target/transcode sam bam sorted.sam > sorted.bam
target/bam --csi sorted.bam
target/blood-perbase only-depth sorted.bam
```

To write a reference-free CRAM from the same data, use the
[CRAM writer](packages/cram/README.md#write-reference-free-cram).
It stores every base. The input must be sorted for indexing.

```sh
make cram-example
target/cram --from-bam sorted.bam > sorted.cram
target/cram --crai sorted.cram
target/blood-perbase only-depth sorted.cram
```

## Use a library

Each library has its own `package.blood`, sources, tests and license.
From the repository root, [create a standalone example](tools/standalone.py)
using any package from the table above.

```sh
python3 tools/standalone.py bstr ../byte-demo
(cd ../byte-demo && blood run --release example.main)
python3 tools/standalone.py io ../line-demo --with tsv
(cd ../line-demo && printf 'one\ntwo\n' | blood run --release example.main)
```

The script copies the chosen library and its dependencies to a new
directory. It reads `blood pkg info` to set capabilities and uses the
first example in the library guide as `app/main.blood`. The generated
README includes a run command, test command and links to the local
guides. Add `--with NAME`
for each extra library. The resulting workspace builds independently
of this checkout. Edit the local copies to change them.

### Manual setup

To start a project with just `bstr`, run the following from a new
directory, replacing the source path with your checkout.

```sh
mkdir -p app packages
cp -R /path/to/bloodverse/packages/bstr packages/
```

Create `workspace.blood` at the project root.

```blood
Workspace {
    members: ["app", "packages/*"]
    toolchain: "0.0.19"
}
```

Declare your dependency in `app/package.blood`.

```blood
Package {
    name: "example"
    entry: "example.main"
    deps: [Dep { name: "bstr" }]
}
```

Use the [`bstr` example](packages/bstr/README.md) as `app/main.blood` and
run `blood run --release example.main`. For file I/O, copy `packages/io`
beside `bstr` and declare `.Fs` and `.Stdio` on the application and the
`io` dependency as in [lines_example](examples/lines/package.blood). To
add `tsv`, also copy `packages/tsv` and grant it the same capabilities.
The packages `opts`, `bitvec`, `radix`, `intervals`, `cramcodecs` and `deflate` each work alone.
For BGZF, copy `bgzf`,
`deflate`, `io` and `bstr`, and add `.Scheduler` to the application and
the `bgzf` dependency. For BAM, include `seqair` with the same capabilities
as `bgzf`. [Consumer tests](tests/consumer.py) exercise
these configurations in temporary workspaces.

## Performance

The [benchmark suite](bench/README.md) times both library operations and
complete commands. It checks answers before comparing implementations.
See [Perbase at 32 threads alongside Mojo, Goose G3 and three Rust backends](bench/results/2026-12-23/chr20/README.md)
or [compare commands across thread counts](bench/results/2026-12-23/scaling/overview.md).
For byte search, parsing, formatting and equality, see the
[paired tests with Blood’s standard library](bench/results/2026-12-23/bstr/README.md#blood-versus-the-standard-library).

These are median seconds over three interleaved runs on a Ryzen 9 3950X
with 16 cores and 32 logical CPUs. The CPU limits apply to the whole
process. Depth reads the HG00157 chromosome 20 BAM. Merge reads its
20,675,663-row depth TSV. Timings include writing regular files on tmpfs.
The driver checks the decoded TSV length and SHA-256 after each run.

| Command | Blood 1 | Zig 1 | Blood 16 | Zig 16 | Blood 32 | Zig 32 |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| `only-depth` | 4.264 | 4.567 | 0.420 | 0.758 | 0.457 | 0.730 |
| `only-depth -m` | 4.354 | 4.715 | 0.664 | 0.790 | 0.628 | 0.735 |
| `base-depth` | 9.380 | 11.937 | 2.112 | 2.365 | 2.200 | 2.652 |
| `base-depth -m` | 10.596 | 16.735 | 2.214 | 3.080 | 2.195 | 3.145 |
| `merge-adjacent` (BGZF) | 1.783 | 4.027 | 0.951 | 2.907 | 0.920 | 2.718 |
| `merge-adjacent` (plain) | 0.846 | 2.005 | — | — | — | — |

Blood had the lowest median in all 29 settings of the
[eight-build comparison](bench/results/2026-12-23/scaling/current/README.md).
Zig ReleaseFast came second in all 29. All 696 outputs matched.
Plain merge is serial. The same Blood executable also led Zig in
[24 of 24 settings](bench/results/2026-12-23/scaling/short/README.md)
on a 10 Mb BAM, a reference-backed CRAM and a high-depth BAM window.
See [whole-genome results](bench/results/2026-12-23/scaling/updated/README.md)
for timings with the full BAM and null output. These results apply to
the inputs, builds and hardware in the reports.

To test a change, [compare with Zig first](bench/README.md#check-zig-before-starting-a-larger-comparison).
Run with `--require-faster-than Zig` to stop after any report in which
Blood ties or loses at a tested budget.

See [all results](bench/results/README.md) for the 8-thread measurements,
other commands, CPU time, peak memory and additional programs.
Use `make build-fresh` for a clean compiler database. The
[compiler comparison](bench/results/2026-12-23/scaling/compiler/README.md)
shows how this affected timings. The [input guide](bench/fixtures.md)
explains how to reproduce the data.

## Check a change

```sh
make build-fresh   # Use a new compiler database for target/blood-perbase-fresh
make test          # Native release tests
make examples      # Run examples and test the library guides outside this workspace
make integration   # Build the CLI and exercise files, pipes and error handling
make differential  # Compare bstr against Rust bstr 1.13.1 with Cargo
make hts           # Check SAM, BAM, CRAM, indexes and reference files with pysam
make san           # Guarded, address-sanitized and undefined-behavior checks
make san-cli       # Run the CLI fixtures under AddressSanitizer
make san-hts       # Check indexed BAM and CRAM under AddressSanitizer with pysam
make bench         # Compare bstr and Blood's standard library on identical inputs
make bench-bitvec  # Compare set-bit iteration and population count with std.BitSet
make bench-coverage   # Compare endpoint pages, std.BitSet and a flat array
make bench-pileup     # Compare read admission with an eager std.BinaryHeap
make bench-intervals  # Time sorting, index construction and overlap queries
make bench-merge   # Time the complete merge command on generated files
make bench-stages-build  # Build the BAM stage benchmark
make bench-bedcov-build  # Build the three BED index comparisons
make bench-check   # Check Rebar, BED, BAM, thread scaling and report replay
make docs          # Show public declarations and doc comments
make docs-site     # Build an offline, searchable HTML reference
```

`make verify` runs the compiler checks, native tests, examples, CLI fixtures
and documentation checks. See [development notes](docs/development.md) for
optional reference comparisons and a Linux debug-linking workaround.

The HTML builder uses [markdown-it-py](docs/requirements.txt). Install it
in your development environment with `python3 -m pip install -r docs/requirements.txt`
if needed. Run `make docs-site` and open `target/docs/index.html` locally.
Open `target/docs/bench/results/index.html` for the filterable benchmark tables.
Press `/` to search, the arrow keys to select a result and Enter to open it.

## License

[MIT](LICENSE). Keep the package licenses and [attribution](NOTICE) with
source copies.
