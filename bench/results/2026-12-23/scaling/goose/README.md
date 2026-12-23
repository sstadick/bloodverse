# Perbase on the eight CPUs used for the Goose comparisons

These jobs use logical CPUs 0 through 7 on the Ryzen 9 3950X. Each depth
command reads the same 109,209,558-byte BAM as the [earlier Goose benchmarks](https://github.com/sstadick/goose-perbase/blob/e84cc768234f3332237c609fe934178eaf46ebb6/bench/README.md).
Its 2,241,960 records cover `chr20:[10000000,20000000)` and its header
retains all 3,366 references. Depth uses `-c 1000000` throughout. The
compressed `base-depth` cases use `-Z -T 4 -L 2` in addition to the
listed `-t` budget. The TSV for `merge-adjacent` has 20,675,663 data rows
from the full chromosome. Plain merging runs serially.

The [driver](../../../../scaling.py) measures three rounds in rotating
order. All outputs are regular files on tmpfs. Every run must pass the
archived decoded TSV digest for that workload. The current Rust build
matches the archived Rust executable by SHA-256. The current Goose build
is the [nightly build](../ports/README.md#executables), which differs
from the three older Goose builds. See also the [full CPU comparison](../ports/README.md)
and [reference-free CRAM](../free/README.md).

All 135 files matched the archived digest for their command. Blood
had the lowest median time in each of the 15 settings. At eight threads
`base-depth` took 0.483 seconds. With `-m` it took 0.591 seconds, compared
with 1.445 for Goose and 18.667 for Rust 1.4.1. The [tuned Rust
R7 measurements](../README.md) use a different implementation of this
operation and a larger input.

Only `only-depth` without additional flags has four- and six-thread
results here. The earlier reports used several thread counts for that
command. The [1, 8, 16 and 32 thread runs](../ports/README.md) allow the
programs to use all CPUs.

## Elapsed seconds

| Command | Threads | Blood | Rust | Goose | Blood speedup vs 1 |
| --- | ---: | ---: | ---: | ---: | ---: |
| [only-depth](only.json) | 1 | **0.704** | 4.763 | 0.932 | 1.00× |
| [only-depth](only.json) | 4 | **0.363** | 2.894 | 0.479 | 1.94× |
| [only-depth](only.json) | 6 | **0.232** | 2.134 | 0.312 | 3.04× |
| [only-depth](only.json) | 8 | **0.190** | 2.282 | 0.265 | 3.71× |
| [only-depth -x](fast.json) | 1 | **0.690** | 5.105 | 0.879 | 1.00× |
| [only-depth -x](fast.json) | 8 | **0.181** | 2.203 | 0.258 | 3.82× |
| [only-depth -m](pairs.json) | 1 | **0.731** | 5.297 | 0.950 | 1.00× |
| [only-depth -m](pairs.json) | 8 | **0.193** | 2.207 | 0.268 | 3.78× |
| [base-depth](base.json) | 1 | **1.584** | 8.174 | 4.882 | 1.00× |
| [base-depth](base.json) | 8 | **0.483** | 5.021 | 1.291 | 3.28× |
| [base-depth -m](mates.json) | 1 | **2.227** | 55.742 | 5.376 | 1.00× |
| [base-depth -m](mates.json) | 8 | **0.591** | 18.667 | 1.445 | 3.77× |
| [base-depth (BGZF)](compressed.json) | 1 | **1.808** | 8.253 | 4.726 | 1.00× |
| [base-depth (BGZF)](compressed.json) | 8 | **0.559** | 4.884 | 1.355 | 3.23× |
| [merge-adjacent (plain)](serial.json) | 1 | **0.895** | 4.408 | 4.070 | 1.00× |

## Peak memory in MiB

Median peak RSS of the process. The output file is separate.

| Command | Threads | Blood | Rust | Goose |
| --- | ---: | ---: | ---: | ---: |
| [only-depth](only.json) | 1 | **7.2** | 63.8 | 15.5 |
| [only-depth](only.json) | 4 | **15.2** | 98.2 | 25.8 |
| [only-depth](only.json) | 6 | **29.0** | 157.5 | 46.2 |
| [only-depth](only.json) | 8 | **38.5** | 224.8 | 66.8 |
| [only-depth -x](fast.json) | 1 | **7.0** | 64.1 | 15.5 |
| [only-depth -x](fast.json) | 8 | **42.2** | 204.5 | 66.8 |
| [only-depth -m](pairs.json) | 1 | **9.0** | 65.2 | 17.0 |
| [only-depth -m](pairs.json) | 8 | **52.5** | 245.5 | 75.8 |
| [base-depth](base.json) | 1 | **5.5** | 474.0 | 159.5 |
| [base-depth](base.json) | 8 | **286.2** | 2164.1 | 911.2 |
| [base-depth -m](mates.json) | 1 | **7.2** | 473.8 | 169.0 |
| [base-depth -m](mates.json) | 8 | **266.2** | 2148.6 | 969.2 |
| [base-depth (BGZF)](compressed.json) | 1 | **6.5** | 475.6 | 160.8 |
| [base-depth (BGZF)](compressed.json) | 8 | **278.8** | 2140.5 | 912.7 |
| [merge-adjacent (plain)](serial.json) | 1 | 3.0 | 4.0 | **2.5** |

## CPU seconds

Median user plus system time summed across all threads.

| Command | Threads | Blood | Rust | Goose |
| --- | ---: | ---: | ---: | ---: |
| [only-depth](only.json) | 1 | **0.69** | 5.49 | 0.99 |
| [only-depth](only.json) | 4 | **0.75** | 5.50 | 0.96 |
| [only-depth](only.json) | 6 | **0.77** | 6.48 | 1.00 |
| [only-depth](only.json) | 8 | **0.82** | 8.61 | 1.07 |
| [only-depth -x](fast.json) | 1 | **0.68** | 6.33 | 0.94 |
| [only-depth -x](fast.json) | 8 | **0.79** | 8.19 | 1.05 |
| [only-depth -m](pairs.json) | 1 | **0.72** | 6.49 | 1.01 |
| [only-depth -m](pairs.json) | 8 | **0.84** | 8.27 | 1.11 |
| [base-depth](base.json) | 1 | **1.57** | 11.43 | 5.47 |
| [base-depth](base.json) | 8 | **1.89** | 13.02 | 5.70 |
| [base-depth -m](mates.json) | 1 | **2.21** | 59.01 | 5.98 |
| [base-depth -m](mates.json) | 8 | **2.52** | 61.01 | 6.31 |
| [base-depth (BGZF)](compressed.json) | 1 | **2.75** | 14.51 | 7.95 |
| [base-depth (BGZF)](compressed.json) | 8 | **2.63** | 15.09 | 7.46 |
| [merge-adjacent (plain)](serial.json) | 1 | **0.88** | 4.40 | 4.06 |

## Earlier Goose and Rust measurements

These are the archived medians in seconds. The links point to the
original JSON reports. The input, Rust binary, CPU mask, flags and
decoded output digest match the corresponding new measurements.
Output storage, compiler versions and system load can affect timings.
Use the new interleaved runs above for direct comparisons.

| Archived report | Threads | Rounds | Goose build | Goose s | Rust s |
| --- | ---: | ---: | --- | ---: | ---: |
| [only-depth](https://github.com/sstadick/goose-perbase/blob/e84cc768234f3332237c609fe934178eaf46ebb6/bench/results/only-depth-scaled-paper-t1.json) | 1 | 3 | `c4022444` | 1.089 | 5.339 |
| [only-depth](https://github.com/sstadick/goose-perbase/blob/e84cc768234f3332237c609fe934178eaf46ebb6/bench/results/only-depth-scaled-paper-t4.json) | 4 | 3 | `c4022444` | 0.684 | 2.904 |
| [only-depth](https://github.com/sstadick/goose-perbase/blob/e84cc768234f3332237c609fe934178eaf46ebb6/bench/results/only-depth-scaled-paper-t6.json) | 6 | 3 | `c4022444` | 0.583 | 2.130 |
| [only-depth](https://github.com/sstadick/goose-perbase/blob/e84cc768234f3332237c609fe934178eaf46ebb6/bench/results/only-depth-scaled-paper-t8.json) | 8 | 3 | `c4022444` | 0.581 | 2.286 |
| [only-depth -x](https://github.com/sstadick/goose-perbase/blob/e84cc768234f3332237c609fe934178eaf46ebb6/bench/results/only-depth-scaled-paper-fast-t8.json) | 8 | 3 | `c4022444` | 0.574 | 2.232 |
| [only-depth -m](https://github.com/sstadick/goose-perbase/blob/e84cc768234f3332237c609fe934178eaf46ebb6/bench/results/only-depth-scaled-paper-mates-t8.json) | 8 | 3 | `c4022444` | 0.590 | 2.224 |
| [base-depth](https://github.com/sstadick/goose-perbase/blob/e84cc768234f3332237c609fe934178eaf46ebb6/bench/results/current-paper-t1.json) | 1 | 7 | `9467d281` | 5.877 | 8.476 |
| [base-depth](https://github.com/sstadick/goose-perbase/blob/e84cc768234f3332237c609fe934178eaf46ebb6/bench/results/current-paper-t8.json) | 8 | 7 | `9467d281` | 3.073 | 5.430 |
| [base-depth -m](https://github.com/sstadick/goose-perbase/blob/e84cc768234f3332237c609fe934178eaf46ebb6/bench/results/current-paper-mates-t8.json) | 8 | 3 | `9467d281` | 3.645 | 18.849 |
| [base-depth (BGZF)](https://github.com/sstadick/goose-perbase/blob/e84cc768234f3332237c609fe934178eaf46ebb6/bench/results/current-paper-bgzf-t8.json) | 8 | 3 | `9467d281` | 3.047 | 4.913 |
| [merge-adjacent (plain)](https://github.com/sstadick/goose-perbase/blob/e84cc768234f3332237c609fe934178eaf46ebb6/bench/results/merge-chr20.json) | 1 | 3 | `8d4944e9` | 4.501 | 4.916 |

## Reproduction

Use the [same inputs as the port comparison](../ports/README.md#reproduction)
and give the entire process tree eight physical cores. Check the numbering
on the local host. The replay driver uses the available CPUs.

```sh
make build
taskset -c 0-7 python3 bench/replay.py bench/results/2026-12-23/scaling/goose/*.json \
  --data chr20-10mb.bam --data depth.tsv --scratch /dev/shm --out target/repeated-goose \
  --program Rust=/path/to/perbase --program Goose=/path/to/goose-perbase
```
