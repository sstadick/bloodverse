# Perbase with a CPU limit

These [chromosome 20](../README.md) comparisons give the entire process
one, 16 or 32 logical CPUs. The matching command-line budget remains
`-t N` for depth and `-T N` for BGZF compression. CPU 0 is a single
hardware thread. CPUs 0–15 are one hardware thread per physical core
and CPUs 0–31 include their siblings on this Ryzen 9 3950X.

The [driver](../../../../scaling.py) sets process affinity before starting
each program. This also constrains any helper threads. A program can start
more threads than it has CPUs. Peak RSS is measured in the same run.
Every timed output is a regular file on tmpfs and must match the decoded
TSV digest from the unconstrained measurements. Each cell shows the median
of three runs. Rust R7 uses `--seqair` for base counts.

Blood had the lowest median elapsed time at all 12 settings.
All 108 decoded outputs matched the corresponding checksums in the
[main table](../README.md#verified-tsv-outputs). For Blood, using the
16 physical cores for `base-depth` took 2.172 s and 402 MiB. Adding
the other hardware threads gave 2.205 s and 442 MiB. With `-m`,
the 32-CPU run took 2.747 s, down from 2.849 s at 16.

Affinity can also change how many helpers a runtime chooses. With
`only-depth -t 1`, Rust R7 took 12.096 s on CPU 0 compared with
17.180 s in the unrestricted run. With one BGZF worker, Goose G3 took
5.998 s on CPU 0 compared with 4.606 s when all 32 CPUs were available.
The CPU time table below shows total work across the process.

## Elapsed seconds

| Command | Threads | Blood | Rust R7 | Goose G3 | Blood speedup vs 1 |
| --- | ---: | ---: | ---: | ---: | ---: |
| [only-depth](only.json) | 1 | **4.964** | 12.096 | 5.521 | 1.00× |
| [only-depth](only.json) | 16 | **0.722** | 9.242 | 1.050 | 6.88× |
| [only-depth](only.json) | 32 | **0.658** | 10.244 | 1.042 | 7.54× |
| [base-depth](base.json) | 1 | **10.649** | 32.391 | 32.791 | 1.00× |
| [base-depth](base.json) | 16 | **2.172** | 4.258 | 4.220 | 4.90× |
| [base-depth](base.json) | 32 | **2.205** | 4.358 | 4.347 | 4.83× |
| [base-depth -m](mates.json) | 1 | **17.008** | 36.289 | 36.895 | 1.00× |
| [base-depth -m](mates.json) | 16 | **2.849** | 4.769 | 4.783 | 5.97× |
| [base-depth -m](mates.json) | 32 | **2.747** | 4.961 | 4.877 | 6.19× |
| [merge-adjacent (BGZF)](merge.json) | 1 | **1.819** | 6.356 | 5.998 | 1.00× |
| [merge-adjacent (BGZF)](merge.json) | 16 | **0.994** | 4.395 | 4.100 | 1.83× |
| [merge-adjacent (BGZF)](merge.json) | 32 | **0.965** | 4.614 | 4.111 | 1.88× |

## Peak memory in MiB

Median peak RSS of the process. The output file is separate.

| Command | Threads | Blood | Rust R7 | Goose G3 |
| --- | ---: | ---: | ---: | ---: |
| [only-depth](only.json) | 1 | **7.5** | 67.2 | 17.8 |
| [only-depth](only.json) | 16 | **96.5** | 775.4 | 163.2 |
| [only-depth](only.json) | 32 | **204.8** | 1543.2 | 343.0 |
| [base-depth](base.json) | 1 | **6.0** | 340.1 | 340.5 |
| [base-depth](base.json) | 16 | **401.5** | 2719.7 | 2526.8 |
| [base-depth](base.json) | 32 | **441.5** | 5336.1 | 5054.0 |
| [base-depth -m](mates.json) | 1 | **23.0** | 353.4 | 372.8 |
| [base-depth -m](mates.json) | 16 | **657.5** | 2799.8 | 2716.8 |
| [base-depth -m](mates.json) | 32 | **697.9** | 5566.1 | 5405.5 |
| [merge-adjacent (BGZF)](merge.json) | 1 | **3.5** | 5.0 | 3.8 |
| [merge-adjacent (BGZF)](merge.json) | 16 | **8.2** | 12.6 | 12.0 |
| [merge-adjacent (BGZF)](merge.json) | 32 | **13.0** | 19.3 | 21.0 |

## CPU seconds

Median user plus system time summed across all threads.

| Command | Threads | Blood | Rust R7 | Goose G3 |
| --- | ---: | ---: | ---: | ---: |
| [only-depth](only.json) | 1 | **4.95** | 12.09 | 5.51 |
| [only-depth](only.json) | 16 | **5.66** | 35.78 | 6.54 |
| [only-depth](only.json) | 32 | **7.35** | 74.45 | 8.31 |
| [base-depth](base.json) | 1 | **10.64** | 32.37 | 32.77 |
| [base-depth](base.json) | 16 | **13.14** | 38.55 | 36.74 |
| [base-depth](base.json) | 32 | **13.49** | 54.84 | 51.67 |
| [base-depth -m](mates.json) | 1 | **17.00** | 36.27 | 36.88 |
| [base-depth -m](mates.json) | 16 | **19.36** | 43.41 | 42.02 |
| [base-depth -m](mates.json) | 32 | **20.31** | 63.70 | 59.42 |
| [merge-adjacent (BGZF)](merge.json) | 1 | **1.81** | 6.35 | 5.98 |
| [merge-adjacent (BGZF)](merge.json) | 16 | **3.36** | 8.99 | 8.43 |
| [merge-adjacent (BGZF)](merge.json) | 32 | **4.38** | 9.30 | 8.45 |

## Reproduction

Follow the [same method](../README.md#reproducing-a-run) with
`--threads 1 16 32 --pin`. Check the logical CPU mapping on your host
with `lscpu -e=CPU,CORE`. The [replay driver](../../../../replay.py)
also preserves this policy.

```sh
python3 bench/replay.py bench/results/2026-12-23/scaling/pinned/*.json \
  --data chr20.bam --data depth.tsv --scratch /dev/shm --out target/pinned
```
