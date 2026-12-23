# Earlier build with ordered output buffers

All times are medians of three runs. These are chromosome 20 measurements. Each row uses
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
The [smaller benchmarks](../../README.md) used different comparison builds,
a different output destination and a smaller number of regions.

These measurements include ordered buffer reuse, overlap masking
for simple pairs, and batched TSV parsing. The [next build](../README.md)
adds the compact coverage counter and the number parser and formatter.
The [compression-level experiment](../levels/README.md) used this
build of Blood Perbase.

## Elapsed seconds

| Command | Threads | Blood | Rust R7 | Goose G3 | Blood speedup vs 1 |
| --- | ---: | ---: | ---: | ---: | ---: |
| [only-depth](only.json) | 1 | 5.500 | 17.772 | **5.432** | 1.00× |
| [only-depth](only.json) | 8 | **1.206** | 9.005 | 1.293 | 4.56× |
| [only-depth](only.json) | 16 | **0.817** | 9.258 | 1.038 | 6.73× |
| [only-depth](only.json) | 32 | **0.768** | 10.069 | 1.082 | 7.16× |
| [only-depth -x](fast.json) | 1 | 5.477 | 15.789 | **5.300** | 1.00× |
| [only-depth -x](fast.json) | 8 | **1.186** | 8.987 | 1.299 | 4.62× |
| [only-depth -x](fast.json) | 16 | **0.799** | 9.520 | 0.997 | 6.85× |
| [only-depth -x](fast.json) | 32 | **0.772** | 10.137 | 1.049 | 7.09× |
| [only-depth -m](pairs.json) | 1 | 5.732 | 17.293 | **5.504** | 1.00× |
| [only-depth -m](pairs.json) | 8 | **1.267** | 8.311 | 1.337 | 4.52× |
| [only-depth -m](pairs.json) | 16 | **0.872** | 8.856 | 1.045 | 6.57× |
| [only-depth -m](pairs.json) | 32 | **0.819** | 10.111 | 1.071 | 7.00× |
| [only-depth -n](individual.json) | 1 | 7.095 | 37.304 | **6.479** | 1.00× |
| [only-depth -n](individual.json) | 8 | **1.455** | 25.191 | 1.971 | 4.88× |
| [only-depth -n](individual.json) | 16 | **1.254** | 25.803 | 1.829 | 5.66× |
| [only-depth -n](individual.json) | 32 | **1.190** | 27.071 | 1.921 | 5.96× |
| [base-depth](base.json) | 1 | **11.474** | 31.217 | 30.802 | 1.00× |
| [base-depth](base.json) | 8 | **2.436** | 6.775 | 6.737 | 4.71× |
| [base-depth](base.json) | 16 | **2.185** | 4.312 | 4.245 | 5.25× |
| [base-depth](base.json) | 32 | **2.237** | 4.337 | 4.355 | 5.13× |
| [base-depth -m](mates.json) | 1 | **18.392** | 35.615 | 34.698 | 1.00× |
| [base-depth -m](mates.json) | 8 | **3.963** | 7.687 | 7.663 | 4.64× |
| [base-depth -m](mates.json) | 16 | **2.950** | 4.821 | 4.862 | 6.23× |
| [base-depth -m](mates.json) | 32 | **2.799** | 4.900 | 4.865 | 6.57× |
| [merge-adjacent (BGZF)](merge.json) | 1 | **2.010** | 6.584 | 4.582 | 1.00× |
| [merge-adjacent (BGZF)](merge.json) | 8 | **1.293** | 4.574 | 4.208 | 1.56× |
| [merge-adjacent (BGZF)](merge.json) | 16 | **1.207** | 4.532 | 4.145 | 1.67× |
| [merge-adjacent (BGZF)](merge.json) | 32 | **1.116** | 4.527 | 4.118 | 1.80× |
| [merge-adjacent (plain)](serial.json) | 1 | **1.073** | 4.627 | 4.148 | 1.00× |

## Peak memory in MiB

Median peak RSS of the process. The output file is separate.

