# Compact counters and decimal formatting

This build added compact coverage counters, paired-digit formatting,
and path selection by decimal width. It precedes the BAM input changes
in the [current measurements](../README.md). See the
[counter comparison](../counters/README.md), [parser comparison](../parsing/README.md)
and [previous build](../queues/README.md).

The input is the same HG00157 chromosome 20 BAM and the same 20.7 million
TSV rows as the current comparison. Timings include regular output files
on tmpfs. The table reports medians from three rounds per program and
budget on a Ryzen 9 3950X with Blood 0.0.19. R7 and G3 are the experimental
Rust and Goose builds. The expected hashes and workload options are
recorded in the linked JSON.

## Elapsed seconds

| Command | Threads | Blood | Rust R7 | Goose G3 | Blood speedup vs 1 |
| --- | ---: | ---: | ---: | ---: | ---: |
| [only-depth](only.json) | 1 | 5.415 | 17.096 | **5.403** | 1.00× |
| [only-depth](only.json) | 8 | **1.202** | 8.998 | 1.311 | 4.50× |
| [only-depth](only.json) | 16 | **0.747** | 9.405 | 1.047 | 7.25× |
| [only-depth](only.json) | 32 | **0.706** | 10.178 | 1.057 | 7.67× |
| [only-depth -x](fast.json) | 1 | 5.317 | 16.174 | **5.279** | 1.00× |
| [only-depth -x](fast.json) | 8 | **1.154** | 9.067 | 1.279 | 4.61× |
| [only-depth -x](fast.json) | 16 | **0.738** | 9.499 | 1.013 | 7.21× |
| [only-depth -x](fast.json) | 32 | **0.653** | 10.332 | 1.039 | 8.14× |
| [only-depth -m](pairs.json) | 1 | 5.693 | 17.359 | **5.558** | 1.00× |
| [only-depth -m](pairs.json) | 8 | **1.251** | 8.693 | 1.336 | 4.55× |
| [only-depth -m](pairs.json) | 16 | **0.820** | 9.208 | 1.042 | 6.94× |
| [only-depth -m](pairs.json) | 32 | **0.710** | 10.106 | 1.097 | 8.02× |
| [only-depth -n](individual.json) | 1 | 6.652 | 36.650 | **6.357** | 1.00× |
| [only-depth -n](individual.json) | 8 | **1.363** | 25.415 | 1.975 | 4.88× |
| [only-depth -n](individual.json) | 16 | **1.196** | 25.891 | 1.843 | 5.56× |
| [only-depth -n](individual.json) | 32 | **1.084** | 26.935 | 1.936 | 6.13× |
| [base-depth](base.json) | 1 | **11.131** | 31.716 | 31.359 | 1.00× |
| [base-depth](base.json) | 8 | **2.410** | 6.813 | 6.730 | 4.62× |
| [base-depth](base.json) | 16 | **2.183** | 4.305 | 4.258 | 5.10× |
| [base-depth](base.json) | 32 | **2.223** | 4.403 | 4.369 | 5.01× |
| [base-depth -m](mates.json) | 1 | **17.586** | 35.870 | 35.108 | 1.00× |
| [base-depth -m](mates.json) | 8 | **3.804** | 7.703 | 7.538 | 4.62× |
| [base-depth -m](mates.json) | 16 | **2.882** | 4.854 | 4.832 | 6.10× |
| [base-depth -m](mates.json) | 32 | **2.721** | 4.919 | 4.983 | 6.46× |
| [merge-adjacent (BGZF)](merge.json) | 1 | **1.943** | 6.514 | 4.603 | 1.00× |
| [merge-adjacent (BGZF)](merge.json) | 8 | **1.183** | 4.563 | 4.156 | 1.64× |
| [merge-adjacent (BGZF)](merge.json) | 16 | **1.116** | 4.533 | 4.141 | 1.74× |
| [merge-adjacent (BGZF)](merge.json) | 32 | **1.016** | 4.499 | 4.105 | 1.91× |
| [merge-adjacent (plain)](serial.json) | 1 | **0.967** | 4.589 | 4.153 | 1.00× |

## Peak memory in MiB

Median peak RSS of the process. The output file is separate.

