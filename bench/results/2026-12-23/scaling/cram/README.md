# Perbase on the external-reference CRAM

Three runs per program and thread budget on the same 10 Mb chromosome 20
window as the [BAM comparison](../ports/README.md). The 29,163,621-byte
CRAM uses a local indexed chromosome 20 FASTA and an adjacent CRAI.
Both commands include `-r chr20.fa`. Base counts therefore include a
reference column, which the BAM table omits. The installed Mojo build
supports BAM only.

The [driver](../../../../scaling.py) uses the same 1 Mb chunks and
all 32 CPUs of the Ryzen 9 3950X. It times plain TSV to a regular file on
tmpfs, then checks every output against its saved SHA-256. The Rust,
Goose, Zig and C builds are the same as in the BAM table. See the
[earlier measurements](../ports/README.md#earlier-measurements-from-26-november)
for the eight-thread comparison from November.

## Findings

All 144 timed files matched the expected decoded TSV for their mode.
Zig ReleaseFast had the lowest median at one thread for both commands.
It also led `base-depth` at eight threads. Blood had the lowest median for
the other five settings, including both commands at 16 and 32 threads.

Blood's best elapsed times were 0.177 s for `only-depth` and 0.745 s for
`base-depth`, both at 16 threads. The corresponding median peak memory
figures were 99 and 531 MiB. The [reference-free comparison](../free/README.md)
uses a different CRAM encoding of the same window and omits the FASTA.

## Elapsed seconds

| Command | Threads | Blood | Zig | Zig Safe | Goose | Rust | C | Blood speedup vs 1 |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| [only-depth](cram-only.json) | 1 | 0.850 | **0.692** | 0.813 | 3.069 | 6.229 | 1.971 | 1.00× |
| [only-depth](cram-only.json) | 8 | **0.225** | 0.281 | 0.289 | 0.761 | 2.559 | 0.558 | 3.78× |
| [only-depth](cram-only.json) | 16 | **0.177** | 0.279 | 0.312 | 0.628 | 2.776 | 0.462 | 4.79× |
| [only-depth](cram-only.json) | 32 | **0.189** | 0.362 | 0.386 | 0.746 | 3.582 | 0.511 | 4.49× |
| [base-depth](cram-base.json) | 1 | 2.953 | **1.935** | 2.738 | 7.205 | 9.623 | 5.967 | 1.00× |
| [base-depth](cram-base.json) | 8 | 0.770 | **0.723** | 1.051 | 1.839 | 5.449 | 1.630 | 3.83× |
| [base-depth](cram-base.json) | 16 | **0.745** | 0.769 | 1.059 | 1.461 | 5.788 | 1.246 | 3.96× |
| [base-depth](cram-base.json) | 32 | **0.752** | 0.880 | 1.184 | 1.550 | 7.700 | 1.317 | 3.93× |

## Peak memory in MiB

Median peak RSS of the process. The output file is separate.

| Command | Threads | Blood | Zig | Zig Safe | Goose | Rust | C |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| [only-depth](cram-only.json) | 1 | **8.0** | 23.2 | 23.1 | 31.8 | 89.2 | 29.4 |
| [only-depth](cram-only.json) | 8 | **55.8** | 107.0 | 103.8 | 156.0 | 265.7 | 130.6 |
| [only-depth](cram-only.json) | 16 | **99.2** | 152.7 | 160.1 | 312.0 | 404.2 | 264.6 |
| [only-depth](cram-only.json) | 32 | **139.3** | 205.8 | 207.9 | 482.0 | 604.1 | 443.0 |
| [base-depth](cram-base.json) | 1 | **23.8** | 64.4 | 75.0 | 179.2 | 552.3 | 172.7 |
| [base-depth](cram-base.json) | 8 | **358.3** | 840.9 | 701.2 | 1020.2 | 2259.3 | 934.5 |
| [base-depth](cram-base.json) | 16 | **531.5** | 1036.4 | 971.1 | 1713.8 | 3510.2 | 1533.2 |
| [base-depth](cram-base.json) | 32 | **569.7** | 1089.9 | 1061.6 | 1759.8 | 7040.5 | 1589.2 |

## CPU seconds

Median user plus system time summed across all threads.

| Command | Threads | Blood | Zig | Zig Safe | Goose | Rust | C |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| [only-depth](cram-only.json) | 1 | 0.84 | **0.74** | 0.87 | 3.13 | 7.48 | 2.04 |
| [only-depth](cram-only.json) | 8 | **0.99** | 1.08 | 1.13 | 3.41 | 8.67 | 2.21 |
| [only-depth](cram-only.json) | 16 | **1.09** | 1.29 | 1.32 | 4.39 | 15.77 | 2.81 |
| [only-depth](cram-only.json) | 32 | **1.23** | 1.26 | 1.30 | 5.27 | 50.30 | 3.39 |
| [base-depth](cram-base.json) | 1 | 2.94 | **2.35** | 3.15 | 7.84 | 13.11 | 6.59 |
| [base-depth](cram-base.json) | 8 | 3.46 | **3.08** | 4.19 | 8.34 | 14.80 | 7.30 |
| [base-depth](cram-base.json) | 16 | 3.72 | **3.48** | 4.69 | 9.58 | 17.24 | 8.34 |
| [base-depth](cram-base.json) | 32 | 3.88 | **3.63** | 4.82 | 10.17 | 22.28 | 8.63 |

## Reproduction

Keep the reference FASTA, its `.fai`, the CRAM and its `.crai` in the
same directory and supply matching inputs to the [replay driver](../../../../replay.py).
Add `--program LABEL=PATH` for each comparison executable.

```sh
make build
python3 bench/replay.py bench/results/2026-12-23/scaling/cram/*.json \
  --data chr20-10mb-ref.cram --data chr20.fa --scratch /dev/shm \
  --out target/repeated-cram
```
