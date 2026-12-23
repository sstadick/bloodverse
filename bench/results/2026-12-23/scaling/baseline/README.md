# Perbase before queue and counting changes

The first table gives median wall seconds over three runs. Each row uses
the same input, thread budget and expected output across programs. Lower times and
smaller memory figures are better. See the [driver](../../../../scaling.py)
and [method](../../../../perbase.md#perbase-thread-scaling).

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
  the archived reference digest. The driver warms the input cache by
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
The [smaller benchmarks](../../README.md) used different comparison builds,
a different output destination and a smaller number of regions.


This is the initial measurement. The worker queues share a 256 MiB
budget across the window. With 30 workers each slot can queue about
8.5 MiB. A million positions often fill about 57 MB of TSV. Splitting
that space more ways can leave most workers waiting for earlier output.
The one-thread case writes directly, with no queue.

## Elapsed seconds

| Command | Threads | Blood | Rust R7 | Goose G3 | Blood speedup vs 1 |
| --- | ---: | ---: | ---: | ---: | ---: |
| [only-depth](only.json) | 1 | 5.437 | 17.269 | **5.433** | 1.00× |
| [only-depth](only.json) | 8 | 1.332 | 9.156 | **1.304** | 4.08× |
| [only-depth](only.json) | 16 | 1.276 | 9.308 | **1.029** | 4.26× |
| [only-depth](only.json) | 32 | 1.262 | 10.218 | **1.056** | 4.31× |
| [only-depth -x](fast.json) | 1 | 5.464 | 16.146 | **5.332** | 1.00× |
| [only-depth -x](fast.json) | 8 | 1.319 | 8.900 | **1.292** | 4.14× |
| [only-depth -x](fast.json) | 16 | 1.245 | 9.147 | **1.036** | 4.39× |
| [only-depth -x](fast.json) | 32 | 1.260 | 10.000 | **1.060** | 4.34× |
| [only-depth -m](pairs.json) | 1 | 5.807 | 17.113 | **5.663** | 1.00× |
| [only-depth -m](pairs.json) | 8 | 1.383 | 9.004 | **1.350** | 4.20× |
| [only-depth -m](pairs.json) | 16 | 1.233 | 9.257 | **1.054** | 4.71× |
| [only-depth -m](pairs.json) | 32 | 1.234 | 9.989 | **1.092** | 4.71× |
| [base-depth](base.json) | 1 | **12.069** | 32.082 | 31.245 | 1.00× |
| [base-depth](base.json) | 8 | **3.293** | 6.813 | 6.717 | 3.67× |
| [base-depth](base.json) | 16 | 9.125 | 4.329 | **4.269** | 1.32× |
| [base-depth](base.json) | 32 | 11.651 | 4.395 | **4.366** | 1.04× |
| [base-depth -m](mates.json) | 1 | 49.653 | 36.170 | **35.251** | 1.00× |
| [base-depth -m](mates.json) | 8 | 12.643 | 7.693 | **7.658** | 3.93× |
| [base-depth -m](mates.json) | 16 | 34.645 | 4.846 | **4.840** | 1.43× |
| [base-depth -m](mates.json) | 32 | 43.785 | 4.936 | **4.912** | 1.13× |
| [merge-adjacent (BGZF)](merge.json) | 1 | **2.411** | 6.636 | 4.674 | 1.00× |
| [merge-adjacent (BGZF)](merge.json) | 8 | **1.714** | 4.544 | 4.176 | 1.41× |
| [merge-adjacent (BGZF)](merge.json) | 16 | **1.646** | 4.518 | 4.128 | 1.47× |
| [merge-adjacent (BGZF)](merge.json) | 32 | **1.557** | 4.525 | 4.132 | 1.55× |
| [merge-adjacent (plain)](serial.json) | 1 | **1.417** | 4.547 | 4.135 | 1.00× |

## Peak memory in MiB

Median peak RSS of the process. The memory-backed output file is separate.

| Command | Threads | Blood | Rust R7 | Goose G3 |
| --- | ---: | ---: | ---: | ---: |
| [only-depth](only.json) | 1 | **12.8** | 67.1 | 17.5 |
| [only-depth](only.json) | 8 | **60.0** | 363.7 | 73.2 |
| [only-depth](only.json) | 16 | **133.6** | 765.1 | 162.8 |
| [only-depth](only.json) | 32 | **279.1** | 1500.5 | 343.0 |
| [only-depth -x](fast.json) | 1 | **13.0** | 67.1 | 17.0 |
| [only-depth -x](fast.json) | 8 | **59.9** | 376.0 | 73.2 |
| [only-depth -x](fast.json) | 16 | **133.3** | 745.4 | 163.2 |
| [only-depth -x](fast.json) | 32 | **279.2** | 1568.0 | 343.0 |
| [only-depth -m](pairs.json) | 1 | **22.2** | 82.3 | 23.0 |
| [only-depth -m](pairs.json) | 8 | **77.1** | 343.0 | 89.5 |
| [only-depth -m](pairs.json) | 16 | **162.5** | 783.7 | 192.0 |
| [only-depth -m](pairs.json) | 32 | **332.7** | 1571.4 | 395.2 |
| [base-depth](base.json) | 1 | **5.5** | 339.6 | 339.8 |
| [base-depth](base.json) | 8 | **232.6** | 1291.0 | 1232.5 |
| [base-depth](base.json) | 16 | **268.1** | 2695.0 | 2536.0 |
| [base-depth](base.json) | 32 | **281.9** | 5352.1 | 5052.2 |
| [base-depth -m](mates.json) | 1 | **24.0** | 352.2 | 372.0 |
| [base-depth -m](mates.json) | 8 | **249.6** | 1363.4 | 1337.5 |
| [base-depth -m](mates.json) | 16 | **305.1** | 2819.1 | 2715.8 |
| [base-depth -m](mates.json) | 32 | **330.3** | 5580.6 | 5408.8 |
| [merge-adjacent (BGZF)](merge.json) | 1 | **3.2** | 4.8 | 3.5 |
| [merge-adjacent (BGZF)](merge.json) | 8 | **6.0** | 8.9 | 7.5 |
| [merge-adjacent (BGZF)](merge.json) | 16 | **8.0** | 12.2 | 12.0 |
| [merge-adjacent (BGZF)](merge.json) | 32 | **12.8** | 19.4 | 21.0 |
| [merge-adjacent (plain)](serial.json) | 1 | **2.8** | 4.2 | **2.8** |

## CPU seconds

Median user plus system time summed across all threads.

| Command | Threads | Blood | Rust R7 | Goose G3 |
| --- | ---: | ---: | ---: | ---: |
| [only-depth](only.json) | 1 | **5.43** | 24.52 | 5.91 |
| [only-depth](only.json) | 8 | 6.64 | 28.09 | **6.19** |
| [only-depth](only.json) | 16 | 7.05 | 37.15 | **6.58** |
| [only-depth](only.json) | 32 | 8.95 | 74.66 | **8.33** |
| [only-depth -x](fast.json) | 1 | **5.45** | 23.68 | 5.82 |
| [only-depth -x](fast.json) | 8 | 6.61 | 26.31 | **6.11** |
| [only-depth -x](fast.json) | 16 | 7.09 | 34.41 | **6.52** |
| [only-depth -x](fast.json) | 32 | 8.98 | 72.10 | **8.23** |
| [only-depth -m](pairs.json) | 1 | **5.79** | 24.06 | 6.14 |
| [only-depth -m](pairs.json) | 8 | 6.92 | 27.96 | **6.38** |
| [only-depth -m](pairs.json) | 16 | 7.41 | 37.23 | **6.83** |
| [only-depth -m](pairs.json) | 32 | 9.48 | 74.48 | **8.80** |
| [base-depth](base.json) | 1 | **12.06** | 36.31 | 35.20 |
| [base-depth](base.json) | 8 | **15.88** | 36.71 | 35.56 |
| [base-depth](base.json) | 16 | **17.55** | 38.84 | 37.05 |
| [base-depth](base.json) | 32 | **18.33** | 54.80 | 51.45 |
| [base-depth -m](mates.json) | 1 | 49.63 | 40.43 | **39.24** |
| [base-depth -m](mates.json) | 8 | 56.35 | 40.88 | **39.82** |
| [base-depth -m](mates.json) | 16 | 56.69 | 43.87 | **42.31** |
| [base-depth -m](mates.json) | 32 | **58.41** | 63.75 | 60.43 |
| [merge-adjacent (BGZF)](merge.json) | 1 | **2.40** | 6.62 | 6.41 |
| [merge-adjacent (BGZF)](merge.json) | 8 | **3.72** | 9.11 | 8.37 |
| [merge-adjacent (BGZF)](merge.json) | 16 | **4.27** | 9.12 | 8.38 |
| [merge-adjacent (BGZF)](merge.json) | 32 | **4.98** | 9.22 | 8.40 |
| [merge-adjacent (plain)](serial.json) | 1 | **1.40** | 4.54 | 4.12 |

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
python3 bench/scaling.py --report bench/results/2026-12-23/scaling/baseline/*.json
```

For mate resolution add `--mates` to the depth command, for fast depth
add `--fast` to `only-depth` and for serial merging add `--plain`. Use a
different `--save` filename for each configuration. For an independent
validation use `--expected` with the uncompressed output hash from the
matching JSON report.