| Command | Threads | Blood | Rust R7 | Goose G3 |
| --- | ---: | ---: | ---: | ---: |
| [only-depth](only.json) | 1 | **7.2** | 67.1 | 17.0 |
| [only-depth](only.json) | 8 | **43.0** | 341.9 | 73.5 |
| [only-depth](only.json) | 16 | **96.0** | 776.6 | 162.8 |
| [only-depth](only.json) | 32 | **203.5** | 1539.5 | 343.2 |
| [only-depth -x](fast.json) | 1 | **7.2** | 67.1 | 17.0 |
| [only-depth -x](fast.json) | 8 | **42.8** | 368.7 | 73.2 |
| [only-depth -x](fast.json) | 16 | **96.2** | 763.8 | 162.5 |
| [only-depth -x](fast.json) | 32 | **203.8** | 1522.5 | 343.0 |
| [only-depth -m](pairs.json) | 1 | **17.0** | 82.3 | 22.8 |
| [only-depth -m](pairs.json) | 8 | **61.7** | 339.0 | 89.5 |
| [only-depth -m](pairs.json) | 16 | **131.7** | 805.6 | 191.8 |
| [only-depth -m](pairs.json) | 32 | **270.3** | 1529.9 | 395.2 |
| [only-depth -n](individual.json) | 1 | **7.5** | 126.9 | 17.2 |
| [only-depth -n](individual.json) | 8 | 151.0 | 730.4 | **73.5** |
| [only-depth -n](individual.json) | 16 | 235.5 | 1599.0 | **163.0** |
| [only-depth -n](individual.json) | 32 | **293.2** | 3343.0 | 343.0 |
| [base-depth](base.json) | 1 | **5.5** | 339.8 | 339.2 |
| [base-depth](base.json) | 8 | **283.2** | 1296.4 | 1233.0 |
| [base-depth](base.json) | 16 | **399.8** | 2679.6 | 2527.5 |
| [base-depth](base.json) | 32 | **445.0** | 5323.6 | 5050.0 |
| [base-depth -m](mates.json) | 1 | **22.8** | 352.3 | 372.0 |
| [base-depth -m](mates.json) | 8 | **309.2** | 1354.6 | 1337.2 |
| [base-depth -m](mates.json) | 16 | **656.0** | 2825.8 | 2717.0 |
| [base-depth -m](mates.json) | 32 | **697.5** | 5539.9 | 5411.0 |
| [merge-adjacent (BGZF)](merge.json) | 1 | **3.5** | 5.0 | **3.5** |
| [merge-adjacent (BGZF)](merge.json) | 8 | **6.2** | 8.9 | 7.5 |
| [merge-adjacent (BGZF)](merge.json) | 16 | **8.5** | 12.2 | 12.0 |
| [merge-adjacent (BGZF)](merge.json) | 32 | **13.2** | 19.8 | 21.2 |
| [merge-adjacent (plain)](serial.json) | 1 | 2.8 | 4.5 | **2.5** |

## CPU seconds

Median user plus system time summed across all threads.

| Command | Threads | Blood | Rust R7 | Goose G3 |
| --- | ---: | ---: | ---: | ---: |
| [only-depth](only.json) | 1 | **5.40** | 24.15 | 5.88 |
| [only-depth](only.json) | 8 | **6.00** | 27.80 | 6.22 |
| [only-depth](only.json) | 16 | **6.16** | 37.27 | 6.70 |
| [only-depth](only.json) | 32 | **7.83** | 74.02 | 8.34 |
| [only-depth -x](fast.json) | 1 | **5.31** | 23.81 | 5.77 |
| [only-depth -x](fast.json) | 8 | **5.76** | 26.47 | 6.10 |
| [only-depth -x](fast.json) | 16 | **6.13** | 36.61 | 6.43 |
| [only-depth -x](fast.json) | 32 | **7.54** | 72.37 | 8.27 |
| [only-depth -m](pairs.json) | 1 | **5.69** | 24.39 | 6.03 |
| [only-depth -m](pairs.json) | 8 | **6.20** | 27.55 | 6.33 |
| [only-depth -m](pairs.json) | 16 | **6.54** | 36.96 | 6.92 |
| [only-depth -m](pairs.json) | 32 | **8.32** | 74.89 | 8.82 |
| [only-depth -n](individual.json) | 1 | **6.64** | 59.75 | 7.82 |
| [only-depth -n](individual.json) | 8 | **7.20** | 63.36 | 7.83 |
| [only-depth -n](individual.json) | 16 | **7.75** | 73.74 | 8.27 |
| [only-depth -n](individual.json) | 32 | **9.41** | 117.59 | 9.91 |
| [base-depth](base.json) | 1 | **11.12** | 36.07 | 35.25 |
| [base-depth](base.json) | 8 | **12.14** | 36.51 | 35.37 |
| [base-depth](base.json) | 16 | **13.41** | 39.48 | 37.02 |
| [base-depth](base.json) | 32 | **13.64** | 55.55 | 51.27 |
| [base-depth -m](mates.json) | 1 | **17.57** | 40.11 | 39.01 |
| [base-depth -m](mates.json) | 8 | **18.75** | 40.92 | 39.72 |
| [base-depth -m](mates.json) | 16 | **19.53** | 43.73 | 42.24 |
| [base-depth -m](mates.json) | 32 | **20.36** | 64.57 | 59.72 |
| [merge-adjacent (BGZF)](merge.json) | 1 | **1.93** | 6.50 | 6.29 |
| [merge-adjacent (BGZF)](merge.json) | 8 | **3.18** | 9.04 | 8.38 |
| [merge-adjacent (BGZF)](merge.json) | 16 | **3.80** | 8.99 | 8.43 |
| [merge-adjacent (BGZF)](merge.json) | 32 | **4.47** | 9.20 | 8.44 |
| [merge-adjacent (plain)](serial.json) | 1 | **0.95** | 4.58 | 4.15 |
