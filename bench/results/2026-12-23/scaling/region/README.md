# The chromosome 1 region that exceeded the original Goose limit

The [Goose v0.1.0 benchmark](https://github.com/sstadick/goose-perbase/blob/e84cc768234f3332237c609fe934178eaf46ebb6/bench/results/official-v010-paper-attempt.json)
stopped on the first million-base window starting at 125,000,000 on
chromosome 1. An independent fetch found 674,303 mapped reads. Including
auxiliary tags, the old reader needed more than its 256 MiB payload limit.
This is a regression check on a single region of the full 36,861,040,449-byte
HG00157 BAM. Both the BAM and the index match that report by SHA-256.

All programs received one BED interval, `-t 32 -c 1000000` and their
default region limits. This workload has only one region. Treat it as a
check of read handling and peak memory. The three-run medians include
writing a regular file on tmpfs. The [driver](../../../../scaling.py)
verified the output of every timed run, including the Rust control.
Blood here is the [Decimal build](../decimal/README.md), before the
BAM reader and TSV changes. Goose in the table is a later build than v0.1.0. See the
[comparison builds](../ports/README.md#executables) and [tuned
executables](../README.md).

The mate case uses `-m` with the default resolution policy. Across both
cases all 36 files matched their respective Rust outputs. The plain case
produced 10,318,041 bytes and the mate case produced 10,323,893 bytes.

## Elapsed seconds

| Command | Threads | Blood | Zig | Rust R7 | Goose G3 | Rust | Goose |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| [base-depth](base.json) | 32 | **0.348** | 9.469 | 2.783 | 3.389 | 11.939 | 3.582 |
| [base-depth -m](mates.json) | 32 | **0.539** | 19.420 | 3.315 | 3.440 | 53.586 | 3.550 |

## Peak memory in MiB

Median peak RSS of the process. The output file is separate.

| Command | Threads | Blood | Zig | Rust R7 | Goose G3 | Rust | Goose |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| [base-depth](base.json) | 32 | **27.0** | 103.6 | 366.7 | 339.8 | 5114.4 | 339.2 |
| [base-depth -m](mates.json) | 32 | **93.6** | 107.8 | 373.8 | 373.2 | 5123.6 | 372.2 |

## CPU seconds

Median user plus system time summed across all threads.

| Command | Threads | Blood | Zig | Rust R7 | Goose G3 | Rust | Goose |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| [base-depth](base.json) | 32 | **0.34** | 9.46 | 2.79 | 3.39 | 12.12 | 3.58 |
| [base-depth -m](mates.json) | 32 | **0.54** | 19.41 | 3.32 | 3.44 | 53.78 | 3.55 |

## Reproduction

```sh
printf 'chr1\t125000000\t126000000\n' > target/region.bed
python3 bench/replay.py bench/results/2026-12-23/scaling/region/*.json \
  --data HG00157.final.bam --data target/region.bed --scratch /dev/shm \
  --program Rust=/path/to/perbase --out target/region
```

Blood counts packed bases as records arrive. With mate resolution it
retains batches and the overlaps that can affect later positions. Its
[logical payload limit](../../../../../bins/perbase/README.md#base-depth)
counts read names, expanded bases, qualities and CIGAR words. The default
is 4,294,967,295 bytes. It does not include auxiliary tags or predict
process RSS.
