# Perbase on reference-free CRAM 3.1

The 40,871,998-byte CRAM contains the [same 10 Mb chromosome 20 interval](../ports/README.md)
as the BAM and [external-reference CRAM](../cram/README.md). The original
file uses HTSlib's `no_ref=1` option. No reader needs a FASTA. Unlike
the external-reference comparison, this `base-depth` table uses the
default output without the reference column. The uncompressed results
match the BAM runs byte for byte.

All 32 logical CPUs are available. Each program uses the indicated
`-t` budget with `-c 1000000`. The [driver](../../../../scaling.py)
measures complete output to a regular file on tmpfs, then checks its
size and SHA-256. Values are medians of three interleaved rounds. Rust
and Goose use the same [executables](../ports/README.md#executables)
as the other 10 Mb reports.

Blood had the lowest median in the eight comparisons. At 16 threads
`only-depth` took 0.201 s and `base-depth` took 0.747 s. Increasing to
32 took 0.231 and 0.757 s, respectively. Most of the work falls within
ten adjacent chunks, so additional workers have limited opportunity to
share it.

All 72 results match their [BAM counterparts](../goose/README.md).
`only-depth` wrote 83,935,154 bytes and `base-depth` wrote 569,956,346
bytes. Each report includes the full digest.

## Elapsed seconds

| Command | Threads | Blood | Goose | Rust | Blood speedup vs 1 |
| --- | ---: | ---: | ---: | ---: | ---: |
| [only-depth](only.json) | 1 | **0.986** | 2.627 | 6.398 | 1.00× |
| [only-depth](only.json) | 8 | **0.257** | 0.682 | 2.702 | 3.84× |
| [only-depth](only.json) | 16 | **0.201** | 0.579 | 2.975 | 4.91× |
| [only-depth](only.json) | 32 | **0.231** | 0.700 | 3.740 | 4.26× |
| [base-depth](base.json) | 1 | **2.977** | 6.630 | 9.642 | 1.00× |
| [base-depth](base.json) | 8 | **0.781** | 1.779 | 5.424 | 3.81× |
| [base-depth](base.json) | 16 | **0.747** | 1.418 | 5.706 | 3.98× |
| [base-depth](base.json) | 32 | **0.757** | 1.508 | 7.664 | 3.93× |

## Peak memory in MiB

Median peak RSS of the process. The output file is separate.

| Command | Threads | Blood | Goose | Rust |
| --- | ---: | ---: | ---: | ---: |
| [only-depth](only.json) | 1 | **13.8** | 33.2 | 209.1 |
| [only-depth](only.json) | 8 | **71.9** | 153.8 | 584.2 |
| [only-depth](only.json) | 16 | **127.6** | 303.8 | 759.2 |
| [only-depth](only.json) | 32 | **156.3** | 476.0 | 966.2 |
| [base-depth](base.json) | 1 | **19.5** | 177.0 | 620.5 |
| [base-depth](base.json) | 8 | **350.0** | 994.0 | 2275.8 |
| [base-depth](base.json) | 16 | **517.3** | 1663.2 | 3646.2 |
| [base-depth](base.json) | 32 | **565.5** | 1711.5 | 7054.7 |

## CPU seconds

Median user plus system time summed across all threads.

| Command | Threads | Blood | Goose | Rust |
| --- | ---: | ---: | ---: | ---: |
| [only-depth](only.json) | 1 | **0.97** | 2.69 | 7.53 |
| [only-depth](only.json) | 8 | **1.14** | 3.01 | 9.08 |
| [only-depth](only.json) | 16 | **1.25** | 3.97 | 17.40 |
| [only-depth](only.json) | 32 | **1.55** | 4.91 | 52.66 |
| [base-depth](base.json) | 1 | **2.96** | 7.25 | 13.00 |
| [base-depth](base.json) | 8 | **3.52** | 7.83 | 14.86 |
| [base-depth](base.json) | 16 | **3.79** | 9.22 | 17.13 |
| [base-depth](base.json) | 32 | **3.98** | 9.71 | 21.62 |

## Earlier Goose and Rust measurements

These are the archived medians in seconds. The links point to the
original JSON reports. The input, Rust binary, CPU mask, flags and
decoded output digest match the corresponding new measurements.
Output storage, compiler versions and system load can affect timings.
Use the new interleaved runs above for direct comparisons.

| Archived report | Threads | Rounds | Goose build | Goose s | Rust s |
| --- | ---: | ---: | --- | ---: | ---: |
| [only-depth](https://github.com/sstadick/goose-perbase/blob/e84cc768234f3332237c609fe934178eaf46ebb6/bench/results/cram-only-depth-t1.json) | 1 | 3 | `c2ef231b` | 2.747 | 6.434 |
| [only-depth](https://github.com/sstadick/goose-perbase/blob/e84cc768234f3332237c609fe934178eaf46ebb6/bench/results/cram-only-depth-t8.json) | 8 | 3 | `c2ef231b` | 1.095 | 2.820 |
| [base-depth](https://github.com/sstadick/goose-perbase/blob/e84cc768234f3332237c609fe934178eaf46ebb6/bench/results/cram-base-depth-t8.json) | 8 | 3 | `c2ef231b` | 3.660 | 5.791 |

## Reproduction

Use the indexed reference-free file from the [Goose run](https://github.com/sstadick/goose-perbase/blob/e84cc768234f3332237c609fe934178eaf46ebb6/bench/README.md)
for an exact replay. Use [scaling.py](../../../../scaling.py) directly for
a new encoding with different input bytes.

```sh
make build
python3 bench/replay.py bench/results/2026-12-23/scaling/free/*.json \
  --data chr20-10mb-noref.cram --scratch /dev/shm --out target/repeated-free \
  --program Rust=/path/to/perbase --program Goose=/path/to/goose-perbase
```
