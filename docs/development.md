# Working on Bloodverse

A [Blood workspace](../workspace.blood) builds the project. Run commands
from its root. Keep generated files in `target/`.

| Directory | Contents |
| --- | --- |
| `packages/` | [Libraries](../README.md#packages) with a manifest, implementation, tests, usage guide and license |
| `bins/` | [Executables](../bins/README.md) with their own entry points, argument handling and tests |
| `examples/` | [Small programs](../examples/README.md) that combine packages |
| `tests/` | Consumer builds, compatibility checks and end-to-end fixtures |
| `bench/` | [Benchmark drivers](../bench/README.md) and [measurements](../bench/results/README.md) |
| `docs/` | Guides and the searchable site generator |

## Build and test

Use the [pinned toolchain](../README.md#get-started), Clang 16 or newer,
GNU Make and Python 3.10 or newer. During development, target individual
packages and inspect their public interfaces.

```sh
blood test --release packages/bstr
blood test --release packages/io packages/tsv
blood map --sig --docs packages/bstr
blood show bstr.find
python3 tests/consumer.py
```

`make verify` runs compiler checks, native tests, examples, CLI fixtures and
public API checks. The [consumer tests](../tests/consumer.py) run every package
guide's first example in its own workspace. Use
`BLOOD_NO_VERDICT_CACHE=1 blood test --release` for a fresh native test run.

| Command | Scope |
| --- | --- |
| `make differential` | Compare byte strings with the [locked Rust oracle](../tests/differential.py) using Cargo |
| `make san` | Guard pages, AddressSanitizer and UndefinedBehaviorSanitizer |
| `make san-cli` | Command fixtures under AddressSanitizer |
| `make bench-check` | Check benchmark drivers and regenerate tables in memory |
| `make hts`, `make san-hts` | Compare file formats and indexed queries with pysam |

For the last two format checks, install the test dependencies first.

```sh
python3 -m venv target/oracles
target/oracles/bin/python -m pip install -r tests/requirements.txt
make hts san-hts HTS_PYTHON=target/oracles/bin/python
```

## Linux toolchain notes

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

## Adding a package

Create `packages/<name>/` with `package.blood`, sources, native
`*_tests.blood` files, `README.md` and a license. Declare direct
dependencies with sibling paths as in the [io manifest](../packages/io/package.blood).
Request only the capabilities your package uses. Document lifetimes,
ownership and what remains valid on failure.

Include the package in the [catalog](../README.md#packages). Use a
[package guide](../packages/bstr/README.md) as a template. Its first
`blood` example must declare `namespace example` and `pub fn main()`.
The [workspace generator](../tools/standalone.py) uses this example and
`blood pkg info` to create the app, manifests and local dependencies.

Keep relative links inside the package and its dependencies so the guide
also works in a downloaded workspace. Add the expected package set, input
and output to [the consumer tests](../tests/consumer.py). For examples
that read stdin, include a run command in `run_example`. Supply any binary
input as a small generated fixture through `example_input`.

## Adding a binary

Give the program its own `bins/<name>/` directory. Declare its entry point,
dependencies and capabilities in `package.blood`. Keep command-line policy
in the binary, and expose reusable operations through packages. Document
how to build it and supply a minimal invocation with expected output.

Add a row to the [binary directory](../bins/README.md). The workspace
and site discover programs under `bins/*`. Use the first heading in the
binary's README for its display name. Include its integration checks in
`make verify`.

## Measuring changes

Compare the standard library, custom implementations and end-to-end
workloads on the same inputs. Keep slower cases in the results. Use
`@budget` tests for loops that promise zero allocations or implicit copies.
For isolated compiler state, use the [fresh build helper](../tools/fresh.py).

```sh
python3 tools/fresh.py benchmarks.main -o target/bench-fresh
make bench
make bench-bitvec
make bench-intervals
```

See the [benchmark guide](../bench/README.md) for workload definitions,
saved samples and comparisons across builds.

## Publishing the site

Install [markdown-it-py](requirements.txt) in a virtual environment and
build the searchable site. Opening `target/docs/index.html` works offline.

```sh
python3 -m venv target/docs-env
target/docs-env/bin/python -m pip install -r docs/requirements.txt
target/docs-env/bin/python docs/build.py
python3 tests/consumer.py --archives target/docs/downloads
```

The builder checks internal links, source lines and API documentation. It
creates a ZIP per package under `target/docs/downloads/`. The last command
opens each archive in a separate directory and runs its example.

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
export NODE_PATH="$PWD/target/site-tests/node_modules"
node tests/site.cjs
```

To check a deployment with the same suite, pass the published root URL.
This also requests the linked reports and samples.

```sh
node tests/site.cjs https://sstadick.github.io/bloodverse/
```
