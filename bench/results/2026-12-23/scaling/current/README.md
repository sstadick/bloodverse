# Perbase on chromosome 20 with eight builds

All eight builds processed the same [chromosome 20 inputs](../../../../fixtures.md).
Depth starts from a coordinate-sorted, indexed BAM containing 15,914,230
alignments. The TSV for merging has 20,675,663 data rows. Both files have
the same SHA-256 as in the [earlier report](../README.md).

The Blood executable matches the [10 Mb comparison](../short/README.md)
by SHA-256. Blood 0.0.19 compiled it with `--opt 3`, default CPU settings
and a fresh compiler database. It uses no profile data. The [earlier BAM and TSV
comparison](../ports/README.md#executables) describes Zig ReleaseFast,
Mojo, C, Goose nightly and Rust 1.4.1. Zig, Mojo, Goose and Rust
match the [November release measurements](../../../2026-11-26/zig/README.md)
by executable hash.
Rust R7 and Goose G3 are the [experimental builds](../README.md) from
the earlier report. R7 uses `--seqair` with `base-depth`.

The process and all helpers were restricted to the first N logical CPUs
of a 16-core Ryzen 9 3950X. The mask of 16 contains one hardware thread
per core. All builds received `-t N -c 1000000` for depth. Blood can
[subdivide coverage jobs](../../../../../bins/perbase/README.md#only-depth)
to keep more workers busy. Compressed merge uses `-T N` with level 2
BGZF output. Plain merge is serial.

Each cell reports the median of three interleaved trials. The
[driver](../../../../scaling.py) times startup, computation and writing a
complete regular file on tmpfs. It then checks the length and SHA-256 of
the decoded TSV and removes the file. Every case has its own expected
digest. In particular, `only-depth` writes 551,523,443 bytes while
`only-depth -x` writes 551,919,637. Fast mode treats reference skips
differently. Compare hashes within a row. All 696 timed outputs matched
their respective expectations.

## Timings and memory

Blood had the lowest median elapsed time in all 29 settings. Zig came
second in all 29. The smallest percentage difference between medians
was for `only-depth -x` on one CPU, where Blood took 5.3% less time.
The largest relative difference was for `merge-adjacent` with 16
compression workers, where Blood took 67.3% less time.

Blood also had the lowest median peak RSS of the eight builds in 24
settings and used the least total CPU time in 25. Compared with Zig,
Blood used less peak RSS in 26 settings. All three exceptions were for
`only-depth -n`. At 32 CPUs that command took 1.101 s with 133 MiB
in Blood and 1.327 s with 114 MiB in Zig. On `base-depth -m` at the
same CPU limit Blood took 2.195 s with 659 MiB and Zig took 3.145 s
with 3,859 MiB.

Maximum parallelism did not always give the lowest elapsed time.
Blood’s `only-depth` and `base-depth` both ran fastest at 16 CPUs.
The 32-CPU runs took 0.457 and 2.200 seconds, compared with 0.420 and
2.112 at 16. These results depend on the input, hardware, builds
and output destination.

### Repeating base-depth at 16 CPUs

Blood and Zig had disjoint time ranges in 28 of 29 settings. At 16
CPUs the `base-depth` ranges were 2.096–2.195 s and 2.137–2.379 s.
A [separate comparison](recheck/base.json) repeated that case in
12 rounds, with each program going first 6 times. It used the
same executable hashes, CPU mask, input, options and file output.
Each of the 24 additional 3,627,667,791-byte files matched.

| Program | Median s | Range s | CPU s | Peak MiB |
| --- | ---: | ---: | ---: | ---: |
| Blood | 2.111 | 2.086–2.208 | 11.97 | 400.4 |
| Zig | 2.264 | 2.147–2.425 | 14.82 | 1160.6 |

Blood had the lower elapsed time in 12 of 12 paired rounds.
The full ranges still overlap.
Blood’s median was 6.8% lower. The original three-run medians remain in
the tables below. The extra rounds are reported separately in the
[detailed CSV](../summary.csv) under `recheck`.

## Elapsed seconds

| Command | Threads | Blood | Zig | Mojo | C | Goose G3 | Rust R7 | Goose | Rust | Blood speedup vs 1 |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| [only-depth](only.json) | 1 | **4.264** | 4.567 | 5.484 | 5.953 | 5.494 | 12.121 | 5.821 | 11.743 | 1.00× |
| [only-depth](only.json) | 8 | **0.674** | 0.981 | 1.236 | 1.385 | 1.307 | 7.253 | 1.356 | 5.201 | 6.33× |
| [only-depth](only.json) | 16 | **0.420** | 0.758 | 0.933 | 1.308 | 1.022 | 9.190 | 1.033 | 8.972 | 10.16× |
| [only-depth](only.json) | 32 | **0.457** | 0.730 | 0.868 | 1.251 | 1.054 | 10.252 | 1.077 | 10.075 | 9.32× |
| [only-depth -x](fast.json) | 1 | **4.326** | 4.568 | 5.457 | 5.949 | 5.451 | 10.818 | 5.633 | 10.443 | 1.00× |
| [only-depth -x](fast.json) | 8 | **0.670** | 0.991 | 1.223 | 1.356 | 1.277 | 8.729 | 1.299 | 8.118 | 6.46× |
| [only-depth -x](fast.json) | 16 | **0.415** | 0.736 | 0.926 | 1.311 | 1.010 | 9.216 | 1.016 | 9.125 | 10.42× |
| [only-depth -x](fast.json) | 32 | **0.455** | 0.726 | 0.865 | 1.248 | 1.044 | 10.223 | 1.025 | 10.455 | 9.50× |
| [only-depth -m](pairs.json) | 1 | **4.354** | 4.715 | 5.608 | 6.045 | 5.697 | 12.244 | 6.015 | 11.979 | 1.00× |
| [only-depth -m](pairs.json) | 8 | **0.894** | 1.047 | 1.282 | 1.384 | 1.359 | 8.094 | 1.407 | 7.495 | 4.87× |
| [only-depth -m](pairs.json) | 16 | **0.664** | 0.790 | 0.950 | 1.325 | 1.038 | 9.091 | 1.047 | 8.992 | 6.55× |
| [only-depth -m](pairs.json) | 32 | **0.628** | 0.735 | 0.913 | 1.244 | 1.073 | 10.106 | 1.085 | 10.275 | 6.93× |
| [only-depth -n](individual.json) | 1 | **5.402** | 5.823 | 7.021 | 8.655 | 7.043 | 19.874 | 7.385 | 19.354 | 1.00× |
| [only-depth -n](individual.json) | 8 | **1.002** | 1.499 | 1.830 | 3.268 | 1.894 | 24.733 | 1.887 | 24.712 | 5.39× |
| [only-depth -n](individual.json) | 16 | **1.002** | 1.446 | 1.722 | 3.271 | 1.840 | 25.455 | 1.803 | 25.224 | 5.39× |
| [only-depth -n](individual.json) | 32 | **1.101** | 1.327 | 1.705 | 3.321 | 1.936 | 26.822 | 1.902 | 27.426 | 4.91× |
| [base-depth](base.json) | 1 | **9.380** | 11.937 | 24.060 | 32.412 | 32.807 | 32.439 | 34.945 | 69.881 | 1.00× |
| [base-depth](base.json) | 8 | **2.301** | 2.477 | 5.090 | 6.482 | 6.645 | 6.754 | 6.937 | 31.473 | 4.08× |
| [base-depth](base.json) | 16 | **2.112** | 2.365 | 3.682 | 4.031 | 4.263 | 4.260 | 4.384 | 31.741 | 4.44× |
| [base-depth](base.json) | 32 | **2.200** | 2.652 | 3.889 | 4.077 | 4.381 | 4.394 | 4.472 | 28.166 | 4.26× |
| [base-depth -m](mates.json) | 1 | **10.596** | 16.735 | 28.963 | 36.134 | 37.002 | 36.455 | 38.441 | 401.216 | 1.00× |
| [base-depth -m](mates.json) | 8 | **2.417** | 3.404 | 6.255 | 7.522 | 7.542 | 7.618 | 7.723 | 85.034 | 4.38× |
| [base-depth -m](mates.json) | 16 | **2.214** | 3.080 | 4.247 | 4.707 | 4.799 | 4.807 | 4.876 | 51.092 | 4.79× |
| [base-depth -m](mates.json) | 32 | **2.195** | 3.145 | 4.410 | 4.571 | 4.841 | 4.909 | 4.817 | 48.604 | 4.83× |
| [merge-adjacent (BGZF)](merge.json) | 1 | **1.783** | 4.027 | 16.872 | 6.528 | 6.068 | 6.379 | 6.093 | 6.329 | 1.00× |
| [merge-adjacent (BGZF)](merge.json) | 8 | **1.073** | 2.897 | 15.009 | 4.629 | 4.081 | 4.427 | 4.165 | 4.362 | 1.66× |
| [merge-adjacent (BGZF)](merge.json) | 16 | **0.951** | 2.907 | 15.341 | 4.799 | 4.140 | 4.582 | 4.085 | 4.465 | 1.87× |
| [merge-adjacent (BGZF)](merge.json) | 32 | **0.920** | 2.718 | 15.283 | 5.225 | 4.073 | 4.517 | 4.093 | 4.476 | 1.94× |
| [merge-adjacent (plain)](serial.json) | 1 | **0.846** | 2.005 | 14.906 | 4.499 | 4.010 | 4.441 | 4.006 | 4.361 | 1.00× |

## Peak memory in MiB

Median peak RSS of the process. The output file is separate.

| Command | Threads | Blood | Zig | Mojo | C | Goose G3 | Rust R7 | Goose | Rust |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| [only-depth](only.json) | 1 | **7.5** | 10.5 | 20.8 | 12.2 | 17.8 | 67.2 | 16.8 | 66.7 |
| [only-depth](only.json) | 8 | **20.0** | 30.0 | 62.0 | 53.0 | 73.5 | 370.7 | 70.0 | 359.7 |
| [only-depth](only.json) | 16 | **37.5** | 60.2 | 129.0 | 119.0 | 163.5 | 770.4 | 155.8 | 767.4 |
| [only-depth](only.json) | 32 | **73.2** | 113.8 | 262.0 | 251.0 | 343.0 | 1567.8 | 326.5 | 1544.7 |
| [only-depth -x](fast.json) | 1 | **7.5** | 10.5 | 20.2 | 12.2 | 17.8 | 67.2 | 16.8 | 66.7 |
| [only-depth -x](fast.json) | 8 | **20.0** | 31.5 | 62.5 | 53.0 | 73.5 | 390.9 | 70.0 | 360.8 |
| [only-depth -x](fast.json) | 16 | **38.0** | 57.6 | 128.8 | 119.2 | 163.8 | 788.1 | 155.8 | 794.4 |
| [only-depth -x](fast.json) | 32 | **72.8** | 114.1 | 261.8 | 251.0 | 342.2 | 1547.5 | 327.2 | 1520.9 |
| [only-depth -m](pairs.json) | 1 | **10.2** | 18.1 | 33.2 | 18.9 | 23.5 | 75.9 | 22.5 | 82.7 |
| [only-depth -m](pairs.json) | 8 | **59.5** | 66.7 | 90.5 | 72.3 | 90.0 | 352.8 | 86.2 | 344.0 |
| [only-depth -m](pairs.json) | 16 | **122.2** | 129.1 | 178.8 | 153.3 | 192.0 | 772.1 | 185.0 | 776.4 |
| [only-depth -m](pairs.json) | 32 | **247.0** | 247.5 | 352.0 | 314.5 | 394.5 | 1536.4 | 379.2 | 1482.9 |
| [only-depth -n](individual.json) | 1 | **7.5** | 10.5 | 20.2 | 12.2 | 17.8 | 126.8 | 16.8 | 126.3 |
| [only-depth -n](individual.json) | 8 | 31.5 | **30.0** | 62.5 | 53.0 | 73.5 | 733.1 | 70.0 | 747.2 |
| [only-depth -n](individual.json) | 16 | 64.8 | **58.3** | 128.8 | 119.0 | 163.8 | 1600.8 | 156.0 | 1655.0 |
| [only-depth -n](individual.json) | 32 | 132.8 | **113.7** | 262.8 | 250.8 | 343.2 | 3065.7 | 327.0 | 3092.4 |
| [base-depth](base.json) | 1 | **5.8** | 44.8 | 381.1 | 308.5 | 340.5 | 340.4 | 339.5 | 488.5 |
| [base-depth](base.json) | 8 | **339.2** | 556.8 | 1368.2 | 1133.0 | 1233.0 | 1262.0 | 1229.5 | 2824.3 |
| [base-depth](base.json) | 16 | **404.0** | 1214.2 | 2790.8 | 2334.5 | 2527.5 | 2697.8 | 2519.0 | 6514.7 |
| [base-depth](base.json) | 32 | **450.8** | 2403.2 | 5408.6 | 4648.2 | 5055.0 | 5357.3 | 5026.0 | 10649.5 |
| [base-depth -m](mates.json) | 1 | **14.0** | 219.0 | 421.9 | 347.4 | 372.8 | 354.4 | 371.8 | 490.1 |
| [base-depth -m](mates.json) | 8 | **356.5** | 1054.3 | 1477.7 | 1241.9 | 1338.0 | 1347.9 | 1334.8 | 2245.0 |
| [base-depth -m](mates.json) | 16 | **623.8** | 1935.4 | 3005.4 | 2532.2 | 2717.0 | 2810.4 | 2709.0 | 5100.3 |
| [base-depth -m](mates.json) | 32 | **659.0** | 3858.6 | 5787.3 | 5010.2 | 5407.5 | 5505.4 | 5394.5 | 10537.6 |
| [merge-adjacent (BGZF)](merge.json) | 1 | 3.5 | 5.2 | 11.0 | **3.2** | 3.8 | 5.0 | 3.5 | 4.5 |
| [merge-adjacent (BGZF)](merge.json) | 8 | **6.2** | 9.2 | 15.0 | 7.2 | 7.5 | 8.6 | 7.5 | 8.2 |
| [merge-adjacent (BGZF)](merge.json) | 16 | **8.8** | 14.0 | 19.2 | 11.2 | 12.0 | 12.4 | 12.0 | 11.4 |
| [merge-adjacent (BGZF)](merge.json) | 32 | **13.8** | 23.5 | 28.0 | 20.0 | 20.8 | 19.5 | 21.2 | 19.2 |
| [merge-adjacent (plain)](serial.json) | 1 | 3.0 | 4.8 | 11.0 | **2.5** | 2.8 | 4.5 | **2.5** | 4.0 |

## CPU seconds

Median user plus system time summed across all threads.

| Command | Threads | Blood | Zig | Mojo | C | Goose G3 | Rust R7 | Goose | Rust |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| [only-depth](only.json) | 1 | **4.25** | 4.55 | 5.47 | 5.94 | 5.48 | 12.11 | 5.81 | 11.73 |
| [only-depth](only.json) | 8 | **4.73** | 5.17 | 5.96 | 6.47 | 6.12 | 24.96 | 6.49 | 20.46 |
| [only-depth](only.json) | 16 | **4.92** | 5.37 | 6.07 | 6.65 | 6.47 | 35.95 | 6.86 | 35.02 |
| [only-depth](only.json) | 32 | 6.48 | **6.06** | 7.31 | 7.81 | 8.41 | 73.50 | 8.49 | 73.61 |
| [only-depth -x](fast.json) | 1 | **4.32** | 4.56 | 5.44 | 5.93 | 5.43 | 10.80 | 5.62 | 10.43 |
| [only-depth -x](fast.json) | 8 | **4.71** | 5.05 | 5.89 | 6.38 | 6.07 | 26.75 | 6.22 | 25.46 |
| [only-depth -x](fast.json) | 16 | **4.93** | 5.41 | 6.02 | 6.66 | 6.39 | 34.52 | 6.69 | 34.00 |
| [only-depth -x](fast.json) | 32 | 6.46 | **6.05** | 7.32 | 7.70 | 8.19 | 72.68 | 8.27 | 72.64 |
| [only-depth -m](pairs.json) | 1 | **4.34** | 4.70 | 5.59 | 6.03 | 5.68 | 12.23 | 6.01 | 11.96 |
| [only-depth -m](pairs.json) | 8 | **4.87** | 5.35 | 6.14 | 6.67 | 6.38 | 27.21 | 6.73 | 25.75 |
| [only-depth -m](pairs.json) | 16 | **5.08** | 5.56 | 6.30 | 6.90 | 6.78 | 36.00 | 7.14 | 35.86 |
| [only-depth -m](pairs.json) | 32 | **6.67** | 6.69 | 7.78 | 8.19 | 8.80 | 74.72 | 8.90 | 75.16 |
| [only-depth -n](individual.json) | 1 | **5.39** | 5.81 | 7.01 | 8.64 | 7.03 | 19.86 | 7.37 | 19.34 |
| [only-depth -n](individual.json) | 8 | **6.02** | 6.38 | 7.40 | 9.59 | 7.62 | 62.82 | 7.88 | 62.48 |
| [only-depth -n](individual.json) | 16 | 7.26 | **6.83** | 7.71 | 9.93 | 8.20 | 73.06 | 8.37 | 72.26 |
| [only-depth -n](individual.json) | 32 | 9.55 | **7.33** | 8.87 | 10.78 | 9.83 | 115.83 | 10.04 | 117.84 |
| [base-depth](base.json) | 1 | **9.37** | 11.92 | 24.04 | 32.39 | 32.79 | 32.42 | 34.93 | 69.86 |
| [base-depth](base.json) | 8 | **10.49** | 13.59 | 26.43 | 34.89 | 35.10 | 36.16 | 36.50 | 104.37 |
| [base-depth](base.json) | 16 | **11.95** | 15.07 | 29.10 | 36.87 | 36.89 | 38.62 | 38.31 | 105.73 |
| [base-depth](base.json) | 32 | **12.11** | 21.13 | 41.56 | 50.99 | 51.42 | 54.83 | 53.64 | 121.66 |
| [base-depth -m](mates.json) | 1 | **10.59** | 16.72 | 28.95 | 36.11 | 36.99 | 36.44 | 38.42 | 401.15 |
| [base-depth -m](mates.json) | 8 | **11.84** | 19.59 | 32.37 | 39.79 | 39.67 | 40.77 | 40.37 | 420.12 |
| [base-depth -m](mates.json) | 16 | **12.86** | 23.38 | 36.10 | 42.02 | 42.00 | 43.59 | 42.77 | 436.45 |
| [base-depth -m](mates.json) | 32 | **13.47** | 33.67 | 53.12 | 58.72 | 59.62 | 64.80 | 61.13 | 645.14 |
| [merge-adjacent (BGZF)](merge.json) | 1 | **1.77** | 4.02 | 16.85 | 6.51 | 6.06 | 6.37 | 6.08 | 6.32 |
| [merge-adjacent (BGZF)](merge.json) | 8 | **3.03** | 6.77 | 19.33 | 9.99 | 8.32 | 9.04 | 8.43 | 8.91 |
| [merge-adjacent (BGZF)](merge.json) | 16 | **3.28** | 7.50 | 19.72 | 12.48 | 8.43 | 9.17 | 8.44 | 9.01 |
| [merge-adjacent (BGZF)](merge.json) | 32 | **4.27** | 10.12 | 19.76 | 19.63 | 8.40 | 9.21 | 8.48 | 9.05 |
| [merge-adjacent (plain)](serial.json) | 1 | **0.84** | 2.00 | 14.89 | 4.49 | 3.99 | 4.43 | 3.99 | 4.35 |

## Repeating the comparison

Rebuild and prepare the [benchmark inputs](../../../../fixtures.md).
The [replay command](../../../../perbase.md#replay-a-saved-table)
validates the BAM, BAI, merge input, command options and output hashes.
Replace the executable paths with your local comparison builds, or
omit `--program` to measure only Blood.

```sh
make build-fresh
data=target/hg00157
python3 bench/replay.py bench/results/2026-12-23/scaling/current/*.json \
  --data "$data/chr20.bam" --data "$data/depth.tsv" --scratch /dev/shm \
  --blood target/blood-perbase-fresh --program Zig=/path/to/zig-perbase \
  --program Mojo=/path/to/mojo-perbase --program C=/path/to/c-perbase \
  --program G3=/path/to/goose-candidate --program R7=/path/to/rust-algorithm \
  --program Goose=/path/to/goose-perbase --program Rust=/path/to/perbase \
  --out target/repeat-current
python3 bench/thread_tables.py target/repeat-current/*.json
```

See the [earlier Blood and Zig comparison](../matched/README.md) for the
same inputs before the latest changes to validation and formatting. The
[whole-genome comparison](../updated/README.md) verifies the full output
separately before timing runs to the null device.
