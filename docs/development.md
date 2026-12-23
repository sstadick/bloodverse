# Working on Bloodverse

Run commands from the root of the [workspace](../workspace.blood). All
packages live in this repository. The Blood toolchain builds the libraries
and commands locally. The optional [CRAM system decoder](../packages/cramextras/README.md)
uses a small C loader compiled as part of the build.

## Layout

- `packages/<namespace>/` contains each library's manifest, implementation,
  native `*_tests.blood` files, guide and license. Dependencies use sibling
  paths so a group of directories can be copied intact to another workspace.
- `bins/` owns command-line options, validation and application policy.
- `examples/` contains small executables with checked output.
- `tests/` contains consumers, compatibility checks and end-to-end fixtures.
- [`tools/standalone.py`](../tools/standalone.py) copies a library and its
  dependencies into a new workspace with a runnable guide example.
- `bench/` owns measurement code and [dated results](../bench/README.md).
  Local binaries, reference builds and scratch outputs go in `target/`.

The layout takes the single workspace from
[Mojoverse](https://github.com/sstadick/mojoverse), the `packages/` and
`bins/` split and library boundaries from
[Gooseverse](https://github.com/sstadick/gooseverse), and portable source
copies and direct workload comparisons from
[Jaiverse](https://github.com/sstadick/jaiverse).

## Build and test

Use the [pinned toolchain](../README.md#get-started), Clang 16 or newer,
GNU Make and Python 3.10 or newer. Tested on x86-64 Linux with Clang 18.
Use Python 3.11+ for the optional Jaiverse driver.

```sh
blood test --release packages/bstr
blood test --release packages/io packages/tsv
blood test --release packages/deflate packages/bgzf
blood test --release packages/seqair packages/faidx packages/pileup
blood test --release bins/perbase
make verify
make san san-cli
make differential
```

`make verify` includes `blood check` and `blood lint`, builds the programs,
runs the library tests and README examples, checks public documentation
and tests the CLI. The [CI workflow](../.github/workflows/ci.yml) additionally
runs the Rust comparison, sanitizers, optimized benchmark checks and
indexed BAM and CRAM queries. The separate documentation build verifies
local links, anchors and source lines.
`make san` uses guard pages, ASan and UBSan in separate runs. For a fresh
native run, use `BLOOD_NO_VERDICT_CACHE=1 blood test --release`.

On Linux, LeakSanitizer reports 72 KiB queue allocations in Blood 0.0.19
when a process exits after starting the native task pool. A test containing
only `provide { std.tasks.PoolTasks } { assert std.tasks.Tasks.width() > 0 }`
reproduces the initial allocation. Running `std.tasks.par_for_chunks_mut`
on four elements in a standalone application can also leave a Linux
telemetry sample in progress at exit. `make san`, `make san-cli` and `make san-hts` use
[three LeakSanitizer suppressions](../tests/lsan.supp) for those two
runtime queue initialization frames and the telemetry sampler. Application
leak checks stay enabled. The CLI checks use separate sanitizer exit codes
so an expected input error cannot mask a sanitizer failure.
Run `BLOOD_NO_VERDICT_CACHE=1 blood test --release --asan` without
the suppressions when retesting a compiler update.

The Linux 0.0.19 development linker can report a TLS relocation mismatch
against the prebuilt standard library. Use `blood run --release` or set
`BLOOD_CPU=generic` on the affected command, for example
`BLOOD_CPU=generic blood run bytes_example.main`. Keep benchmark builds
on the same CPU target when comparing results. See
[Blood issue 59](https://github.com/anomalyco/blood/issues/59) and
[issue 82](https://github.com/anomalyco/blood/issues/82).

### Repeating a build

The routine `make build` uses the workspace's compiler store. For an
isolated performance test run `make build-fresh`. This builds
`target/blood-perbase-fresh`, prints its SHA-256 and removes the
temporary compiler database. It leaves the regular build and existing
store in place. The [helper](../tools/fresh.py) also accepts other
entry points. It uses the same `--opt 3` setting.

```sh
make build-fresh
python3 tools/fresh.py benchmarks.main -o target/bench-fresh
python3 tools/fresh.py perbase.main --lto thin -o target/perbase-thin
```

On the comparison machine, Blood 0.0.19 produced different machine
code with a new database and with the one used throughout development.
Build all candidates the same way and record hashes. The
[build comparison](../bench/results/2026-12-23/scaling/compiler/README.md)
checks how that affected full commands. For a separate training pass,
see [profile-guided optimization](../bench/README.md#profile-guided-optimization).
It builds a matched pair and checks the output on the training interval.

## Compatibility checks

[`tests/differential.py`](../tests/differential.py) builds a locked Rust
`bstr` 1.13.1 oracle with Cargo and a Blood snapshot program. It compares
each record byte-for-byte, including offset sequences, split pieces, owned
transforms, scalar boundaries, UTF-8 errors and repaired output. The corpus
includes every zero-, one- and two-byte input, seeded binary and Unicode
inputs, truncations, long needles and dense false positives. The first run
may need to download the locked Rust dependencies. They are test-only.

Check exported names against sibling libraries or run reference Perbase
executables on the valid fixtures when those projects are available.
Substitute your checkout paths. The name check detects missing entry points.
Signatures and ownership follow Blood's conventions. For Jai, the check
compares public functions and maps overloaded `next` functions to cursor
methods. Blood uses tuples for indices and UTF-8 chunks. The Jai loop
expansion has no direct Blood equivalent.

```sh
python3 tests/api.py \
  --goose ../goose-projects/gooseverse/packages/goose-bstr \
  --mojo ../mojo-projects/mojoverse/packages/mojo-bstr \
  --jai ../jaiverse/modules/bstr

make build
python3 tests/merge.py --compare ../perbase/target/release/perbase \
  --compare ../goose-projects/goose-perbase/build/goose-perbase
python3 tests/only.py --compare ../perbase/target/release/perbase \
  --compare ../goose-projects/goose-perbase/build/goose-perbase
python3 tests/base.py --compare ../perbase/target/release/perbase \
  --compare ../goose-projects/goose-perbase/build/goose-perbase \
  --compare-bgzf ../goose-projects/goose-perbase/build/goose-perbase
python3 tests/bgzf.py --compare ../perbase/target/release/perbase \
  --compare ../goose-projects/goose-perbase/build/goose-perbase
```

The plain and compressed checks generate their own files. The BGZF checks
build members with zlib, check individual block boundaries, compare decoded
records and test damaged data, atomic replacement and output order with
different worker counts.

[`tests/base.py`](../tests/base.py) checks a separate Python expansion
of each CIGAR operation and all nine mate strategies. Supply `--compare-bgzf`
for an engine that supports BGZF references and zero cache capacity.
The local Rust 1.4.1 program produced incorrect bases from compressed
references and worker panics with a zero-size cache, despite an exit
code of zero. Those two cases use the original sequence and Goose.

The `check_mixed_ties` case repeats three same-name reads seven times.
Their CIGARs are `3M`, `3M` and `1M1D1M`, with mapping qualities
20, 0 and 10. The insertion order matters for `IUPAC`. The check
uses explicit calls and the independent oracle because Rust can give
a [different answer](../bins/perbase/README.md#mate-resolution).

Two optional checks run the other ports’ own suites against Blood.
The [Goose suite](https://github.com/sstadick/goose-perbase/blob/e84cc768234f3332237c609fe934178eaf46ebb6/tests/run.py)
needs its test dependencies, a Rust Perbase executable and GNU time.
The Zig suite uses samtools. Pass paths to the sibling checkouts and
tools available locally.

```sh
make build-fresh
python3 ../zig-projects/zigverse/tests/depth.py target/blood-perbase-fresh "$(command -v samtools)"
python3 ../goose-projects/goose-perbase/tests/run.py \
  --goose target/blood-perbase-fresh --perbase ../perbase/target/release/perbase
```

[`tests/hts.py`](../tests/hts.py) uses pysam as an independent reference.
It creates indexed BAM and FASTA files, compares indexed ranges on plain
and BGZF data and verifies that VCF and BCF site selection agree on
both depth commands. Use `--compare PATH` to include another Perbase
executable in the site checks. Supply `--bam PATH` one or more times
to include local coordinate-sorted BAMs with matching indexes. These
dependencies are only needed for the optional comparisons.

```sh
python3 -m venv target/oracles
target/oracles/bin/python -m pip install -r tests/requirements.txt
make hts HTS_PYTHON=target/oracles/bin/python
make san-hts HTS_PYTHON=target/oracles/bin/python
target/oracles/bin/python tests/hts.py --bam reads.bam
```

[CRAM checks](../tests/cram.py) use the same pysam environment. The
[optional decoder checks](../tests/system_codecs.py) in `make hts` and
`make san-hts` need Python's `bz2` and `lzma` modules and the corresponding
shared libraries. They also test missing entry points on Linux.
`make hts` generates seven CRAM layouts, compares full records and tags, and
checks both depth commands. For each file it rebuilds the CRAI without FASTA,
compares the entries to HTSlib and reruns shuffled queries in both readers.
Tests also cover damaged files, unsorted records and empty indexes.
[Writer tests](../tests/cram_writer.py) in `make verify` independently
parse the CRAM frames, decompress blocks and check CRCs and counters.
[Writer interoperability tests](../tests/cram_output.py) in `make hts` and
`make san-hts` ask HTSlib to read and index reference-free output, then
repeat the range and depth checks on files produced by Blood.
To compare additional files, use `python3 tests/cram.py --fixture IN.cram REF.fa`.
Use `--compare PATH` to add another Perbase executable. HTSCodecs is
optional for the [separate entropy checks](../packages/cramcodecs/README.md).

## Publishing the site

The [documentation workflow](../.github/workflows/pages.yml) builds and checks
the same files as `make docs-site`. After the link checks pass on `main`, it
publishes only `target/docs/` to [GitHub Pages](https://sstadick.github.io/bloodverse/).
Pull requests build the documentation without deploying it. To republish,
run the workflow on `main` from [Actions](https://github.com/sstadick/bloodverse/actions/workflows/pages.yml).
Generated files stay out of Git.

## Optional browser checks

The [site test](../tests/site.cjs) opens the generated documentation in
offline Chromium at desktop and phone widths. It exercises keyboard
navigation, every benchmark and metric, raw-report links, saved filters
and CSV downloads. With Node.js and npm available, install Playwright in
the ignored build tree and run the test.

```sh
make docs-site
npm install --prefix target/site-tests playwright@1.64.1
target/site-tests/node_modules/.bin/playwright install chromium
NODE_PATH="$PWD/target/site-tests/node_modules" node tests/site.cjs
```

## Adding a library

Keep the first `blood` example in its README runnable as `namespace example`
with an entry point of `example.main`. The [standalone generator](../tools/standalone.py)
uses that snippet and the public manifest metadata. Add the expected
package set, stdin and stdout to the [consumer tests](../tests/consumer.py).

Keep the package usable with its direct dependencies. Decide which views
are borrowed, which values own buffers, and what a failure leaves behind.
Document those choices at the API and in the package guide. Request only
the capabilities the package uses.

For hot paths, start with a straightforward reference and representative
inputs. Measure standard-library code, custom implementations and the full
application where possible. Keep slower cases in the results. Use `@budget`
test helpers for loops that promise zero allocations or implicit copies.
Cover boundary cases and malformed inputs. See the
[benchmark guide](../bench/README.md) for reproducible comparisons.

```sh
blood map --sig --docs packages/bstr
blood show bstr.find
blood show bstr.parse_u64
```
