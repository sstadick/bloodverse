# Measuring Bloodverse

Run from the repository root. Compare implementations on the same data.
Check correctness before timing, report the slower cases and repeat
measurements on the target CPU before making a performance claim.

The [benchmark index](results/README.md) links the reports and raw samples.
The offline documentation also includes filterable comparisons.
Run `make docs-site` and open `target/docs/bench/results/index.html`.
Use **Link to view** to bookmark the selected programs, metric, thread
budget and filters. For example, append `#current?threads=32` to the file
URL for the 32-CPU chromosome 20 measurements. **Time ranges overlap**
shows only cases where the selected programs’ minimum-to-maximum
elapsed time ranges intersect. Those rows include both ranges beneath
the medians. **Save CSV** exports visible rows at full precision,
including these ranges for the selected pair.

The December reports cover [byte strings and TSV merging](results/2026-12-23/bstr/README.md),
[thread scaling](results/2026-12-23/scaling/overview.md)
and [coverage and depth](results/2026-12-23/README.md). See the
[22 December baseline](results/2026-12-22/README.md) for bit vectors,
intervals and earlier byte string and merge results. Recompute byte string
and merge tables with `python3 bench/summary.py bench/results/2026-12-23/bstr`.

## Blood versus the standard library

```sh
make bench
make bench-build
python3 bench/report.py --save target/before.tsv
# Edit the library and rebuild
make bench-build
python3 bench/report.py --baseline target/before.tsv --save target/after.tsv
```

The [Blood driver](bytes.blood) uses `--opt 3` and generated in-memory
inputs. Each pair checks matching results, doubles the repetition count
until either batch takes about 2 ms, and alternates execution order across
11 samples. The clock runs around a whole batch. The input slice start
and output pass through `black_box` to keep the work inside the loop.

The report divides batch medians by the repetition count. A `std/bstr`
ratio above 1 favors `bstr`. The optional baseline column reports the
percentage change in `bstr` time, so positive means slower. Names, lengths
and check values must agree. Use `--fail-above 15` with `--baseline` for
a local 15% slowdown threshold. CI checks the results without timing thresholds.
A single noisy run is rarely decisive.

The pairs compare specific operations on their common input domain. For
example, line data uses LF or CRLF, decimal data contains whole unsigned
fields and the UTF-8 workloads include valid and malformed data. Replacement
checks the full result first. The timed operations take the same prevalidated
ASCII string, produce an owned result with `bstr.replace` or `std.text.replace`
and return its length. Both select the same source with a black-boxed index.
Long scans, early hits and short inputs can have different winners.
The same newline locations drive forward and reverse byte search. The
two- and three-delimiter cases compare `bstr.memchr2` and `bstr.memchr3`
with `std.bytes.find_byte2` and `std.bytes.find_byte3`. Fixed short
patterns and longer strings also run in both directions.

The 64 KiB comparisons place a single mismatch at the start, middle or
end and include an equal pair to measure the complete scan.
Variable equality workloads make 2,048 comparisons per timed call, with
random offsets and lengths up to 16, 64 or 256. The `equal-var` cases use
matching values. The `mixed-var` cases include equal values, a mismatch
on the first or last byte, and unequal lengths. The size column gives the
backing buffer size. The check counts equal pairs.

The [number writer](write.blood) compares `bstr.push_u64` and
`std.bytes.Bytes.push_u64`. Each timed call writes 2,048 unsigned integers
into a cleared buffer with room for all the digits. There is one workload
per decimal width, and a shuffled mix. The size column counts bytes of
output. The driver checks the complete output before and after timing.

The [coordinate benchmarks](coordinates.blood) write 2,048 pairs of
decimal integers with a tab between the fields. `adjacent` writes a
position and its successor with a reusable `bstr.DecimalCursor`.
`range` supplies both endpoints to `bstr.push_pair`. The `runs` case
uses `DecimalCursor.pair` to append a sequence of intervals, with
occasional jumps in the mixed-width workload. Each compares
against two calls to `Bytes.push_u64` and one to `push_byte`. The inputs
include seven-, eight- and nine-digit numbers and a mixture of widths.

The [interner benchmarks](names.blood) assign IDs by first occurrence
to 4,096 names with 16, 2,048 or 4,096 distinct values. The three widths
are 16, 39 and 64 bytes. The longer names share a prefix. Both the
`bstr.Interner` and `std.Map<str, u32>` paths reuse storage, validate
UTF-8 when a name is new and return the sum of IDs. The driver checks
every distinct ID and key after timing. A batch reads
64, 156 or 256 KiB.