| Command | Threads | Blood | Rust R7 | Goose G3 |
| --- | ---: | ---: | ---: | ---: |
| [only-depth](only.json) | 1 | **13.0** | 67.2 | 17.0 |
| [only-depth](only.json) | 8 | 77.0 | 359.2 | **73.5** |
| [only-depth](only.json) | 16 | 177.8 | 776.1 | **162.5** |
| [only-depth](only.json) | 32 | 379.0 | 1556.3 | **343.5** |
| [only-depth -x](fast.json) | 1 | **13.0** | 67.1 | 17.5 |
| [only-depth -x](fast.json) | 8 | 77.2 | 363.5 | **73.8** |
| [only-depth -x](fast.json) | 16 | 177.5 | 742.6 | **162.8** |
| [only-depth -x](fast.json) | 32 | 379.5 | 1556.2 | **342.5** |
| [only-depth -m](pairs.json) | 1 | **22.5** | 83.2 | 23.2 |
| [only-depth -m](pairs.json) | 8 | 98.5 | 337.0 | **89.2** |
| [only-depth -m](pairs.json) | 16 | 212.4 | 775.8 | **192.0** |
| [only-depth -m](pairs.json) | 32 | 445.5 | 1566.6 | **395.5** |
| [only-depth -n](individual.json) | 1 | **13.0** | 127.1 | 17.0 |
| [only-depth -n](individual.json) | 8 | 184.8 | 719.1 | **73.2** |
| [only-depth -n](individual.json) | 16 | 314.2 | 1644.0 | **162.8** |
| [only-depth -n](individual.json) | 32 | 464.2 | 3155.4 | **343.0** |
| [base-depth](base.json) | 1 | **5.8** | 339.6 | 339.8 |
| [base-depth](base.json) | 8 | **283.5** | 1282.6 | 1232.2 |
| [base-depth](base.json) | 16 | **400.5** | 2683.3 | 2536.8 |
| [base-depth](base.json) | 32 | **447.8** | 5330.2 | 5051.0 |
| [base-depth -m](mates.json) | 1 | **22.8** | 352.3 | 372.0 |
| [base-depth -m](mates.json) | 8 | **308.8** | 1364.7 | 1337.5 |
| [base-depth -m](mates.json) | 16 | **656.5** | 2815.2 | 2717.8 |
| [base-depth -m](mates.json) | 32 | **702.0** | 5616.6 | 5410.0 |
| [merge-adjacent (BGZF)](merge.json) | 1 | **3.2** | 5.0 | 3.5 |
| [merge-adjacent (BGZF)](merge.json) | 8 | **6.0** | 8.4 | 7.5 |
| [merge-adjacent (BGZF)](merge.json) | 16 | **8.5** | 12.7 | 11.8 |
| [merge-adjacent (BGZF)](merge.json) | 32 | **13.2** | 19.9 | 21.0 |
| [merge-adjacent (plain)](serial.json) | 1 | **2.8** | 4.5 | **2.8** |

## CPU seconds

Median user plus system time summed across all threads.

| Command | Threads | Blood | Rust R7 | Goose G3 |
| --- | ---: | ---: | ---: | ---: |
| [only-depth](only.json) | 1 | **5.48** | 25.43 | 5.92 |
| [only-depth](only.json) | 8 | **6.08** | 27.78 | 6.13 |
| [only-depth](only.json) | 16 | 6.66 | 36.04 | **6.62** |
| [only-depth](only.json) | 32 | 8.86 | 73.68 | **8.31** |
| [only-depth -x](fast.json) | 1 | **5.46** | 22.98 | 5.75 |
| [only-depth -x](fast.json) | 8 | **5.97** | 26.33 | 6.11 |
| [only-depth -x](fast.json) | 16 | 6.58 | 36.34 | **6.42** |
| [only-depth -x](fast.json) | 32 | 8.73 | 72.10 | **8.22** |
| [only-depth -m](pairs.json) | 1 | **5.72** | 24.49 | 5.96 |
| [only-depth -m](pairs.json) | 8 | 6.35 | 26.94 | **6.33** |
| [only-depth -m](pairs.json) | 16 | 7.01 | 36.26 | **6.93** |
| [only-depth -m](pairs.json) | 32 | 9.47 | 74.24 | **8.78** |
| [only-depth -n](individual.json) | 1 | **7.09** | 61.11 | 7.96 |
| [only-depth -n](individual.json) | 8 | **7.73** | 63.24 | 7.79 |
| [only-depth -n](individual.json) | 16 | 8.58 | 73.81 | **8.30** |
| [only-depth -n](individual.json) | 32 | 11.13 | 117.48 | **9.94** |
| [base-depth](base.json) | 1 | **11.46** | 35.59 | 34.78 |
| [base-depth](base.json) | 8 | **12.47** | 36.49 | 35.75 |
| [base-depth](base.json) | 16 | **13.61** | 39.35 | 36.93 |
| [base-depth](base.json) | 32 | **13.99** | 55.23 | 52.33 |
| [base-depth -m](mates.json) | 1 | **18.38** | 39.93 | 38.70 |
| [base-depth -m](mates.json) | 8 | **19.57** | 41.05 | 40.12 |
| [base-depth -m](mates.json) | 16 | **20.63** | 43.77 | 42.41 |
| [base-depth -m](mates.json) | 32 | **21.26** | 63.54 | 60.36 |
| [merge-adjacent (BGZF)](merge.json) | 1 | **2.00** | 6.57 | 6.26 |
| [merge-adjacent (BGZF)](merge.json) | 8 | **3.29** | 8.83 | 8.33 |
| [merge-adjacent (BGZF)](merge.json) | 16 | **3.75** | 9.12 | 8.40 |
| [merge-adjacent (BGZF)](merge.json) | 32 | **4.51** | 9.27 | 8.44 |
| [merge-adjacent (plain)](serial.json) | 1 | **1.06** | 4.62 | 4.14 |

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
python3 bench/scaling.py --report bench/results/2026-12-23/scaling/queues/*.json
```

Add `--mates` for mate resolution. For `only-depth` add `--fast` to
count whole spans or `--individual` to emit one row per position. For
serial merging add `--plain`. The [replay driver](../../../../replay.py)
can repeat the entire table with the original output checks. Use a
different `--save` filename for each configuration. For an independent
validation use `--expected` with the uncompressed output hash from the
matching JSON report.
