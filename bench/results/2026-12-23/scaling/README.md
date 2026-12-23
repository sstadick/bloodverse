# Perbase thread scaling on HG00157 chromosome 20

[All input and language comparisons](overview.md) · [Timing CSV by program](wall.csv)

For the latest builds see [eight implementations at 1, 8, 16 and 32 CPUs](current/README.md)
and the [whole-genome BAM measurements](updated/README.md). The
[comparison with Zig](matched/README.md) covers an intermediate Blood
build with the same CPU limits as the eight-build comparison.

All times are medians of three runs. These are chromosome 20 measurements. Each row uses
the same input, thread budget and expected output across programs. Lower times and
smaller memory figures are better. See the [driver](../../../scaling.py)
and [method](../../../perbase.md#perbase-thread-scaling).

- The machine has a Ryzen 9 3950X with 16 physical cores, 32 logical
  CPUs and 62 GiB of memory. All runs allowed CPUs 0 through 31.
- The BAM contains 15,914,230 alignments from chromosome 20 and retains
  the whole-genome header with 3,366 references. It occupies 852,385,270
  bytes, plus the BAI. No alignment data is distributed here.
- Depth uses `-c 1000000` and the displayed `-t` budget. There are 65
  chromosome 20 chunks plus the empty references. Blood reserves two
  threads for coordination at larger sizes. The four budgets correspond
  to at most 1, 6, 14 and 30 counting workers. The Blood pool width was 32.
- Merge uses the 20,675,663-row TSV from `only-depth`. The 551,523,443
  input bytes match that command's output digest. Compressed merge uses
  `-Z -L 2` and the displayed number of `-T` compression workers. Plain
  merge has no worker option.
- Each command writes a complete regular file on tmpfs. Timing includes
  process startup and closing the output. It excludes computing the
  length and SHA-256 of the decoded TSV. Every timed run must match
  the same expected digest for that workload. The driver warms the input cache by
  hashing the file, rotates budgets and changes program order each round.

These runs compare Blood 0.0.19 at `--opt 3` with two tuned builds from
the sibling projects. Rust R7 uses the experimental `--seqair` option for
`base-depth`. Both comparison binaries are experimental. R7 matches the
`R7-mate-fastpaths` manifest in Rust Perbase's `paper/` directory. G3
matches the candidate in Goose Perbase's `goose-tuning-full.json`,
built with Goose `4602c98`. The reports record the exact executable hashes, command flags,
wall times, user and system CPU times, output sizes and per-run peak RSS.
The thread number is the program's CLI option. For example, a program
can run its own I/O helper even when its depth budget is one.
The [smaller benchmarks](../README.md) used different comparison builds,
a different output destination and a smaller number of regions.

Download the [CSV summary](summary.csv) for per-build times, ranges and peak memory.
For hard CPU limits including I/O helpers, see the [1, 16 and 32 CPU
comparison](pinned/README.md). The [input guide](../../../fixtures.md)
reproduces both BAMs, indexes and merge datasets from the whole alignment.

See [eight programs at 32 threads](full/README.md) for a comparison
with Zig, Mojo, C and other builds of Rust and Goose. The
[NVMe measurements](nvme/README.md) show how file output affects
these numbers. See also the [fresh build comparison](compiler/README.md)
and [merge controls](copy/README.md).

## What changed

The [earlier measurements](baseline/README.md) exposed a stall. At 32
threads a worker could queue only 8.5 MiB of output, while a typical
million-position base-count chunk produced 57 MB. Workers filled their
queues and waited for earlier output. The new [ordered writer](../../../../bins/perbase/parallel.blood)
lets several nearby jobs finish, limits later jobs to a few batches and
reuses buffers. The [pileup counter](../../../../packages/pileup/README.md) can
resolve simple pairs over their overlap. The [TSV reader](../../../../packages/tsv/README.md)
can now consume multiple ordinary records per borrow. These are whole-build
results. The table cannot isolate the contribution of any one change.

| Command | Earlier 1 | Now 1 | Earlier 16 | Now 16 | Earlier 32 | Now 32 | Gain at 32 |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| `only-depth` | 5.437 | 5.094 | 1.276 | 0.723 | 1.262 | 0.672 | 1.88× |
| `only-depth -x` | 5.464 | 5.028 | 1.245 | 0.707 | 1.260 | 0.657 | 1.92× |
| `only-depth -m` | 5.807 | 5.340 | 1.233 | 0.786 | 1.234 | 0.688 | 1.79× |
| `base-depth` | 12.069 | 10.943 | 9.125 | 2.184 | 11.651 | 2.218 | 5.25× |
| `base-depth -m` | 49.653 | 17.725 | 34.645 | 2.835 | 43.785 | 2.730 | 16.04× |
| `merge-adjacent (BGZF)` | 2.411 | 1.887 | 1.646 | 1.049 | 1.557 | 0.952 | 1.63× |
| `merge-adjacent` (plain) | 1.417 | 0.911 | — | — | — | — | — |

The 32-thread `base-depth` processes used 447 MiB for Blood, 5300 MiB for
Rust R7 and 5046 MiB for Goose G3. The earlier Blood build used only
282 MiB at 32 threads. Keeping more output ready costs memory. For plain
base counts on this machine, 16 threads used 401 MiB and took 2.184 s,
compared with 2.218 s at 32. See the linked JSON for the spread across runs.
The output for `base-depth` without `-m` was 3,627,667,791 bytes.
Individual depth (`-n`) was added to the measurement matrix after the first run.

## Counter and number formatting changes

The [Queues build](queues/README.md) included the queue and
mate changes above. The [Decimal build](decimal/README.md) stores differences in 16 bits
and retains exceptional values in a separate 64-bit table. It formats
decimal fields using digit pairs and parses eight-byte numbers in one
word. See the [counter layouts](counters/README.md) and [parser trials](parsing/README.md)
for controlled comparisons. The table below gives whole-build medians.

| Command | Queues 1 (s) | Decimal 1 (s) | Queues 32 (s) | Decimal 32 (s) | Queues 32 (MiB) | Decimal 32 (MiB) |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| `only-depth` | 5.500 | 5.415 | 0.768 | 0.706 | 379.0 | 203.5 |
| `only-depth -x` | 5.477 | 5.317 | 0.772 | 0.653 | 379.5 | 203.8 |
| `only-depth -m` | 5.732 | 5.693 | 0.819 | 0.710 | 445.5 | 270.3 |
| `only-depth -n` | 7.095 | 6.652 | 1.190 | 1.084 | 464.3 | 293.3 |
| `base-depth` | 11.474 | 11.131 | 2.237 | 2.223 | 447.8 | 445.0 |
| `base-depth -m` | 18.392 | 17.586 | 2.799 | 2.721 | 702.0 | 697.5 |
| `merge-adjacent (BGZF)` | 2.010 | 1.943 | 1.116 | 1.016 | 13.3 | 13.3 |
| `merge-adjacent (plain)` | 1.073 | 0.967 | — | — | — | — |

## BAM input changes

The [Readers build](readers/README.md) gives the BGZF decoder a bounded size hint and
inlines six reader functions. Name and tag validation use a range
search for the terminating NUL. The [reader controls](../../../README.md#bam-decoding-and-counting)
compare these choices separately. The rows here compare whole builds.
The TSV-only commands do not read BAM. This build also changed byte
comparison in the merge loop. Each linked report records all three timings.

| Command | Decimal 1 (s) | Readers 1 (s) | Decimal 16 (s) | Readers 16 (s) | Decimal 32 (s) | Readers 32 (s) |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| `only-depth` | 5.415 | 5.057 | 0.747 | 0.740 | 0.706 | 0.677 |
| `only-depth -x` | 5.317 | 5.023 | 0.738 | 0.723 | 0.653 | 0.661 |
| `only-depth -m` | 5.693 | 5.345 | 0.820 | 0.753 | 0.710 | 0.668 |
| `only-depth -n` | 6.652 | 6.265 | 1.196 | 1.164 | 1.084 | 1.090 |
| `base-depth` | 11.131 | 10.944 | 2.183 | 2.168 | 2.223 | 2.200 |
| `base-depth -m` | 17.586 | 17.654 | 2.882 | 2.866 | 2.721 | 2.762 |
| `merge-adjacent (BGZF)` | 1.943 | 2.013 | 1.116 | 1.177 | 1.016 | 1.094 |
| `merge-adjacent (plain)` | 0.967 | 1.039 | — | — | — | — |

## Merging and byte comparison

The current build checks both ends of a long string before comparing
the middle. [TSV traversal](../../../../packages/tsv/README.md#visiting-rows)
finds the first line feed, counts the tabs before it and can copy a short
unquoted row and its terminator in one bounded operation. The
[merge loop](../../../../bins/perbase/merge.blood) keeps a fast path for
four columns in the standard order. Field validation and handling of
noncanonical numbers still use the same rules for all layouts.

| Output | Workers | Readers (s) | Current (s) | Readers / current |
| --- | ---: | ---: | ---: | ---: |
| Plain | Serial | 1.039 | 0.911 | 1.14× |
| BGZF | 1 | 2.013 | 1.887 | 1.07× |
| BGZF | 8 | 1.271 | 1.166 | 1.09× |
| BGZF | 16 | 1.177 | 1.049 | 1.12× |
| BGZF | 32 | 1.094 | 0.952 | 1.15× |

File size also matters. With `-L 2` Blood's BGZF output occupied
126,570,418 bytes. Goose G3 used 116,644,793 bytes and Rust R7 used
116,644,793 to 116,644,824 bytes. Each decoded to the same 551,442,433
bytes. The same level number can select different compression strategies.

See the [compression-level comparison](levels/README.md) for sizes, CPU cost and elapsed times at levels 0 through 9.

## Verified TSV outputs

Every program and thread count matched within each workload. Each row
shows the decoded TSV. The full SHA-256 values appear in the CSV and
raw reports. Fast mode (`-x`) counts whole spans, including skips. Its
output differs from default coverage here.

| Command | Verified runs | Bytes per output | SHA-256 prefix |
| --- | ---: | ---: | --- |
| [only-depth](only.json) | 36 | 551,523,443 | `825dd615bcba2d4e` |
| [only-depth -x](fast.json) | 36 | 551,919,637 | `b075a9a8bd6f7353` |
| [only-depth -m](pairs.json) | 36 | 537,000,071 | `24556d4290684b96` |
| [only-depth -n](individual.json) | 36 | 1,701,666,137 | `a290344e88306c99` |
| [base-depth](base.json) | 36 | 3,627,667,791 | `6f80a996b9ad3161` |
| [base-depth -m](mates.json) | 36 | 3,627,671,504 | `b4e1e41f38b69f5a` |
| [merge-adjacent (BGZF)](merge.json) | 36 | 551,442,433 | `f4a6c210ceaeba1d` |
| [merge-adjacent (plain)](serial.json) | 9 | 551,442,433 | `f4a6c210ceaeba1d` |

## Elapsed seconds

| Command | Threads | Blood | Rust R7 | Goose G3 | Blood speedup vs 1 |
| --- | ---: | ---: | ---: | ---: | ---: |
| [only-depth](only.json) | 1 | **5.094** | 17.180 | 5.384 | 1.00× |
| [only-depth](only.json) | 8 | **1.112** | 9.048 | 1.290 | 4.58× |
| [only-depth](only.json) | 16 | **0.723** | 9.188 | 1.055 | 7.05× |
| [only-depth](only.json) | 32 | **0.672** | 10.341 | 1.052 | 7.58× |
| [only-depth -x](fast.json) | 1 | **5.028** | 15.831 | 5.347 | 1.00× |
| [only-depth -x](fast.json) | 8 | **1.088** | 8.939 | 1.283 | 4.62× |
| [only-depth -x](fast.json) | 16 | **0.707** | 9.278 | 1.012 | 7.11× |
| [only-depth -x](fast.json) | 32 | **0.657** | 10.142 | 1.033 | 7.65× |
| [only-depth -m](pairs.json) | 1 | **5.340** | 17.280 | 5.538 | 1.00× |
| [only-depth -m](pairs.json) | 8 | **1.172** | 8.451 | 1.341 | 4.55× |
| [only-depth -m](pairs.json) | 16 | **0.786** | 9.407 | 1.031 | 6.79× |
| [only-depth -m](pairs.json) | 32 | **0.688** | 9.776 | 1.086 | 7.76× |
| [only-depth -n](individual.json) | 1 | **6.249** | 36.700 | 6.411 | 1.00× |
| [only-depth -n](individual.json) | 8 | **1.312** | 25.015 | 1.906 | 4.76× |
| [only-depth -n](individual.json) | 16 | **1.182** | 25.685 | 1.830 | 5.29× |
| [only-depth -n](individual.json) | 32 | **1.077** | 26.756 | 1.928 | 5.80× |
| [base-depth](base.json) | 1 | **10.943** | 31.703 | 30.399 | 1.00× |
| [base-depth](base.json) | 8 | **2.437** | 6.793 | 6.727 | 4.49× |
| [base-depth](base.json) | 16 | **2.184** | 4.336 | 4.243 | 5.01× |
| [base-depth](base.json) | 32 | **2.218** | 4.490 | 4.384 | 4.93× |
| [base-depth -m](mates.json) | 1 | **17.725** | 36.169 | 35.402 | 1.00× |
| [base-depth -m](mates.json) | 8 | **3.802** | 7.703 | 7.628 | 4.66× |
| [base-depth -m](mates.json) | 16 | **2.835** | 4.842 | 4.859 | 6.25× |
| [base-depth -m](mates.json) | 32 | **2.730** | 4.864 | 4.880 | 6.49× |
| [merge-adjacent (BGZF)](merge.json) | 1 | **1.887** | 6.578 | 4.606 | 1.00× |
| [merge-adjacent (BGZF)](merge.json) | 8 | **1.166** | 4.600 | 4.179 | 1.62× |
| [merge-adjacent (BGZF)](merge.json) | 16 | **1.049** | 4.472 | 4.128 | 1.80× |
| [merge-adjacent (BGZF)](merge.json) | 32 | **0.952** | 4.525 | 4.137 | 1.98× |
| [merge-adjacent (plain)](serial.json) | 1 | **0.911** | 4.621 | 4.125 | 1.00× |

## Peak memory in MiB

Median peak RSS of the process. The output file is separate.

| Command | Threads | Blood | Rust R7 | Goose G3 |
| --- | ---: | ---: | ---: | ---: |
| [only-depth](only.json) | 1 | **7.5** | 66.9 | 17.0 |
| [only-depth](only.json) | 8 | **43.0** | 356.6 | 73.8 |
| [only-depth](only.json) | 16 | **96.2** | 775.7 | 162.8 |
| [only-depth](only.json) | 32 | **204.8** | 1535.6 | 343.2 |
| [only-depth -x](fast.json) | 1 | **7.5** | 67.1 | 17.0 |
| [only-depth -x](fast.json) | 8 | **43.2** | 354.6 | 73.5 |
| [only-depth -x](fast.json) | 16 | **96.5** | 753.6 | 162.8 |
| [only-depth -x](fast.json) | 32 | **204.0** | 1535.0 | 342.8 |
| [only-depth -m](pairs.json) | 1 | **16.5** | 82.0 | 23.2 |
| [only-depth -m](pairs.json) | 8 | **62.5** | 353.0 | 89.8 |
| [only-depth -m](pairs.json) | 16 | **132.9** | 811.5 | 192.0 |
| [only-depth -m](pairs.json) | 32 | **270.3** | 1549.6 | 395.2 |
| [only-depth -n](individual.json) | 1 | **7.2** | 126.9 | 17.0 |
| [only-depth -n](individual.json) | 8 | 150.2 | 742.4 | **73.0** |
| [only-depth -n](individual.json) | 16 | 233.0 | 1703.5 | **162.8** |
| [only-depth -n](individual.json) | 32 | **293.0** | 3413.5 | 342.8 |
| [base-depth](base.json) | 1 | **5.5** | 339.6 | 339.5 |
| [base-depth](base.json) | 8 | **283.5** | 1274.9 | 1232.8 |
| [base-depth](base.json) | 16 | **401.0** | 2658.1 | 2527.2 |
| [base-depth](base.json) | 32 | **446.5** | 5299.8 | 5045.5 |
| [base-depth -m](mates.json) | 1 | **22.8** | 352.6 | 372.0 |
| [base-depth -m](mates.json) | 8 | **309.8** | 1363.5 | 1337.5 |
| [base-depth -m](mates.json) | 16 | **656.2** | 2822.0 | 2715.8 |
| [base-depth -m](mates.json) | 32 | **698.5** | 5561.6 | 5411.0 |
| [merge-adjacent (BGZF)](merge.json) | 1 | **3.2** | 5.0 | 3.5 |
| [merge-adjacent (BGZF)](merge.json) | 8 | **6.0** | 8.9 | 7.5 |
| [merge-adjacent (BGZF)](merge.json) | 16 | **8.2** | 12.8 | 12.0 |
| [merge-adjacent (BGZF)](merge.json) | 32 | **13.5** | 19.2 | 20.8 |
| [merge-adjacent (plain)](serial.json) | 1 | **2.8** | 4.2 | **2.8** |

## CPU seconds

Median user plus system time summed across all threads.

| Command | Threads | Blood | Rust R7 | Goose G3 |
| --- | ---: | ---: | ---: | ---: |
| [only-depth](only.json) | 1 | **5.08** | 24.34 | 5.86 |
| [only-depth](only.json) | 8 | **5.54** | 27.86 | 6.15 |
| [only-depth](only.json) | 16 | **5.79** | 35.95 | 6.76 |
| [only-depth](only.json) | 32 | **7.43** | 74.40 | 8.36 |
| [only-depth -x](fast.json) | 1 | **5.02** | 23.02 | 5.84 |
| [only-depth -x](fast.json) | 8 | **5.42** | 26.37 | 6.09 |
| [only-depth -x](fast.json) | 16 | **5.75** | 34.94 | 6.47 |
| [only-depth -x](fast.json) | 32 | **7.36** | 72.31 | 8.21 |
| [only-depth -m](pairs.json) | 1 | **5.32** | 24.29 | 6.01 |
| [only-depth -m](pairs.json) | 8 | **5.81** | 27.05 | 6.37 |
| [only-depth -m](pairs.json) | 16 | **6.29** | 37.67 | 6.81 |
| [only-depth -m](pairs.json) | 32 | **7.90** | 75.14 | 8.76 |
| [only-depth -n](individual.json) | 1 | **6.24** | 59.90 | 7.89 |
| [only-depth -n](individual.json) | 8 | **6.86** | 62.86 | 7.70 |
| [only-depth -n](individual.json) | 16 | **7.42** | 73.67 | 8.27 |
| [only-depth -n](individual.json) | 32 | **9.19** | 116.72 | 9.88 |
| [base-depth](base.json) | 1 | **10.93** | 35.96 | 34.43 |
| [base-depth](base.json) | 8 | **12.08** | 36.55 | 35.43 |
| [base-depth](base.json) | 16 | **13.01** | 39.21 | 37.23 |
| [base-depth](base.json) | 32 | **13.42** | 54.81 | 51.74 |
| [base-depth -m](mates.json) | 1 | **17.71** | 40.45 | 39.14 |
| [base-depth -m](mates.json) | 8 | **18.70** | 41.01 | 40.05 |
| [base-depth -m](mates.json) | 16 | **19.47** | 43.55 | 42.31 |
| [base-depth -m](mates.json) | 32 | **20.18** | 63.83 | 59.85 |
| [merge-adjacent (BGZF)](merge.json) | 1 | **1.87** | 6.56 | 6.28 |
| [merge-adjacent (BGZF)](merge.json) | 8 | **3.16** | 9.25 | 8.40 |
| [merge-adjacent (BGZF)](merge.json) | 16 | **3.63** | 9.13 | 8.34 |
| [merge-adjacent (BGZF)](merge.json) | 32 | **4.36** | 9.18 | 8.43 |
| [merge-adjacent (plain)](serial.json) | 1 | **0.90** | 4.61 | 4.11 |

## Reproducing a run

Use the [subset script](https://github.com/sstadick/goose-perbase/blob/e84cc768234f3332237c609fe934178eaf46ebb6/bench/subset.py)
on the Perbase paper's coordinate-sorted HG00157 BAM to retain all of
`chr20` from 0 through 64,444,167. Supply indexed input and the two
comparison builds. The script's `--seqair` option only applies to the
experimental Rust build. Output files need enough space for one full TSV.

```sh
make build
peers="--program R7=/path/to/rust-r7 --program G3=/path/to/goose-g3"
opts="--threads 1 8 16 32 --samples 3 --scratch /dev/shm"
python3 bench/scaling.py --command only-depth --input chr20.bam $peers $opts \
  --save target/only.json
python3 bench/scaling.py --command base-depth --input chr20.bam $peers $opts \
  --seqair R7 --save target/base.json
target/blood-perbase only-depth chr20.bam -t 16 -c 1000000 -o target/depth.tsv
python3 bench/scaling.py --command merge-adjacent --input target/depth.tsv $peers $opts \
  --save target/merge.json
python3 bench/scaling.py --report bench/results/2026-12-23/scaling/*.json
```

Add `--mates` for mate resolution. For `only-depth` add `--fast` to
count whole spans or `--individual` to emit one row per position. For
serial merging add `--plain`. The [replay driver](../../../replay.py)
can repeat the entire table with the original output checks. Use a
different `--save` filename for each configuration. For an independent
validation use `--expected` with the uncompressed output hash from the
matching JSON report.
