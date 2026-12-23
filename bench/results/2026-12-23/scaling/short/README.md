# Blood and Zig on the November depth inputs

This comparison returns to the [10 Mb BAM and dense 100 kb window](../ports/README.md)
and the [10 Mb CRAM](../cram/README.md) from the
[November benchmarks](../../../2026-11-26/zig/README.md).
Both engines received `-t N -c 1000000`. The BAM has 2,239,035 mapped
reads in `chr20:[10000000,20000000)`. The CRAM run supplied the indexed
FASTA with `-r`. This adds a reference column to `base-depth`. The
dense BAM has 101,141 mapped reads and adds `-m -Z -T 2 -L 2` to
resolve mate overlaps and write BGZF with two compression workers.
This window fits in one counting job.

The [driver](../../../../scaling.py) alternated engines and rotated
thread budgets. Each time is the median of three runs on a 16-core
Ryzen 9 3950X with all 32 logical CPUs available. The clock includes
startup and writing a regular file on tmpfs. All 144 files matched the
expected decoded TSV lengths and SHA-256 digests, checked after timing.

Blood used `make build-fresh` with Blood 0.0.19, `--opt 3` and no
profile data. Zig used the [November ReleaseFast executable](../ports/README.md#executables).
The JSON files contain the binary and input hashes, flags and raw
measurements. Compared with the [earlier comparison on the full chromosome](../matched/README.md),
the [BAM parser](../../../../../packages/seqair/README.md) can now
validate medium-length names with two vector loads. The
[decimal cursor](../../../../../packages/bstr/README.md#write-coordinate-pairs)
can reuse digits between ordinary depth runs as well as individual positions.
For alignments without tags or an extended CIGAR the [encoder](../../../../../packages/seqair/README.md#output)
can now return a validated record without parsing its own output again.

Blood had the lower median elapsed time and peak memory in all 24
settings. The three-run elapsed time ranges were disjoint in every case.
Total CPU time favored Blood in 23 settings.

At one thread on CRAM, `only-depth` took 0.637 s with Blood and 0.665 s
with Zig. The same command on BAM took 0.601 s with Blood and 0.633 s
with Zig. Ten one-million-base chunks account for most of the work on
the 10 Mb BAM. More workers sometimes increased wall time.

## Elapsed seconds

| Command | Threads | Blood | Zig | Blood speedup vs 1 |
| --- | ---: | ---: | ---: | ---: |
| [only-depth · BAM](bam-only.json) | 1 | **0.601** | 0.633 | 1.00× |
| [only-depth · BAM](bam-only.json) | 8 | **0.104** | 0.138 | 5.78× |
| [only-depth · BAM](bam-only.json) | 16 | **0.081** | 0.151 | 7.43× |
| [only-depth · BAM](bam-only.json) | 32 | **0.101** | 0.130 | 5.96× |
| [base-depth · BAM](bam-base.json) | 1 | **1.191** | 1.633 | 1.00× |
| [base-depth · BAM](bam-base.json) | 8 | **0.481** | 0.547 | 2.48× |
| [base-depth · BAM](bam-base.json) | 16 | **0.485** | 0.537 | 2.45× |
| [base-depth · BAM](bam-base.json) | 32 | **0.472** | 0.574 | 2.52× |
| [only-depth · CRAM](cram-only.json) | 1 | **0.637** | 0.665 | 1.00× |
| [only-depth · CRAM](cram-only.json) | 8 | **0.174** | 0.276 | 3.66× |
| [only-depth · CRAM](cram-only.json) | 16 | **0.147** | 0.288 | 4.34× |
| [only-depth · CRAM](cram-only.json) | 32 | **0.144** | 0.369 | 4.42× |
| [base-depth · CRAM](cram-base.json) | 1 | **1.752** | 1.960 | 1.00× |
| [base-depth · CRAM](cram-base.json) | 8 | **0.541** | 0.719 | 3.24× |
| [base-depth · CRAM](cram-base.json) | 16 | **0.561** | 0.782 | 3.12× |
| [base-depth · CRAM](cram-base.json) | 32 | **0.548** | 0.877 | 3.20× |
| [only-depth -m (BGZF) · Dense BAM](spike-only.json) | 1 | **0.036** | 0.048 | 1.00× |
| [only-depth -m (BGZF) · Dense BAM](spike-only.json) | 8 | **0.033** | 0.048 | 1.09× |
| [only-depth -m (BGZF) · Dense BAM](spike-only.json) | 16 | **0.033** | 0.048 | 1.09× |
| [only-depth -m (BGZF) · Dense BAM](spike-only.json) | 32 | **0.033** | 0.049 | 1.10× |
| [base-depth -m (BGZF) · Dense BAM](spike-base.json) | 1 | **0.057** | 0.076 | 1.00× |
| [base-depth -m (BGZF) · Dense BAM](spike-base.json) | 8 | **0.057** | 0.073 | 1.00× |
| [base-depth -m (BGZF) · Dense BAM](spike-base.json) | 16 | **0.058** | 0.072 | 0.98× |
| [base-depth -m (BGZF) · Dense BAM](spike-base.json) | 32 | **0.057** | 0.074 | 1.00× |

## Peak memory in MiB

Median peak RSS of the process. The output file is separate.

| Command | Threads | Blood | Zig |
| --- | ---: | ---: | ---: |
| [only-depth · BAM](bam-only.json) | 1 | **9.8** | 10.2 |
| [only-depth · BAM](bam-only.json) | 8 | **14.8** | 28.9 |
| [only-depth · BAM](bam-only.json) | 16 | **31.2** | 56.1 |
| [only-depth · BAM](bam-only.json) | 32 | **63.5** | 81.0 |
| [base-depth · BAM](bam-base.json) | 1 | **6.8** | 44.3 |
| [base-depth · BAM](bam-base.json) | 8 | **341.8** | 596.2 |
| [base-depth · BAM](bam-base.json) | 16 | **403.0** | 826.8 |
| [base-depth · BAM](bam-base.json) | 32 | **396.5** | 794.8 |
| [only-depth · CRAM](cram-only.json) | 1 | **11.6** | 23.2 |
| [only-depth · CRAM](cram-only.json) | 8 | **65.7** | 111.0 |
| [only-depth · CRAM](cram-only.json) | 16 | **93.3** | 151.7 |
| [only-depth · CRAM](cram-only.json) | 32 | **95.8** | 207.1 |
| [base-depth · CRAM](cram-base.json) | 1 | **21.4** | 64.9 |
| [base-depth · CRAM](cram-base.json) | 8 | **395.7** | 800.2 |
| [base-depth · CRAM](cram-base.json) | 16 | **488.4** | 1032.8 |
| [base-depth · CRAM](cram-base.json) | 32 | **477.0** | 1088.1 |
| [only-depth -m (BGZF) · Dense BAM](spike-only.json) | 1 | **9.2** | 15.3 |
| [only-depth -m (BGZF) · Dense BAM](spike-only.json) | 8 | **9.8** | 15.7 |
| [only-depth -m (BGZF) · Dense BAM](spike-only.json) | 16 | **9.8** | 15.9 |
| [only-depth -m (BGZF) · Dense BAM](spike-only.json) | 32 | **9.8** | 16.4 |
| [base-depth -m (BGZF) · Dense BAM](spike-base.json) | 1 | **10.0** | 28.1 |
| [base-depth -m (BGZF) · Dense BAM](spike-base.json) | 8 | **11.5** | 31.8 |
| [base-depth -m (BGZF) · Dense BAM](spike-base.json) | 16 | **11.2** | 32.1 |
| [base-depth -m (BGZF) · Dense BAM](spike-base.json) | 32 | **11.8** | 32.6 |

## CPU seconds

Median user plus system time summed across all threads.

| Command | Threads | Blood | Zig |
| --- | ---: | ---: | ---: |
| [only-depth · BAM](bam-only.json) | 1 | **0.65** | 0.67 |
| [only-depth · BAM](bam-only.json) | 8 | **0.70** | 0.77 |
| [only-depth · BAM](bam-only.json) | 16 | **0.90** | 0.99 |
| [only-depth · BAM](bam-only.json) | 32 | 1.32 | **0.97** |
| [base-depth · BAM](bam-base.json) | 1 | **1.70** | 2.05 |
| [base-depth · BAM](bam-base.json) | 8 | **1.75** | 2.32 |
| [base-depth · BAM](bam-base.json) | 16 | **1.87** | 2.63 |
| [base-depth · BAM](bam-base.json) | 32 | **1.86** | 2.66 |
| [only-depth · CRAM](cram-only.json) | 1 | **0.69** | 0.71 |
| [only-depth · CRAM](cram-only.json) | 8 | **0.78** | 1.06 |
| [only-depth · CRAM](cram-only.json) | 16 | **0.88** | 1.21 |
| [only-depth · CRAM](cram-only.json) | 32 | **0.88** | 1.24 |
| [base-depth · CRAM](cram-base.json) | 1 | **2.28** | 2.37 |
| [base-depth · CRAM](cram-base.json) | 8 | **2.37** | 3.03 |
| [base-depth · CRAM](cram-base.json) | 16 | **2.55** | 3.63 |
| [base-depth · CRAM](cram-base.json) | 32 | **2.55** | 3.63 |
| [only-depth -m (BGZF) · Dense BAM](spike-only.json) | 1 | **0.03** | 0.04 |
| [only-depth -m (BGZF) · Dense BAM](spike-only.json) | 8 | **0.02** | 0.03 |
| [only-depth -m (BGZF) · Dense BAM](spike-only.json) | 16 | **0.02** | 0.03 |
| [only-depth -m (BGZF) · Dense BAM](spike-only.json) | 32 | **0.02** | 0.04 |
| [base-depth -m (BGZF) · Dense BAM](spike-base.json) | 1 | **0.05** | 0.07 |
| [base-depth -m (BGZF) · Dense BAM](spike-base.json) | 8 | **0.06** | 0.07 |
| [base-depth -m (BGZF) · Dense BAM](spike-base.json) | 16 | **0.06** | 0.07 |
| [base-depth -m (BGZF) · Dense BAM](spike-base.json) | 32 | **0.05** | 0.07 |

## Repeating the comparison

Prepare the [inputs](../../../../fixtures.md) and set `data` to the
directory containing the BAM, CRAM, FASTA and dense BAM with their
indexes. The preparation script creates the 10 Mb BAM. For the CRAM,
FASTA and dense window use the [original files](../../../../fixtures.md#other-inputs).
Update the file names below to match local paths. Supply the original
executable or a local Zig build.

```sh
make build-fresh
python3 bench/replay.py bench/results/2026-12-23/scaling/short/*.json \
  --data "$data/window.bam" --data "$data/window.cram" \
  --data "$data/chr20.fa" --data "$data/spike.bam" \
  --blood target/blood-perbase-fresh --program Zig=/path/to/zig-perbase \
  --scratch /dev/shm --out target/repeat-short
python3 bench/compare.py target/repeat-short --against Zig
```
