# Bloodverse

Standalone packages for [Blood](https://blood-lang.org/). Work with bytes,
streams, compression, intervals and genomic files. Each package comes with
a runnable example, tests and a license.

[Documentation](https://sstadick.github.io/bloodverse/) ·
[API reference](https://sstadick.github.io/bloodverse/api.html) ·
[Binaries](bins/README.md) · [Benchmarks](bench/results/README.md)

## Try a package

With [Blood 0.0.19](#get-started) installed, download the
[`bstr` workspace](https://sstadick.github.io/bloodverse/downloads/bstr.zip)
and run its example.

```sh
unzip -q bstr.zip
cd bstr-example
blood run --release example.main
blood test --release
```

## Packages

Each download includes only the selected package and the dependencies
needed to build its example. [Use a package in your own project](docs/packages.md).

| Package | What it does | Direct dependencies | Workspace |
| --- | --- | --- | --- |
| [`bstr`](packages/bstr/README.md) | Search, split, validate and transform arbitrary bytes | None | [ZIP](https://sstadick.github.io/bloodverse/downloads/bstr.zip) |
| [`io`](packages/io/README.md) | Read buffered records and replace files atomically | `bstr` | [ZIP](https://sstadick.github.io/bloodverse/downloads/io.zip) |
| [`tsv`](packages/tsv/README.md) | Stream tabular data with optional quoting and escaping | `bstr`, `io` | [ZIP](https://sstadick.github.io/bloodverse/downloads/tsv.zip) |
| [`opts`](packages/opts/README.md) | Parse flags, values and positional arguments | None | [ZIP](https://sstadick.github.io/bloodverse/downloads/opts.zip) |
| [`bitvec`](packages/bitvec/README.md) | Set ranges of packed bits and visit set positions | None | [ZIP](https://sstadick.github.io/bloodverse/downloads/bitvec.zip) |
| [`radix`](packages/radix/README.md) | Sort by integer keys with stable ordering and reusable scratch space | None | [ZIP](https://sstadick.github.io/bloodverse/downloads/radix.zip) |
| [`intervals`](packages/intervals/README.md) | Sort, merge and query half-open intervals | None | [ZIP](https://sstadick.github.io/bloodverse/downloads/intervals.zip) |
| [`coverage`](packages/coverage/README.md) | Count overlaps and emit runs of equal depth | `bitvec` | [ZIP](https://sstadick.github.io/bloodverse/downloads/coverage.zip) |
| [`deflate`](packages/deflate/README.md) | Compress and decompress DEFLATE, zlib and gzip buffers | None | [ZIP](https://sstadick.github.io/bloodverse/downloads/deflate.zip) |
| [`bgzf`](packages/bgzf/README.md) | Seek by virtual offset and compress ordered blocks in parallel | `deflate`, `io` | [ZIP](https://sstadick.github.io/bloodverse/downloads/bgzf.zip) |
| [`fastx`](packages/fastx/README.md) | Stream FASTA and FASTQ records and build sequence indexes | `bstr`, `io` | [ZIP](https://sstadick.github.io/bloodverse/downloads/fastx.zip) |
| [`faidx`](packages/faidx/README.md) | Retrieve sequence and quality ranges by name and position | `bgzf`, `bstr`, `io` | [ZIP](https://sstadick.github.io/bloodverse/downloads/faidx.zip) |
| [`regions`](packages/regions/README.md) | Read BED intervals and VCF or BCF positions | `bgzf`, `bstr`, `intervals`, `io` | [ZIP](https://sstadick.github.io/bloodverse/downloads/regions.zip) |
| [`seqair`](packages/seqair/README.md) | Read and write SAM and BAM, build and query BAI and CSI | `bgzf`, `bstr`, `io` | [ZIP](https://sstadick.github.io/bloodverse/downloads/seqair.zip) |
| [`pileup`](packages/pileup/README.md) | Visit alignment columns or count bases at each position | `seqair` | [ZIP](https://sstadick.github.io/bloodverse/downloads/pileup.zip) |
| [`cramcodecs`](packages/cramcodecs/README.md) | Decode rANS, arithmetic, FQZComp and Tok3 blocks | None | [ZIP](https://sstadick.github.io/bloodverse/downloads/cramcodecs.zip) |
| [`cramextras`](packages/cramextras/README.md) | Load optional system bzip2 and XZ decoders through a C adapter | `cramcodecs` | [ZIP](https://sstadick.github.io/bloodverse/downloads/cramextras.zip) |
| [`cram`](packages/cram/README.md) | Read and write CRAM 3, build and query CRAI | `bgzf`, `bstr`, `cramcodecs`, `deflate`, `faidx`, `io`, `seqair` | [ZIP](https://sstadick.github.io/bloodverse/downloads/cram.zip) |
| [`alignments`](packages/alignments/README.md) | Read BAM and CRAM through one cursor | `bgzf`, `bstr`, `cram`, `cramcodecs`, `io`, `seqair` | [ZIP](https://sstadick.github.io/bloodverse/downloads/alignments.zip) |

## Get started

The [workspace](workspace.blood) pins [Blood 0.0.19](https://github.com/anomalyco/blood/releases/tag/v0.0.19).
On Linux, install the compiler with the upstream installer.

```sh
installer=$(mktemp)
curl -fsSL https://raw.githubusercontent.com/anomalyco/blood/2d107f137191b2c89b36998034017627a48fbf34/tools/install/install.sh -o "$installer"
sh "$installer" --version 0.0.19
rm "$installer"
export PATH="$HOME/.blood/bin:$PATH"
blood --version
```

To work from source, clone the repository and run a package's tests.

```sh
git clone https://github.com/sstadick/bloodverse.git
cd bloodverse
blood test --release packages/bstr
printf 'ok\nERROR 42\n' | blood run --release lines_example.main
```

The [line filter](examples/lines/main.blood) combines `io` and `bstr` and prints
`ERROR 42`. See the [examples](examples/README.md) for more ways to combine
packages. [Binaries](bins/README.md) have their own build instructions and
command references.

## Development

Run `make verify` to check the workspace or `make docs-site` to build the
offline documentation. See [development](docs/development.md) for prerequisites,
[measurement methods](bench/README.md) for performance checks and
[results](bench/results/README.md) for the raw samples.

## License

[MIT](LICENSE). Keep the package licenses and [attribution](NOTICE) with
source copies. The documentation fonts use the SIL Open Font License.
