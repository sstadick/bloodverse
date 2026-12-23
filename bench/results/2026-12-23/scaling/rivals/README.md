# Chromosome 20 before byte interning and decimal pairs

See the [follow-up comparison](../matched/README.md) for the same tests
after moving those operations into `bstr`.

Blood and Zig ReleaseFast read the same [HG00157 chromosome 20 BAM](../../../../fixtures.md)
and the 20,675,663-row TSV from its `only-depth` output. Each cell
reports the median of three interleaved runs. The [driver](../../../../scaling.py)
timed startup, reading, computation and writing a complete regular file
to tmpfs. It then decompressed BGZF where applicable, checked the decoded
TSV length and SHA-256, and removed the file. All 174 outputs matched the
checksums used for the [original comparison](../README.md).

Both programs ran on the first N logical CPUs of a Ryzen 9 3950X with
16 cores and 32 hardware threads. The affinity mask covered the entire
process, including any helper threads. Both programs received `-t N`
for depth and `-T N` for BGZF compression during merge. Depth used
one-million-base chunks and merge used level 2 compression. Plain
merge is serial.

Blood used `make build-fresh` with Blood 0.0.19 and the default CPU
target. It has no profile data. Zig is the
[November ReleaseFast build](../../../2026-11-26/zig/README.md).
Each JSON file records both executable hashes, input hashes, CPU masks
and all raw timings. The [benchmark guide](../../../../README.md) explains
how to run these cases.

Ordinary `only-depth` wrote 551,523,443 bytes. The `-x` mode counts
reference skips differently and wrote 551,919,637 bytes. Outputs
match within each mode.

On this build Blood took less wall time in 27 of 29 settings. The
two exceptions were on one CPU. With `only-depth -n`, Blood took
5.951 s and Zig took 5.808 s. With `only-depth -m`, the medians
were 4.737 s and 4.718 s and the measured ranges overlapped. Those
cases motivated further work on decimal formatting and mate handling.

Ordinary `only-depth` on 16 CPUs took 0.420 s for Blood and 0.747 s
for Zig. Using 32 CPUs in Blood raised elapsed time to 0.459 s and
CPU time from 5.12 to 6.83 seconds. All 16 physical cores were already
in use with the smaller mask. The fastest thread setting depends on
the command and machine.

## Elapsed seconds

| Command | Threads | Blood | Zig | Blood speedup vs 1 |
| --- | ---: | ---: | ---: | ---: |
| [only-depth](only.json) | 1 | **4.369** | 4.599 | 1.00× |
| [only-depth](only.json) | 8 | **0.709** | 0.967 | 6.16× |
| [only-depth](only.json) | 16 | **0.420** | 0.747 | 10.40× |
| [only-depth](only.json) | 32 | **0.459** | 0.744 | 9.51× |
| [only-depth -x](fast.json) | 1 | **4.382** | 4.581 | 1.00× |
| [only-depth -x](fast.json) | 8 | **0.701** | 0.968 | 6.25× |
| [only-depth -x](fast.json) | 16 | **0.410** | 0.725 | 10.69× |
| [only-depth -x](fast.json) | 32 | **0.448** | 0.744 | 9.79× |
| [only-depth -m](pairs.json) | 1 | 4.737 | **4.718** | 1.00× |
| [only-depth -m](pairs.json) | 8 | **0.957** | 1.033 | 4.95× |
| [only-depth -m](pairs.json) | 16 | **0.689** | 0.803 | 6.87× |
| [only-depth -m](pairs.json) | 32 | **0.640** | 0.730 | 7.40× |
| [only-depth -n](individual.json) | 1 | 5.951 | **5.808** | 1.00× |
| [only-depth -n](individual.json) | 8 | **0.999** | 1.438 | 5.96× |
| [only-depth -n](individual.json) | 16 | **1.008** | 1.432 | 5.90× |
| [only-depth -n](individual.json) | 32 | **1.120** | 1.347 | 5.31× |
| [base-depth](base.json) | 1 | **9.424** | 11.917 | 1.00× |
| [base-depth](base.json) | 8 | **2.254** | 2.435 | 4.18× |
| [base-depth](base.json) | 16 | **2.086** | 2.200 | 4.52× |
| [base-depth](base.json) | 32 | **2.123** | 2.468 | 4.44× |
| [base-depth -m](mates.json) | 1 | **10.677** | 16.946 | 1.00× |
| [base-depth -m](mates.json) | 8 | **2.418** | 3.438 | 4.42× |
| [base-depth -m](mates.json) | 16 | **2.217** | 3.111 | 4.82× |
| [base-depth -m](mates.json) | 32 | **2.178** | 3.185 | 4.90× |
| [merge-adjacent (BGZF)](merge.json) | 1 | **1.814** | 4.051 | 1.00× |
| [merge-adjacent (BGZF)](merge.json) | 8 | **1.094** | 2.908 | 1.66× |
| [merge-adjacent (BGZF)](merge.json) | 16 | **0.981** | 2.861 | 1.85× |
| [merge-adjacent (BGZF)](merge.json) | 32 | **0.932** | 2.707 | 1.95× |
| [merge-adjacent (plain)](serial.json) | 1 | **0.859** | 2.020 | 1.00× |

