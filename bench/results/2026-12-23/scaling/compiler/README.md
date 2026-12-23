# Compiler settings and Perbase timing

The [merge controls](../copy/README.md) showed a difference between
two builds of the same source. To see whether this affected other
commands, six builds of Perbase ran on one Ryzen 9 3950X with Blood
0.0.19, Clang 18.1.3 and `--opt 3`. Each measurement used a regular
file on tmpfs. The [driver](../../../../scaling.py) restricted each
process to the first N CPUs for the listed thread setting, rotated the
order for three rounds and checked the decoded TSV after each run.

The two input files are the [10 Mb chromosome 20 BAM and 20.7M-row
TSV](../../../../fixtures.md). Depth uses one-million-base chunks.
Compressed merge uses `-Z -T N -L 2`. Plain merge is serial.

| Compiler database | Default CPU | Default CPU, `--lto thin` | `BLOOD_CPU=native` |
| --- | --- | --- | --- |
| Working checkout | Blood | LocalThin | LocalNative |
| Empty at start | Clean | Thin | Native |

The working checkout reused the compiler database from development.
The clean builds used separate empty databases. We observed the same
Clean executable SHA-256 in four separate copies of the workspace,
including one with `blood check` first and one with `BLOOD_JOBS=1`.
Selecting an empty database with `--db` in the working directory also
produced that hash. `BLOOD_OBJ_CACHE=0` on its own reproduced the
existing working build. The symbol-bearing builds showed different
function sizes and inlining in the merge loop.

For these sources, `--lto full` produced the same executable bytes as
`--lto thin` with both databases. The native builds emitted warnings
that some CPU feature exclusions were ignored. The JSON reports record
all executable hashes.

All 234 files matched the expected checksums. Four builds had the
lowest elapsed median in at least one setting. Tuning results depend on
the command and several margins are smaller than the spread in the raw
measurements.

A fresh build at default settings took 2.021 s on `base-depth -m` at
one thread compared with 2.195 s for the working build. The order
reversed for `merge-adjacent` with one compression worker, 2.016 s
compared with 1.825 s. This reproduced the earlier difference between
compiler databases. For a portable starting point use `make build-fresh`,
then compare target-specific settings on the deployment CPU.

## Elapsed seconds

| Command | Threads | Blood | Clean | Thin | Native | LocalThin | LocalNative | Blood speedup vs 1 |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| [only-depth](only.json) | 1 | 0.694 | 0.652 | 0.650 | **0.648** | 0.704 | 0.689 | 1.00× |
| [only-depth](only.json) | 16 | 0.154 | 0.154 | 0.151 | **0.146** | 0.155 | 0.152 | 4.50× |
| [only-depth](only.json) | 32 | 0.158 | 0.161 | **0.142** | 0.148 | 0.159 | 0.167 | 4.38× |
| [base-depth](base.json) | 1 | 1.553 | **1.502** | 1.528 | 1.528 | 1.525 | 1.517 | 1.00× |
| [base-depth](base.json) | 16 | 0.511 | **0.503** | 0.508 | 0.507 | 0.531 | 0.507 | 3.04× |
| [base-depth](base.json) | 32 | 0.528 | **0.502** | 0.512 | 0.512 | 0.506 | 0.518 | 2.94× |
| [base-depth -m](mates.json) | 1 | 2.195 | **2.021** | 2.055 | 2.033 | 2.198 | 2.161 | 1.00× |
| [base-depth -m](mates.json) | 16 | 0.566 | 0.553 | 0.552 | **0.548** | 0.549 | 0.555 | 3.88× |
| [base-depth -m](mates.json) | 32 | 0.598 | **0.546** | 0.555 | 0.552 | 0.596 | 0.587 | 3.67× |
| [merge-adjacent (BGZF)](merge.json) | 1 | 1.825 | 2.016 | 1.965 | 1.936 | 1.826 | **1.802** | 1.00× |
| [merge-adjacent (BGZF)](merge.json) | 16 | 1.007 | 1.029 | 1.004 | 1.012 | 1.000 | **0.988** | 1.81× |
| [merge-adjacent (BGZF)](merge.json) | 32 | 0.965 | 0.976 | 0.951 | 0.958 | 0.954 | **0.948** | 1.89× |
| [merge-adjacent (plain)](serial.json) | 1 | 0.884 | 0.893 | 0.877 | 0.878 | 0.881 | **0.877** | 1.00× |

## Peak memory in MiB

Median peak RSS of the process. The output file is separate.

