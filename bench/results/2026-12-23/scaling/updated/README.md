# Blood and Zig on the full HG00157 BAM

This is the full 36,861,040,449-byte HG00157 BAM used in the
[earlier Goose trial](https://github.com/sstadick/goose-perbase/blob/e84cc768234f3332237c609fe934178eaf46ebb6/bench/results/official-v010-paper-attempt.json).
The BAM and its BAI match that report by SHA-256. The index lists
696,762,943 mapped and 1,077,174 unmapped records. The reference
dictionary spans 3,217,346,917 bases across 3,366 entries. The
[paper’s data script](https://github.com/sstadick/perbase/blob/c761eb9b4ce53eb6e7110dcb882ee5627b97b0c6/paper/fetch_data.sh)
identifies the source alignment. Re-encoding the same records with a
different toolchain can change the binary hash.

The [driver](../../../../scaling.py) used one-million-base chunks and
the stated `-t` option on a Ryzen 9 3950X. Each process had access to
CPUs 0 through 31. For each program and thread count a separate first
pass sent the entire uncompressed TSV through a pipe for hashing.
The driver required the same output length and SHA-256 across all
configurations for the command.

Timings are medians of three additional rotating runs per configuration.
They include reading the indexed BAM, counting, formatting and writing
to the null device. The verification pass is excluded. The
[chromosome 20 comparison](../current/README.md) measures regular file output.
The [single high-depth interval](../region/README.md) isolates the region
that stopped the original Goose v0.1.0 trial.

Blood used `make build-fresh` with Blood 0.0.19, default CPU settings,
`--opt 3` and no profile data. Its executable hash begins
`4d3d895897fa`. The [smaller BAM and CRAM comparison](../short/README.md)
uses the same executable. Zig is the
[November ReleaseFast build](../ports/README.md#executables). The
[previous whole-genome run](../genome/README.md) includes Goose G3 and
an earlier Blood build.

## Verified TSV output

| Command | Full passes | Bytes per pass | SHA-256 prefix |
| --- | ---: | ---: | --- |
| [only-depth](only.json) | 6 | 24,429,821,675 | `6e76415163045ed9` |
| [base-depth](base.json) | 6 | 167,246,014,586 | `02d7d5861da04cb7` |

## Coverage on the full BAM

Blood had lower median elapsed time and peak RSS at 1, 16 and 32 threads.
On one thread the margin was 1.6%. The slowest Blood run took 199.155 s,
compared with 200.844 s for the fastest Zig run. With 16 threads Blood
took 18.8% less time, using the same median total CPU time to two decimal
places. With 32 threads Blood took 30.7% less time but used 321.47 CPU
seconds versus Zig’s 245.61.

The [earlier Blood build](../genome/README.md) took 218.674, 28.022 and
23.415 s at these settings. This comparison measures separate runs on
the same machine. The Zig executable is identical in both reports, and
its one-thread median also moved, from 206.476 to 201.867 s.

## Base counts on the full BAM

Blood used 34.0%, 68.6% and 65.0% less wall time than Zig at 1, 16
and 32 threads respectively. All three ranges were disjoint. The
fastest Blood setting was 16 threads. It took 61.350 s to format
167.25 GB of TSV, compared with 66.112 s at 32. Peak RSS at 16 was
434 MiB for Blood and 1,731 MiB for Zig.

These gaps are larger than in the [chromosome 20 run](../current/README.md),
which used CPU affinity limits and wrote regular files. The full BAM
also includes [deep regions](../region/README.md) with very different
counting costs. In the earlier single-window experiment at 32 threads,
`base-depth` took 0.348 s for an older Blood build and 9.469 s for
Zig. The whole-genome measurements combine all regions and cannot
attribute the difference to one part of the alignment.

## Elapsed seconds

| Command | Threads | Blood | Zig | Blood speedup vs 1 |
| --- | ---: | ---: | ---: | ---: |
| [only-depth](only.json) | 1 | **198.659** | 201.867 | 1.00× |
| [only-depth](only.json) | 16 | **22.112** | 27.222 | 8.98× |
| [only-depth](only.json) | 32 | **17.867** | 25.769 | 11.12× |
| [base-depth](base.json) | 1 | **375.071** | 568.141 | 1.00× |
| [base-depth](base.json) | 16 | **61.350** | 195.451 | 6.11× |
| [base-depth](base.json) | 32 | **66.112** | 188.969 | 5.67× |

## Peak memory in MiB

Median peak RSS of the process. Timings send output to the null device.

| Command | Threads | Blood | Zig |
| --- | ---: | ---: | ---: |
| [only-depth](only.json) | 1 | **27.2** | 28.4 |
| [only-depth](only.json) | 16 | **57.3** | 76.8 |
| [only-depth](only.json) | 32 | **103.6** | 136.1 |
| [base-depth](base.json) | 1 | **27.2** | 242.5 |
| [base-depth](base.json) | 16 | **433.8** | 1731.1 |
| [base-depth](base.json) | 32 | **482.8** | 3197.7 |

## CPU seconds

Median user plus system time summed across all threads.

| Command | Threads | Blood | Zig |
| --- | ---: | ---: | ---: |
| [only-depth](only.json) | 1 | **198.63** | 201.84 |
| [only-depth](only.json) | 16 | **219.44** | **219.44** |
| [only-depth](only.json) | 32 | 321.47 | **245.61** |
| [base-depth](base.json) | 1 | **375.03** | 568.06 |
| [base-depth](base.json) | 16 | **413.41** | 716.46 |
| [base-depth](base.json) | 32 | **459.92** | 884.69 |

## Historical context

The [paper’s benchmark script](https://github.com/sstadick/perbase/blob/c761eb9b4ce53eb6e7110dcb882ee5627b97b0c6/paper/bench.sh)
wrote regular files and used the Perbase default thread count. The
recorded medians were [1,256.88 seconds for base-depth](https://github.com/sstadick/perbase/blob/c761eb9b4ce53eb6e7110dcb882ee5627b97b0c6/paper/data/outputs/bench_results_base_depth.csv)
and [2,641.32 seconds with mate correction](https://github.com/sstadick/perbase/blob/c761eb9b4ce53eb6e7110dcb882ee5627b97b0c6/paper/data/outputs/bench_results_base_depth_mate_fix.csv).
Those tables lack file checksums and executable identities. They are
historical measurements. Comparing their elapsed times directly with
runs to the null device would mix output and computation costs.

## Repeat the commands

The [replay tool](../../../../replay.py) checks the input, index and
expected TSV hashes. Pass additional `--program Label=PATH` options to
compare more executables. A completed report can also be inspected
without access to the alignment.

```sh
make build-fresh
runs=bench/results/2026-12-23/scaling/updated
python3 bench/thread_tables.py "$runs"/*.json
python3 bench/replay.py --blood target/blood-perbase-fresh "$runs"/*.json \
  --program Zig=/path/to/zig-perbase --data HG00157.final.bam --scratch /dev/shm --out target/updated
```