## Peak memory in MiB

Median peak RSS of the process. The output file is separate.

| Command | Threads | Blood | Zig |
| --- | ---: | ---: | ---: |
| [only-depth](only.json) | 1 | **7.5** | 10.5 |
| [only-depth](only.json) | 8 | **19.5** | 29.8 |
| [only-depth](only.json) | 16 | **37.2** | 58.5 |
| [only-depth](only.json) | 32 | **72.5** | 113.1 |
| [only-depth -x](fast.json) | 1 | **7.5** | 10.5 |
| [only-depth -x](fast.json) | 8 | **20.0** | 30.3 |
| [only-depth -x](fast.json) | 16 | **37.5** | 57.3 |
| [only-depth -x](fast.json) | 32 | **73.0** | 113.6 |
| [only-depth -m](pairs.json) | 1 | **15.9** | 18.1 |
| [only-depth -m](pairs.json) | 8 | **70.6** | 73.0 |
| [only-depth -m](pairs.json) | 16 | 140.7 | **129.0** |
| [only-depth -m](pairs.json) | 32 | 280.8 | **247.5** |
| [only-depth -n](individual.json) | 1 | **7.5** | 10.5 |
| [only-depth -n](individual.json) | 8 | 31.8 | **30.2** |
| [only-depth -n](individual.json) | 16 | 64.5 | **57.7** |
| [only-depth -n](individual.json) | 32 | 131.0 | **113.9** |
| [base-depth](base.json) | 1 | **5.8** | 44.8 |
| [base-depth](base.json) | 8 | **339.0** | 565.8 |
| [base-depth](base.json) | 16 | **405.8** | 1171.3 |
| [base-depth](base.json) | 32 | **450.8** | 2372.2 |
| [base-depth -m](mates.json) | 1 | **14.0** | 219.0 |
| [base-depth -m](mates.json) | 8 | **356.2** | 1091.3 |
| [base-depth -m](mates.json) | 16 | **630.2** | 1893.1 |
| [base-depth -m](mates.json) | 32 | **663.7** | 3752.8 |
| [merge-adjacent (BGZF)](merge.json) | 1 | **3.5** | 5.2 |
| [merge-adjacent (BGZF)](merge.json) | 8 | **6.2** | 9.2 |
| [merge-adjacent (BGZF)](merge.json) | 16 | **8.8** | 14.0 |
| [merge-adjacent (BGZF)](merge.json) | 32 | **13.5** | 23.2 |
| [merge-adjacent (plain)](serial.json) | 1 | **3.0** | 4.8 |

## CPU seconds

Median user plus system time summed across all threads.