| Command | Threads | Blood | Clean | Thin | Native | LocalThin | LocalNative |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| [only-depth](only.json) | 1 | **7.2** | **7.2** | **7.2** | **7.2** | **7.2** | **7.2** |
| [only-depth](only.json) | 16 | 69.8 | 67.2 | 66.5 | 66.0 | **62.8** | 68.2 |
| [only-depth](only.json) | 32 | 68.0 | 69.8 | 66.8 | 66.8 | 66.5 | **62.2** |
| [base-depth](base.json) | 1 | **5.5** | **5.5** | **5.5** | **5.5** | **5.5** | **5.5** |
| [base-depth](base.json) | 16 | **397.2** | 399.5 | 402.2 | 401.8 | 404.0 | 401.2 |
| [base-depth](base.json) | 32 | **396.5** | 404.8 | 403.8 | 397.5 | 397.7 | 403.5 |
| [base-depth -m](mates.json) | 1 | **7.2** | **7.2** | **7.2** | **7.2** | **7.2** | **7.2** |
| [base-depth -m](mates.json) | 16 | 476.5 | 482.2 | 476.0 | 481.0 | **465.2** | 481.5 |
| [base-depth -m](mates.json) | 32 | 502.8 | 489.0 | 483.5 | 481.5 | 490.5 | **480.0** |
| [merge-adjacent (BGZF)](merge.json) | 1 | 3.5 | 3.5 | 3.5 | **3.2** | 3.5 | 3.5 |
| [merge-adjacent (BGZF)](merge.json) | 16 | 8.5 | 8.2 | 8.8 | 8.2 | **8.0** | 8.2 |
| [merge-adjacent (BGZF)](merge.json) | 32 | **13.0** | **13.0** | 13.2 | 13.2 | 13.2 | **13.0** |
| [merge-adjacent (plain)](serial.json) | 1 | 3.0 | 3.0 | 3.0 | **2.8** | 3.0 | 3.0 |

## CPU seconds

Median user plus system time summed across all threads.

| Command | Threads | Blood | Clean | Thin | Native | LocalThin | LocalNative |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| [only-depth](only.json) | 1 | 0.69 | **0.64** | **0.64** | **0.64** | 0.69 | 0.68 |
| [only-depth](only.json) | 16 | 0.90 | 0.86 | **0.85** | 0.86 | 0.92 | 0.91 |
| [only-depth](only.json) | 32 | 0.97 | 0.94 | **0.91** | 0.93 | 1.00 | 1.04 |
| [base-depth](base.json) | 1 | 1.54 | **1.49** | 1.52 | 1.51 | 1.51 | 1.50 |
| [base-depth](base.json) | 16 | 2.10 | **2.04** | 2.10 | 2.06 | 2.07 | 2.06 |
| [base-depth](base.json) | 32 | 2.16 | **2.10** | 2.11 | 2.14 | 2.12 | 2.11 |
| [base-depth -m](mates.json) | 1 | 2.18 | **2.00** | 2.05 | 2.02 | 2.18 | 2.15 |
| [base-depth -m](mates.json) | 16 | 2.79 | **2.63** | 2.70 | 2.65 | 2.78 | 2.71 |
| [base-depth -m](mates.json) | 32 | 2.97 | **2.65** | 2.67 | 2.70 | 2.92 | 2.82 |
| [merge-adjacent (BGZF)](merge.json) | 1 | 1.81 | 2.00 | 1.95 | 1.92 | 1.82 | **1.79** |
| [merge-adjacent (BGZF)](merge.json) | 16 | 3.37 | 3.71 | 3.66 | 3.59 | 3.39 | **3.33** |
| [merge-adjacent (BGZF)](merge.json) | 32 | **4.36** | 4.67 | 4.57 | 4.50 | 4.39 | 4.41 |
| [merge-adjacent (plain)](serial.json) | 1 | 0.88 | 0.88 | 0.87 | **0.86** | 0.87 | **0.86** |

## Repeating the measurements

The [fresh build helper](../../../../../tools/fresh.py) uses `--db` with
a temporary directory. Each command below leaves the existing compiler
database intact. To test the effect of local build history, run the
`blood build` commands in a checkout you have already worked in.
The same source and toolchain in a new checkout can produce identical
binaries for each local and isolated pair.

```sh
make build build-fresh
python3 tools/fresh.py perbase.main --lto thin -o target/thin
BLOOD_CPU=native python3 tools/fresh.py perbase.main -o target/native
blood build perbase.main --opt 3 --lto thin -o target/local-thin
BLOOD_CPU=native blood build perbase.main --opt 3 -o target/local-native

python3 bench/replay.py bench/results/2026-12-23/scaling/compiler/*.json \
  --data window.bam --data depth.tsv --scratch /dev/shm --out target/compiler-repeat \
  --program Clean=target/blood-perbase-fresh --program Thin=target/thin \
  --program Native=target/native --program LocalThin=target/local-thin \
  --program LocalNative=target/local-native
```