## Bit vectors

```sh
make bench-bitvec
taskset -c 7 python3 bench/report.py --library bitvec --save target/flags.tsv
```

The [driver](bitvec/main.blood) compares `bitvec.BitVec` with
`std.BitSet` on one million bits with set-bit spacings 1, 2, 64 and
4096. It alternates two masks that differ at the last bit. Before the
11 timed rounds it checks both results against independently calculated
sums or counts. The size column is packed input bytes.

`ones` sums indices. A compiler can simplify that calculation for a full
word. `gather` sums seeded 32-bit values at those indices, a closer model
of reading depth changes. `count` measures the population count alone.
Neither building the masks nor generating the values is timed.

## Intervals and sorting

```sh
make bench-intervals
taskset -c 7 python3 bench/report.py --library intervals --save target/ranges.tsv
```

The [driver](intervals/main.blood) uses generated 16-byte records from
eight references, with random, tied or ordered starts. It alternates
implementations over nine rounds. Input generation and restoring the
unsorted vector are outside the clock. Each sort checks the complete
output. Read the baseline column according to the workload.

| Workload | Bloodverse | Baseline |
| --- | --- | --- |
| `key`, `reuse` | Stable `radix` by start, with fresh or preallocated scratch | `std.slice.sort_by_key` by start |
| `sort` | `intervals.sort` by all four fields | `std.slice.sort_unstable` in the same order |
| `build` | Sort and construct `intervals.Index` | Sort only with `std` |
| `query` | Query the existing index | Full scan checking each record for overlap |

The lookup times divide the batch by 256 independent queries and include
summing the tags of matching records. Query width, nesting and density
affect the result. A direct scan can be cheaper for a single query if
the index has to be built first.

### BED queries

