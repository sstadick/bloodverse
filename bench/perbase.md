# Measuring blood-perbase

Build [the program](../bins/perbase/README.md) with `make build`. For
comparisons across builds, use `make build-fresh` for an empty compiler
database. Keep the command, CPU limit, input, reference, storage and
output format the same for every candidate.

- [Four depth workloads with six programs](results/2026-12-23/chr20/README.md)
- [Table by command, implementation and threads](results/2026-12-23/scaling/overview.md)
- [Interactive comparison](https://sstadick.github.io/bloodverse/bench/results/index.html#current)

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
operation. See the [direct byte tests](README.md#blood-versus-the-standard-library)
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
