# BAM reader changes

The [decimal and coverage build](../decimal/README.md) used general
buffer growth when expanding a BGZF block. This build gives the decoder
the declared uncompressed length after bounding it to the BGZF limit.
It also inlines the small buffer and record accessors and searches a
range for the terminating NUL in names and auxiliary strings.

The following chromosome 20 results use the same machine, inputs,
three-run medians, temporary regular files and tuned comparison programs
as the [current measurements](../README.md). The archived Blood build
also changed byte equality and delimiter search. Its SHA-256 starts
with `f0578c81df77`. The separately measured
[reader controls](../../../../README.md#bam-decoding-and-counting)
change one part at a time.

## Elapsed seconds

| Command | Threads | Blood | Rust R7 | Goose G3 | Blood speedup vs 1 |
| --- | ---: | ---: | ---: | ---: | ---: |
| [only-depth](only.json) | 1 | **5.057** | 17.417 | 5.337 | 1.00× |
| [only-depth](only.json) | 8 | **1.127** | 9.099 | 1.309 | 4.49× |
| [only-depth](only.json) | 16 | **0.740** | 9.381 | 1.046 | 6.83× |
| [only-depth](only.json) | 32 | **0.677** | 10.331 | 1.064 | 7.47× |
| [only-depth -x](fast.json) | 1 | **5.023** | 15.986 | 5.306 | 1.00× |
| [only-depth -x](fast.json) | 8 | **1.113** | 8.921 | 1.289 | 4.51× |
| [only-depth -x](fast.json) | 16 | **0.723** | 9.302 | 1.021 | 6.95× |
| [only-depth -x](fast.json) | 32 | **0.661** | 10.153 | 1.057 | 7.60× |
| [only-depth -m](pairs.json) | 1 | **5.345** | 17.533 | 5.646 | 1.00× |
| [only-depth -m](pairs.json) | 8 | **1.184** | 8.768 | 1.338 | 4.52× |
| [only-depth -m](pairs.json) | 16 | **0.753** | 9.131 | 1.052 | 7.10× |
| [only-depth -m](pairs.json) | 32 | **0.668** | 9.927 | 1.076 | 8.00× |
| [only-depth -n](individual.json) | 1 | **6.265** | 36.870 | 6.448 | 1.00× |
| [only-depth -n](individual.json) | 8 | **1.314** | 25.277 | 1.927 | 4.77× |
| [only-depth -n](individual.json) | 16 | **1.164** | 25.871 | 1.852 | 5.38× |
| [only-depth -n](individual.json) | 32 | **1.090** | 27.001 | 1.956 | 5.75× |
| [base-depth](base.json) | 1 | **10.944** | 31.634 | 30.870 | 1.00× |
| [base-depth](base.json) | 8 | **2.405** | 6.817 | 6.702 | 4.55× |
| [base-depth](base.json) | 16 | **2.168** | 4.276 | 4.216 | 5.05× |
| [base-depth](base.json) | 32 | **2.200** | 4.402 | 4.493 | 4.97× |
| [base-depth -m](mates.json) | 1 | **17.654** | 35.973 | 35.152 | 1.00× |
| [base-depth -m](mates.json) | 8 | **3.797** | 7.675 | 7.621 | 4.65× |
| [base-depth -m](mates.json) | 16 | **2.866** | 4.817 | 4.845 | 6.16× |
| [base-depth -m](mates.json) | 32 | **2.762** | 5.026 | 4.877 | 6.39× |
| [merge-adjacent (BGZF)](merge.json) | 1 | **2.013** | 6.562 | 4.621 | 1.00× |
| [merge-adjacent (BGZF)](merge.json) | 8 | **1.271** | 4.576 | 4.200 | 1.58× |
| [merge-adjacent (BGZF)](merge.json) | 16 | **1.177** | 4.549 | 4.112 | 1.71× |
| [merge-adjacent (BGZF)](merge.json) | 32 | **1.094** | 4.567 | 4.138 | 1.84× |
| [merge-adjacent (plain)](serial.json) | 1 | **1.039** | 4.509 | 4.077 | 1.00× |

## Peak memory in MiB

Median peak RSS of the process. The output file is separate.

| Command | Threads | Blood | Rust R7 | Goose G3 |
| --- | ---: | ---: | ---: | ---: |
| [only-depth](only.json) | 1 | **7.2** | 67.1 | 17.0 |
| [only-depth](only.json) | 8 | **42.8** | 370.2 | 73.2 |
| [only-depth](only.json) | 16 | **96.8** | 768.0 | 162.8 |
| [only-depth](only.json) | 32 | **203.8** | 1556.9 | 342.8 |
| [only-depth -x](fast.json) | 1 | **7.2** | 67.1 | 17.0 |
| [only-depth -x](fast.json) | 8 | **43.2** | 359.2 | 73.5 |
| [only-depth -x](fast.json) | 16 | **96.2** | 782.5 | 162.8 |
| [only-depth -x](fast.json) | 32 | **204.0** | 1543.8 | 342.8 |
| [only-depth -m](pairs.json) | 1 | **17.0** | 81.8 | 23.2 |
| [only-depth -m](pairs.json) | 8 | **61.3** | 367.8 | 89.5 |
| [only-depth -m](pairs.json) | 16 | **134.2** | 763.7 | 192.0 |
| [only-depth -m](pairs.json) | 32 | **269.3** | 1520.9 | 394.8 |
| [only-depth -n](individual.json) | 1 | **7.2** | 127.0 | 17.2 |
| [only-depth -n](individual.json) | 8 | 150.5 | 714.5 | **73.0** |
| [only-depth -n](individual.json) | 16 | 233.0 | 1645.1 | **162.5** |
| [only-depth -n](individual.json) | 32 | **294.8** | 3093.9 | 342.8 |
| [base-depth](base.json) | 1 | **5.8** | 339.6 | 339.8 |
| [base-depth](base.json) | 8 | **283.5** | 1276.5 | 1232.8 |
| [base-depth](base.json) | 16 | **400.2** | 2699.0 | 2537.8 |
| [base-depth](base.json) | 32 | **445.8** | 5360.2 | 5049.0 |
| [base-depth -m](mates.json) | 1 | **22.8** | 352.6 | 372.0 |
| [base-depth -m](mates.json) | 8 | **310.0** | 1345.2 | 1337.8 |
| [base-depth -m](mates.json) | 16 | **655.2** | 2817.5 | 2716.5 |
| [base-depth -m](mates.json) | 32 | **695.8** | 5560.4 | 5411.2 |
| [merge-adjacent (BGZF)](merge.json) | 1 | **3.2** | 5.0 | 3.5 |
| [merge-adjacent (BGZF)](merge.json) | 8 | **6.2** | 8.4 | 7.5 |
| [merge-adjacent (BGZF)](merge.json) | 16 | **8.5** | 12.0 | 12.0 |
| [merge-adjacent (BGZF)](merge.json) | 32 | **13.2** | 19.4 | 21.0 |
| [merge-adjacent (plain)](serial.json) | 1 | 3.0 | 4.2 | **2.5** |

## CPU seconds

Median user plus system time summed across all threads.

| Command | Threads | Blood | Rust R7 | Goose G3 |
| --- | ---: | ---: | ---: | ---: |
| [only-depth](only.json) | 1 | **5.04** | 24.98 | 5.82 |
| [only-depth](only.json) | 8 | **5.62** | 27.93 | 6.21 |
| [only-depth](only.json) | 16 | **5.95** | 36.34 | 6.67 |
| [only-depth](only.json) | 32 | **7.38** | 74.94 | 8.43 |
| [only-depth -x](fast.json) | 1 | **5.01** | 23.45 | 5.80 |
| [only-depth -x](fast.json) | 8 | **5.52** | 26.26 | 6.13 |
| [only-depth -x](fast.json) | 16 | **5.91** | 34.84 | 6.43 |
| [only-depth -x](fast.json) | 32 | **7.23** | 72.76 | 8.24 |
| [only-depth -m](pairs.json) | 1 | **5.34** | 24.76 | 6.11 |
| [only-depth -m](pairs.json) | 8 | **5.85** | 27.73 | 6.34 |
| [only-depth -m](pairs.json) | 16 | **6.03** | 36.54 | 6.90 |
| [only-depth -m](pairs.json) | 32 | **7.89** | 73.66 | 8.81 |
| [only-depth -n](individual.json) | 1 | **6.25** | 60.07 | 7.90 |
| [only-depth -n](individual.json) | 8 | **6.86** | 63.53 | 7.74 |
| [only-depth -n](individual.json) | 16 | **7.42** | 74.16 | 8.25 |
| [only-depth -n](individual.json) | 32 | **9.22** | 117.40 | 9.95 |
| [base-depth](base.json) | 1 | **10.93** | 36.01 | 34.77 |
| [base-depth](base.json) | 8 | **12.00** | 36.69 | 35.62 |
| [base-depth](base.json) | 16 | **13.09** | 38.87 | 37.20 |
| [base-depth](base.json) | 32 | **13.41** | 55.18 | 51.81 |
| [base-depth -m](mates.json) | 1 | **17.64** | 40.28 | 39.08 |
| [base-depth -m](mates.json) | 8 | **18.68** | 40.96 | 39.91 |
| [base-depth -m](mates.json) | 16 | **19.55** | 43.79 | 42.25 |
| [base-depth -m](mates.json) | 32 | **20.46** | 64.35 | 59.76 |
| [merge-adjacent (BGZF)](merge.json) | 1 | **2.00** | 6.55 | 6.30 |
| [merge-adjacent (BGZF)](merge.json) | 8 | **3.28** | 9.05 | 8.46 |
| [merge-adjacent (BGZF)](merge.json) | 16 | **3.83** | 9.13 | 8.40 |
| [merge-adjacent (BGZF)](merge.json) | 32 | **4.52** | 9.22 | 8.48 |
| [merge-adjacent (plain)](serial.json) | 1 | **1.03** | 4.50 | 4.07 |

For the subsequent changes to TSV processing see the [current measurements](../README.md).