[Biofast](https://github.com/lh3/biofast) exercises loading, sorting and
indexing one BED file and answering queries from another. The
[driver](biofast.py) reads the two original Biofast v1 BED files, runs
the comparison in both directions and verifies every result against a
known output hash. Supply the directory containing `ex-anno.bed` and
`ex-rna.bed`, plus any compatible two-argument comparison binaries.

```sh
make bench-bedcov-build
target/bedcov loaded.bed queries.bed
target/bedcov loaded.bed queries.bed --block
target/bedcov loaded.bed queries.bed --tree
python3 bench/biofast.py --data /path/to/biofast-data-v1 --cpu 7 \
  --scratch /dev/shm --out target/biofast --program Goose=/path/to/bedcov_goose
python3 bench/scaling.py --report target/biofast/*.json
```

The default Blood program builds a cumulative profile per sequence.
`Block` uses the same binary with `--block` for the block index. `Tree`
selects the implicit interval tree with `--tree`. The output lists
the first three query fields, the number of hits and the union length
inside that query. Each program writes the same five fields to a
temporary file through stdout. Loading, parsing, indexing, querying,
formatting and writing are all timed.

## Interval coverage

`make bench-coverage` adds sorted intervals to axes of 1,000,000 and
2,097,152 positions, covering the direct and paged paths. It checks the run boundaries and depths against two alternatives. One
clears and scans a flat array. The other uses `std.BitSet` to remember
changed positions. The [driver](coverage/main.blood) reports median
nanoseconds over 15 trials in rotating order, including reset and run
traversal. Input generation and sorting are outside the clock. The
clustered series starts intervals in 10,000 positions near the center.
The spread series uses the entire axis. Workload names record axis size,
layout and interval count.

## Pileup depth limits

`make bench-pileup` compares [pileup.Store.admit](../packages/pileup/README.md#optional-depth-limit)
with an eager `std.BinaryHeap<std.Reverse<u32>>`. Both paths read the
same sorted starts and ends, keep reads that end exactly at the current
start and materialize a decision per read. The library marks records in
the store. The comparison writes a separate Boolean array, removing
expired ends at each new position and pushing each admitted end.
The [driver](admission/main.blood) compares all decisions before timing
and after each pair of runs.

```sh
make bench-pileup-build
taskset -c 7 python3 bench/report.py --library pileup --save target/pileup.tsv
```

Each operation admits records for one whole region. Each fixture contains
200,000 spans. The bytes column counts two 32-bit coordinates per span.
The generator draws lengths from 75 through 225 using the same seed.
The suffix is the depth limit. Limits of 64, 512 and 100,000 exercise
both frequently binding and loose limits.

| Fixture | Starts | Length multiplier |
| --- | --- | ---: |
| `spread` | One every four positions | 1 |
| `groups` | Four per position | 1 |
| `dense` | 32 per position | 1 |
| `long` | One per position | 100 |

Each timing is the median of 11 alternating trials. Input generation,
store construction and per-record verification are outside the timer.
Both paths reuse allocated space. See the [BAM stages](#bam-decoding-and-counting)
for times that include input, parsing and counting.

## Compare other implementations

[`bench/direct.blood`](direct.blood) also speaks Jaiverse's command and
checksum protocol. On Linux with Python 3.11+, point the wrapper at
[Jaiverse](https://github.com/sstadick/jaiverse/tree/main/bench) and
[goose-bstr](https://github.com/sstadick/goose-bstr). Select a permitted
CPU with `taskset -pc $$`. These examples use CPU 7.

```sh
make bench-build
python3 bench/siblings.py --jaiverse ../jaiverse \
  --goose ../goose-projects/gooseverse/packages/goose-bstr \
  --cpu 7 --boundary --samples 0 --output target/verify.csv
```

That checks Blood against the driver's expected checksums, including
boundary cases. For five-way timing, build the peer executables in the
Jaiverse checkout using its [benchmark guide](https://github.com/sstadick/jaiverse/blob/main/bench/README.md).

```sh
python3 bench/siblings.py --jaiverse ../jaiverse \
  --goose ../goose-projects/gooseverse/packages/goose-bstr \
  --cpu 7 --peers jai rust goose mojo --samples 5 --sample-ms 6 \
  --output target/comparison.csv
```

To isolate a code change, save your original executable with
`cp target/bench target/before`. After rebuilding, include
`--variant before=target/before` in the timing command. You can supply
several saved executables and omit `--peers` to measure only Blood builds.
The CSV names each build and the JSON records the executable hashes.
Keep separate source snapshots for older variants.

The wrapper uses temporary symlinks and checks peer hashes from
`target/compare/build.json` in Jaiverse. Each driver gets the same source
bytes, needle and operation. Its native clock excludes I/O and setup.
Prepared searches reuse a finder. One-shot search, counting and iterators
include pattern setup. The Blood driver specializes the timing loop for each
operation and black-boxes input views on each iteration. Checksum verification
includes the timed repetitions.
The external driver rotates engines, saves raw batch times and records
binary, fixture and source hashes in JSON. Use a fresh output path per run.

## Repeated searches and short records

The [Rebar adapter](rebar/main.blood) implements the memchr benchmark
protocol. It uses `memchr` and its reverse and multi-byte variants on each
remaining slice. One-shot substring counts repeat `find`. Prebuilt counts
reuse a `Finder`. Two multi-pattern models search lists of patterns.
Every timed sample performs the whole operation. Input parsing and sample
serialization are outside the timer.

Start with the same peer build as above. Use a local clone of
[memchr 2.8.3](https://github.com/BurntSushi/memchr/tree/5fdb40c054e1fff359a2f7bdf7f87a13b34b465d).
The [wrapper](memchr.py) adds Blood to Jaiverse's engine registry in memory.
The driver exports the pinned fixtures to temporary storage. It verifies
189 operations on 96 fixtures for every selected implementation before
timing. Each operation has up to 50 ms of warmup, 100 ms for measurements
and a 20,000-iteration cap. Use `--rounds 0` for verification alone.

```sh
make bench-rebar-build
python3 bench/memchr.py --jaiverse ../jaiverse --memchr /path/to/memchr \
  --cpu 7 --peers jai rust memchr goose mojo --rounds 3 --output target/rebar
```

For a separate pass over 14,972 dictionary records, extract `in.gz`
from [find-memchr](https://github.com/gsauthof/find-memchr/tree/6b0e99b54c9b60b9aaf615d33437a8139162524f).
The runner scans each line and finds its first pipe.

```sh
make bench-build
gzip -dc /path/to/find-memchr/in.gz >target/aspell-records
python3 bench/siblings.py --jaiverse ../jaiverse \
  --goose ../goose-projects/gooseverse/packages/goose-bstr \
  --cpu 7 --peers jai rust goose mojo --records target/aspell-records \
  --samples 9 --sample-ms 50 --output target/records.csv
```

## Earlier Goose comparisons

The [Zigverse history](results/2026-11-26/zig/README.md) shows the three
November checkpoints and two queue comparisons. Run `python3 bench/zig_archive.py`
to verify the samples against the December workloads.

The [Goose compiler study](results/2026-11-26/README.md) includes raw
measurements for both byte strings and Perbase. Recalculate the medians
and check the common workload and output identities with
`python3 bench/goose_archive.py`. The two reports identify separate
compiler builds. See the [current runs](results/README.md) for direct
comparisons across languages.

## Perbase thread scaling

See the [input guide](fixtures.md) to reproduce the chromosome 20 BAMs,
indexes and TSV merge inputs from the paper's alignment.

Open the [wall time overview](results/2026-12-23/scaling/overview.md)
for a table of commands and thread counts with one column per program.
Run `python3 bench/overview.py` to regenerate it from the saved
measurements. Use `--csv` for the same figures in [spreadsheet
form](results/2026-12-23/scaling/wall.csv). This keeps separate series
for the different datasets, builds and output methods. The `threads`
column is the requested budget, while `logical_cpus` counts the CPUs
available to the process and its helpers.

Run `python3 bench/overview.py --write` to refresh both files and the
[detailed CSV](results/2026-12-23/scaling/summary.csv) with CPU time,
peak memory, build hashes, ranges and output sizes. Use `--check` to
verify all three against the saved measurements without rerunning the
programs. This check is part of `make bench-check`.

The [scaling driver](scaling.py) changes one thread budget at a time.
It runs each program to completion, including startup, parsing and
writing a regular output file, with GNU time collecting user CPU, system CPU
and peak RSS. It then hashes the decoded TSV and removes the temporary
output. BGZF decompression for this check is outside the timer. Every
program and every thread count must return the same bytes.

Use at least as many populated chunks as workers. Keep the chunk size
and affinity constant across thread counts. On Linux with GNU time,
select a scratch directory large enough for one output file. The commands
below use tmpfs. Choose another path when the output would fill tmpfs.

```sh
make build
peers="--program Rust=../perbase/target/release/perbase --program Goose=../goose-projects/goose-perbase/build/goose-perbase"
python3 bench/scaling.py --input reads.bam --command only-depth $peers \
  --threads 1 8 16 32 --scratch /dev/shm --save target/only-scaling.json
python3 bench/scaling.py --input reads.bam --command base-depth $peers \
  --threads 1 8 16 32 --scratch /dev/shm --save target/base-scaling.json
python3 bench/scaling.py --input depth.tsv --command merge-adjacent $peers \
  --threads 1 8 16 32 --scratch /dev/shm --save target/merge-scaling.json
python3 bench/scaling.py --report target/*-scaling.json
```

Depth uses `-t` with `-c 1000000` by default. Supply `--mates` for `-m`,
`--fast` for `only-depth -x`, `--individual` for `only-depth -n` or `--reference ref.fa` for an indexed
external reference. For compressed depth supply `--bgzf-workers 2` for
`-Z -T 2 -L 2`. This holds compression workers fixed while varying the
depth budget. Merge compression uses `-Z -T N -L 2`. Plain merge
has no worker setting, so `--plain` runs a single serial configuration.
Use `--expected SHA256` when an independent output digest is available.
For a Rust build with the experimental Seqair backend, add `--seqair Rust`
only to `base-depth` runs.

By default all budgets can schedule on all available CPUs. A program
may use extra threads for I/O, decoding or output. The reported thread
number is the CLI option. Divide total CPU seconds by wall seconds to
estimate average busy CPUs. For a separate CPU-limited run, add `--pin`.
This restricts each subprocess to the first N logical CPU IDs allowed by
the current mask, including its helpers. Check CPU and core IDs with
`lscpu -e=CPU,CORE` before interpreting the results.

Each timing file records flags, CPU affinity, program and input hashes,
individual times, memory, sizes and checksums. `--resume` continues a
matching interrupted run with the same arguments. For a fresh experiment
choose a new output file. The default is three rounds. Thread budgets rotate
across rounds. Each engine runs first once per budget in a three-engine,
three-round comparison. With more programs than rounds, the driver
spreads the starting positions across the list. Run
`python3 bench/thread_tables.py target/{only,base,merge}-scaling.json`
to print the three Markdown tables for a matching set of executables,
thread policy and machine. Links in the generated tables assume that the
Markdown document and JSON reports share a directory.

For a spreadsheet or a separate plot, add `--csv`. The export gives
one row per report, thread budget and executable with median and range,
CPU seconds, peak RSS, speedup, output sizes and the input, output and
executable hashes. A blank file size denotes a null-device measurement.

```sh
python3 bench/thread_tables.py --csv target/*-scaling.json > target/thread-results.csv
```

### Replay a saved table

The [replay driver](replay.py) reads one or more completed Perbase reports,
matches local data by byte length and SHA-256, checks adjacent indexes and
recreates the command options, budgets and expected output. It uses the
current Blood build. Pass any comparison binaries explicitly. Matching
program labels retain engine-specific options such as `--seqair` for R7.
The new reports record the new host, affinity and executable hashes.

```sh
make build
runs=bench/results/2026-12-23/scaling
python3 bench/replay.py "$runs"/*.json --data chr20.bam --data depth.tsv \
  --scratch /dev/shm --out target/repeat
python3 bench/thread_tables.py target/repeat/*.json
```

Select individual reports to repeat just those commands. For CRAM, add
another `--data` with the matching FASTA. Add `--samples 1` for a short
check. Use `--resume` after an interruption with the same options. Each
saved comparison in a single replay must have a distinct filename.

### Check Zig before starting a larger comparison

Use `--require-faster-than Zig` to stop at the first report where
Blood ties or exceeds Zig’s median elapsed time at any thread count.
The replay runs reports in argument order. Put the shortest or most
important comparison first. Both programs must use the same options
and produce the expected TSV. A failed time comparison returns status
1 and leaves the full report available for inspection. Omit the option
to finish every report regardless of relative performance.

```sh
make build-fresh
runs=bench/results/2026-12-23/scaling/current
data=target/hg00157
python3 bench/replay.py "$runs/only.json" "$runs/base.json" "$runs/merge.json" \
  --blood target/blood-perbase-fresh --program Zig=/path/to/zig-perbase \
  --require-faster-than Zig --data "$data/chr20.bam" --data "$data/depth.tsv" \
  --scratch /dev/shm --out target/check-zig
```

The [input guide](fixtures.md) describes the two files. The
[recorded comparison](results/2026-12-23/scaling/current/README.md)
uses CPU limits of 1, 8, 16 and 32 and checks every timed file. Use
`--resume` with the same binaries to reuse a completed report. A
replay checks the result again on resume. To collect fresh timings,
select a new results directory.

### Compare two builds

The [comparison driver](compare.py) accepts two reports or two directories.
Each JSON file in the second directory selects the file with the same name
in the first. The selected program defaults to `Blood`. It must keep one
executable identity within each suite. Both sides must match on command
flags, dataset, output bytes and digest, CPU, affinity, filesystem type,
output mode and repetitions. Peers may differ between runs, so a replay
with Blood alone works.

```sh
python3 bench/compare.py "$runs" target/repeat
python3 bench/compare.py "$runs/base.json" target/repeat/base.json \
  --fail-above 10 --rss-above 20
```

Positive percentages mean more time or resident memory. The second
example exits with status 1 if a median time increased by over 10% or
median peak RSS increased by over 20%. Neither limit is enabled by
default. Hardware state, background work, filesystem mounts and the
timing harness itself can change between runs. Repeat borderline cases.

To check one command against Zig first, put both programs in the same
report. This compares the same input, CPU limits and decoded output.
The `--against` option accepts any program label from that run.

```sh
make build-fresh
python3 bench/scaling.py --blood target/blood-perbase-fresh \
  --program Zig=/path/to/zig-perbase --command only-depth \
  --input target/hg00157/chr20.bam --threads 1 16 32 --pin \
  --samples 3 --scratch /dev/shm --save target/only-vs-zig.json
python3 bench/compare.py target/only-vs-zig.json --against Zig --fail-above 0
```

This example exits with status 1 if Blood has a slower median at any
tested CPU limit. The overlap column shows whether the fastest to
slowest time ranges intersect. Check the raw samples when they do.
Pass a directory in place of a file to check multiple commands at once.

### Large outputs and target windows

Use `--bed regions.bed` with a depth command to restrict the run to
particular coordinates. The report records the BED file’s size and hash.
Supply the BED to the [replay driver](replay.py) as another `--data` file.

A full alignment file can produce a TSV much larger than the storage
available for benchmarking. With `--discard` the driver first runs every
program at every budget once through a streaming digest and checks the
byte length and SHA-256. It saves those validation passes in `checks`.
The timed repetitions run the same command with stdout redirected to
the null device. They include tabular formatting. The driver records
time and memory for each repetition and performs no hashing in that
phase. This is a separate experiment from the regular-file benchmarks.

```sh
python3 bench/scaling.py --command base-depth --input whole.bam \
  --threads 1 16 32 --discard --save target/large.json
```

For BGZF output, `--discard` decodes the full stream during the initial
checks. The timed runs include compression. Keep the regular file mode
to measure file size and check every repetition. The [table generator](thread_tables.py)
keeps the two timing methods in separate tables.

### Queue sizes

Use the same executable under multiple labels to isolate one change.
`--channel LABEL=GB` forwards `-C` to just one label on a depth command.

```sh
python3 bench/scaling.py --command base-depth --input reads.bam \
  --program Small=target/blood-perbase --channel Small=0.008 \
  --threads 16 32 --scratch /dev/shm --save target/queues.json
```

## Compare earlier algorithms

The [control builder](controls/previous.py) restores one implementation
in a temporary copy of the current workspace. It runs `patch` with
fuzzy matching disabled. Each build starts with a new compiler database.
Keeping the rest of the sources and the workspace manifest fixed helps
isolate a change. For example, adding a separate benchmark to the
workspace changed the Perbase machine code with Blood 0.0.19 even when
the application had no dependency on that benchmark. The [compiler
comparison](results/2026-12-23/scaling/compiler/README.md) also found
timing differences between new and existing compiler stores.

To compare [admission decisions](#pileup-depth-limits) by themselves, run

```sh
python3 bench/controls/previous.py eager pileup
python3 tools/fresh.py admission_bench.main -o target/bench-pileup
taskset -c 7 target/previous-pileup-eager > target/pileup-earlier.tsv
taskset -c 7 python3 bench/report.py --library pileup \
  --baseline target/pileup-earlier.tsv --save target/pileup.tsv
```

To compare substring search, run

```sh
python3 bench/controls/previous.py scans bytes
python3 tools/fresh.py benchmarks.main -o target/bench
python3 bench/siblings.py --jaiverse ../jaiverse \
  --goose ../goose-projects/gooseverse/packages/goose-bstr \
  --cpu 7 --variant earlier=target/previous-bytes-scans --output target/bytes-control.csv
```

The second argument also accepts `perbase` or `stages` for end-to-end
and pipeline measurements. Each output is named `target/previous-PROGRAM-STEP`.
These builds keep later changes in other parts of the library. Check
the printed executable hash when comparing against an archived build.

## Profile-guided optimization

Training uses five short runs to tell the compiler which branches and
calls are common. Test it on a different interval. The [build helper](../tools/build_pgo.py)
needs Blood, Clang with its profiling runtime and a matching
`llvm-profdata`. It selects the versioned tool for the Clang on `PATH`
when available. Use `--llvm-profdata llvm-profdata-18` to select it
explicitly.

Start with a small indexed BAM, or limit a larger file with a BED as in
this example. The helper temporarily stores the entire `only-depth` TSV
on disk. Use a new output directory each time.

```sh
mkdir -p target
printf 'chr1\t1000000\t11000000\n' > target/train.bed
python3 tools/build_pgo.py HG00157.final.bam target/profile --bed target/train.bed
```

The training starts with `only-depth`, `base-depth` and `base-depth -m`
using a depth budget of one. The two `merge-adjacent` runs read the
result of `only-depth`. One emits plain TSV, the other uses BGZF at
level 2 with one worker. The script merges the LLVM profiles and builds
two regular `--opt 3` binaries in the same temporary compiler store.
It checks the length and SHA-256 of the training TSV from all three builds.

| File under `target/profile/` | Use |
| --- | --- |
| `control` | Unprofiled program |
| `blood-perbase` | Program built with the merged profile |
| `perbase.profdata` | LLVM profile for the training runs |
| `build.json` | Compiler details, flags, CPU, input and output hashes |

The following example uses [the chromosome 20 window](fixtures.md)
as a separate test set. Repeat with the other commands before using
the profiled build by default. Regenerate profiles after source changes.

```sh
python3 bench/scaling.py --command only-depth --input target/hg00157/window.bam \
  --blood target/profile/control --program Profile=target/profile/blood-perbase \
  --threads 1 16 32 --pin --scratch /dev/shm --save target/profile/only.json
```

## BAM decoding and counting

The [stage benchmark](stages/main.blood) measures how much time each
path takes before TSV formatting. Use a coordinate-sorted BAM with a
matching index. [The driver](stages.py) needs pysam for the independent
reference pass and GNU time for peak RSS. A saved report can be read
with the Python standard library.

```sh
make bench-stages-build
python3 bench/stages.py --input reads.bam --cpu 7 --save target/stages.json
python3 bench/stages.py --report target/stages.json
```

To compare the block reader with [libdeflate](controls/libdeflate.c),
install its development headers and library. This optional control accepts
the standard 18-byte BGZF header. It verifies each raw stream, uncompressed
length and CRC. It does not parse BAM records. Repeat `--blocks-control`
to add another program with the same `blocks FILE` interface. Use
`--program Label=PATH` to compare another build on all five stages.

```sh
cc -O3 bench/controls/libdeflate.c -ldeflate -o target/libdeflate-blocks
target/libdeflate-blocks --version
python3 bench/stages.py --input reads.bam --cpu 7 \
    --blocks-control libdeflate=target/libdeflate-blocks --save target/controls.json
```

The [reader controls](controls/readers.py) build four isolated copies
under `target/`. `Clean` rebuilds the unmodified sources. Each of the
three other copies differs from Clean in one respect.
`Bstr` uses `bstr.find_byte` on a slice for BAM names and string tags.
`NoHint` omits the decoded size hint for BGZF. `Auto` leaves inlining
of the buffer, frame and parser functions to the compiler. The script checks each
substitution against the current source and leaves the checkout intact.

```sh
python3 bench/controls/readers.py
python3 bench/stages.py --input reads.bam --cpu 7 \
    --program Clean=target/stages-clean --program Bstr=target/stages-bstr \
    --program NoHint=target/stages-nohint \
    --program Auto=target/stages-auto --blocks-control libdeflate=target/libdeflate-blocks \
    --save target/reader-comparison.json
```

| Stage | Work included | Check |
| --- | --- | --- |
| `blocks` | Sequential BGZF decoding, checksums and framing | Total uncompressed bytes from Python gzip |
| `records` | Stream and validate BAM records | Sum of mapped spans from pysam |
| `indexed` | Fetch one million bases per job and clip overlaps | Same span sum |
| `runs` | Add coverage endpoints and visit runs | Sum of run lengths times depth |
| `pileup` | Accumulate base counts, deletions and skips | Sum of raw depth |

The span sum includes reference skips and excludes unmapped reads.
Each clipped interval contributes its length only once across chunks.
These times are cumulative. Indexed and sequential reads use different
access patterns, so subtracting adjacent times gives only a rough estimate
of the cost of a stage.

## Perbase depth

```sh
make build
target/oracles/bin/python bench/depth.py --command only-depth \
  --program Rust=../perbase/target/release/perbase \
  --program Goose=../goose-projects/goose-perbase/build/goose-perbase \
  --save target/depth.json
```

The [depth driver](depth.py) uses [pysam](../tests/requirements.txt) to
generate coordinate-sorted BAMs with the same CIGAR patterns on four
references of a million positions each. The spread and cluster cases have
200,000 reads per reference. Cluster starts lie within the first 10,000
positions. Sparse has 2,000 reads per occupied reference and another
512 empty references. Use `--bam PATH` to supply existing indexed files
or `--cram PATH --reference FASTA` for a local CRAM.

For generated CRAM, pass `--cram-version 3.1` or `--cram-version 3.0`.
Inputs use a local indexed repeating reference, reads matching its frame
apart from controlled mismatches, and similar clipping and indel patterns.
The sparse CRAM case uses short empty references. Each program receives
the same `-r` argument. These fixtures differ from the default BAMs, so
the two tables compare implementations within a format. Only the synthetic
generator needs pysam. Use `--command base-depth`
to measure per-base counts. Adding `--mates` enables `-m` and generates
paired 150-base reads with equal numbers of overlapping and disjoint pairs.

The driver checks exact output digests across executables, then times
complete processes with output sent to the null device. It rotates
execution order and runs five trials each at thread budgets one and six.
Pass `--threads` repeatedly for other budgets. Peak resident memory comes
from a separate execution through GNU time on Linux. The saved JSON
includes input and executable hashes, sample times and CPU affinity.
To check the recorded digests and print the [depth measurements](results/2026-12-23/README.md), run

```sh
d=bench/results/2026-12-23
python3 bench/depth_summary.py "$d"/*-depth.json "$d/mates.json" "$d/tiny.json"
```

## Reference-free CRAM output

[The conversion driver](cram_writer.py) measures reading BAM, encoding
CRAM 3.1 and writing a regular file. It needs Linux, GNU time and
[pysam](../tests/requirements.txt). Select one allowed CPU and a scratch
directory with room for one output. The example uses the small
[BAM from Seqair](https://github.com/sstadick/seqair/blob/6da4be2d59f87c0e076e7cfc8b2f561fe6909396/tests/data/test.bam).
The input may also be a local BAM with the
[supported alignments](../packages/cram/README.md#write-reference-free-cram).

```sh
make cram-example
target/oracles/bin/python bench/cram_writer.py --cpu 7 --scratch /dev/shm \
    --input ../seqair/tests/data/test.bam --samtools "$(command -v samtools)" \
    --save target/encode.json
python3 bench/cram_writer.py --report target/encode.json
```

Both converters write reference-free files with a target of 10,000
records per slice. After each run the driver uses HTSlib to read the
file. It hashes the reference dictionary and every SAM record, retaining
row order, sorting auxiliary fields and normalizing CIGAR operations.
The hash must match the original BAM. Validation time is excluded.
The [writer tests](../tests/cram_output.py) separately check binary fields,
tag order, long CIGARs and random access.

Use `--levels 0 2 6` to select a subset of levels and `--samples N` to
change the five-run default. Omit `--samtools` to measure Blood alone
or add `--program Label=PATH` for a build with the same CLI as the Blood
example. Levels are specific to each encoder. Compare size, time and
peak RSS together.

## Perbase merge-adjacent

```sh
make bench-merge
taskset -c 7 python3 bench/merge.py --save target/plain.json \
  --compare ../zig-projects/zigverse/zig-out-fast/bin/zig-perbase \
  --compare ../perbase/target/release/perbase \
  --compare ../goose-projects/goose-perbase/build/goose-perbase
taskset -c 4-7 python3 bench/merge.py --bgzf-input --workers 4 --level 2 \
  --compare ../zig-projects/zigverse/zig-out-fast/bin/zig-perbase \
  --save target/compressed.json
```

The [process benchmark](merge.py) generates sorted input with every row
distinct, runs of seven and one run spanning the file. It hashes expected
output during generation and checks the decoded output of each executable
before timing it. Wall time includes process start, file reads, parsing,
merging and writes to the null device. Commands rotate in each timed round.
Default settings are one million rows and seven rounds.

`--bgzf-input` uses independently encoded zlib blocks. `--workers N` enables
BGZF output with `-Z -T N`. Supply `--compare PATH` more than once to add
engines. `--rows` and `--samples` change workload size and repetitions.
Saved JSON includes all durations, worker settings, CPU affinity and output
and binary digests.

### Merge controls

The [merge controls](controls/merge.py) rebuild the optimized application
in temporary workspaces. One keeps the current source unchanged. The
others change a single choice in the [merge loop](../bins/perbase/merge.blood).
They use `bstr.equal` in place of `std.bytes.eq` for the reference name,
copy ordinary lines and LF separately, or keep the general column mapping
for every row. The reference-name choice is specific to the complete
operation. See the [direct byte tests](#blood-versus-the-standard-library)
for equal and different strings of other lengths.

```sh
make build
python3 bench/controls/merge.py
python3 bench/scaling.py --command merge-adjacent --plain --pin \
  --input depth.tsv --scratch /dev/shm --samples 5 --save target/merge-controls.json \
  --program Clean=target/merge-control --program Bstr=target/merge-bstr \
  --program TwoWrites=target/merge-writes --program Mapped=target/merge-mapped
```

For compressed output replace `--plain` with `--threads 1 16 32` and give
the report a fresh filename. CPU affinity applies to all threads in each
process, including the coordinator.
