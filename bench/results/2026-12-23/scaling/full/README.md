# Perbase across eight builds at 32 threads

Each row uses all 32 logical CPUs of the Ryzen 9 3950X and a CLI budget
of `-t 32 -c 1000000` on the same indexed BAM from
[HG00157 chromosome 20](../README.md). These are medians of three freshly
interleaved runs per build. The [driver](../../../../scaling.py) times
complete regular files on tmpfs and checks each output against the same
digest used in the [thread scaling comparison](../README.md).

The [BAM and TSV report](../ports/README.md#executables) describes
Zig ReleaseFast, Mojo, C, Goose nightly and Rust 1.4.1. The tuned G3
and R7 programs are labeled separately. Only Rust R7 uses `--seqair`
for `base-depth`. Each JSON file records all eight executable hashes.

Blood had the lowest median wall time in all five comparisons. Zig
was second in all five. On `only-depth`, Zig used less peak memory and
CPU time, 113 MiB and 6.1 CPU seconds compared with Blood's 204 MiB and
7.3 CPU seconds. The [10 Mb BAM](../ports/README.md#findings) also
favored Zig on elapsed time for that command.

On `base-depth -m` Blood took 2.725 s and used 694 MiB. Zig took 3.201 s
and used 3,802 MiB. These are complete commands, including TSV output.
The two Rust builds have very different base-counting paths and times.
All 120 files matched their respective TSV checksums.

## Elapsed seconds

| Command | Threads | Blood | Zig | Mojo | C | Goose G3 | Rust R7 | Goose | Rust |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| [only-depth](only.json) | 32 | **0.676** | 0.736 | 0.871 | 1.235 | 1.044 | 10.319 | 1.064 | 10.196 |
| [only-depth -x](fast.json) | 32 | **0.660** | 0.710 | 0.864 | 1.250 | 1.052 | 10.197 | 1.046 | 10.332 |
| [only-depth -m](pairs.json) | 32 | **0.705** | 0.732 | 0.887 | 1.225 | 1.082 | 10.086 | 1.088 | 9.942 |
| [base-depth](base.json) | 32 | **2.256** | 2.547 | 3.847 | 4.080 | 4.464 | 4.439 | 4.470 | 28.320 |
| [base-depth -m](mates.json) | 32 | **2.725** | 3.201 | 4.430 | 4.689 | 4.992 | 4.938 | 4.951 | 49.397 |

## Peak memory in MiB

Median peak RSS of the process. The output file is separate.

| Command | Threads | Blood | Zig | Mojo | C | Goose G3 | Rust R7 | Goose | Rust |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| [only-depth](only.json) | 32 | 204.0 | **113.2** | 262.2 | 251.2 | 343.0 | 1607.5 | 326.8 | 1567.1 |
| [only-depth -x](fast.json) | 32 | 203.8 | **112.8** | 261.8 | 250.8 | 343.0 | 1559.2 | 327.0 | 1533.0 |
| [only-depth -m](pairs.json) | 32 | 269.3 | **247.6** | 351.5 | 314.4 | 395.2 | 1559.3 | 379.5 | 1519.4 |
| [base-depth](base.json) | 32 | **445.5** | 2390.9 | 5359.1 | 4648.0 | 5058.5 | 5381.0 | 5038.8 | 10667.8 |
| [base-depth -m](mates.json) | 32 | **693.5** | 3801.9 | 5734.4 | 5009.9 | 5405.2 | 5560.1 | 5392.5 | 10522.4 |

## CPU seconds

Median user plus system time summed across all threads.

| Command | Threads | Blood | Zig | Mojo | C | Goose G3 | Rust R7 | Goose | Rust |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| [only-depth](only.json) | 32 | 7.31 | **6.10** | 7.40 | 7.81 | 8.47 | 74.47 | 8.46 | 74.87 |
| [only-depth -x](fast.json) | 32 | 7.25 | **6.08** | 7.28 | 7.70 | 8.12 | 72.95 | 8.39 | 72.64 |
| [only-depth -m](pairs.json) | 32 | 7.93 | **6.64** | 7.76 | 8.08 | 8.83 | 74.79 | 8.92 | 74.65 |
| [base-depth](base.json) | 32 | **13.71** | 21.23 | 42.09 | 51.10 | 51.85 | 55.45 | 53.79 | 121.11 |
| [base-depth -m](mates.json) | 32 | **20.29** | 33.66 | 53.51 | 59.17 | 59.90 | 64.81 | 60.77 | 640.56 |

## Reproduction

Supply the same chromosome 20 BAM and its index. Add the desired
`--program LABEL=PATH` arguments to the [replay command](../../../../replay.py).
Use label `R7` for the experimental Rust build to preserve its
`--seqair` option on base counts.

```sh
python3 bench/replay.py bench/results/2026-12-23/scaling/full/*.json \
  --data chr20.bam --scratch /dev/shm --out target/repeated-full \
  --program Rust=/path/to/perbase --program Zig=/path/to/zig-perbase
```