| Command | Threads | Blood | Zig |
| --- | ---: | ---: | ---: |
| [only-depth](only.json) | 1 | **4.36** | 4.59 |
| [only-depth](only.json) | 8 | **4.96** | 5.15 |
| [only-depth](only.json) | 16 | **5.12** | 5.35 |
| [only-depth](only.json) | 32 | 6.83 | **6.25** |
| [only-depth -x](fast.json) | 1 | **4.37** | 4.56 |
| [only-depth -x](fast.json) | 8 | **4.93** | 5.02 |
| [only-depth -x](fast.json) | 16 | **5.12** | 5.44 |
| [only-depth -x](fast.json) | 32 | 6.65 | **6.22** |
| [only-depth -m](pairs.json) | 1 | 4.73 | **4.70** |
| [only-depth -m](pairs.json) | 8 | 5.33 | **5.30** |
| [only-depth -m](pairs.json) | 16 | **5.51** | 5.60 |
| [only-depth -m](pairs.json) | 32 | 7.17 | **6.76** |
| [only-depth -n](individual.json) | 1 | 5.94 | **5.79** |
| [only-depth -n](individual.json) | 8 | 6.53 | **6.29** |
| [only-depth -n](individual.json) | 16 | 7.57 | **6.84** |
| [only-depth -n](individual.json) | 32 | 10.14 | **7.39** |
| [base-depth](base.json) | 1 | **9.41** | 11.90 |
| [base-depth](base.json) | 8 | **10.50** | 13.49 |
| [base-depth](base.json) | 16 | **11.96** | 14.61 |
| [base-depth](base.json) | 32 | **11.91** | 20.56 |
| [base-depth -m](mates.json) | 1 | **10.66** | 16.93 |
| [base-depth -m](mates.json) | 8 | **11.95** | 19.24 |
| [base-depth -m](mates.json) | 16 | **12.80** | 22.96 |
| [base-depth -m](mates.json) | 32 | **13.40** | 33.58 |
| [merge-adjacent (BGZF)](merge.json) | 1 | **1.80** | 4.04 |
| [merge-adjacent (BGZF)](merge.json) | 8 | **3.01** | 6.77 |
| [merge-adjacent (BGZF)](merge.json) | 16 | **3.33** | 7.50 |
| [merge-adjacent (BGZF)](merge.json) | 32 | **4.32** | 10.12 |
| [merge-adjacent (plain)](serial.json) | 1 | **0.85** | 2.01 |

## What changed

- The [BAM reader](../../../../../packages/seqair/README.md) processes
  multiple records in a decoded buffer and reuses a description of tag
  boundaries. The fast path still checks types, string contents for
  embedded NULs, and terminators.
- [Parallel coverage](../../../../../bins/perbase/README.md#only-depth)
  divides a large BAM job into smaller queries and rejoins equal-depth
  runs across internal cuts. The public chunk boundaries remain visible.
- [Read admission](../../../../../packages/pileup/README.md#optional-depth-limit)
  compacts expired ends in batches before switching to a heap for dense
  cases. Perbase also avoids retaining quality scores when no comparison
  needs them.
- [Mate resolution](../../../../../bins/perbase/README.md#mate-resolution)
  handles disjoint groups with a shared name independently. This keeps
  more pairs on the path that applies one mask over the overlapping span.

## Repeating the comparison

Rebuild and prepare the [benchmark inputs](../../../../fixtures.md).
The [replay command](../../../../perbase.md#replay-a-saved-table)
validates the BAM, BAI, merge input, command options and output hashes.
Replace the executable paths with your local comparison builds, or
omit `--program` to measure only Blood.

```sh
make build-fresh
data=target/hg00157
python3 bench/replay.py bench/results/2026-12-23/scaling/rivals/*.json \
  --data "$data/chr20.bam" --data "$data/depth.tsv" --scratch /dev/shm \
  --blood target/blood-perbase-fresh --program Zig=/path/to/zig-perbase \
  --out target/repeat-rivals
python3 bench/thread_tables.py target/repeat-rivals/*.json
```
