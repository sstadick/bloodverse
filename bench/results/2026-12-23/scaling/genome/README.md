# Earlier whole-genome comparison with Goose G3

See the [newer Blood and Zig comparison](../updated/README.md) on the
same BAM for a later unprofiled build.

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
[chromosome 20 comparison](../README.md) measures regular file output.
The [single high-depth interval](../region/README.md) isolates the region
that stopped the original Goose v0.1.0 trial.

Blood uses the reproducible [Clean build](../compiler/README.md) with
`--opt 3` and default CPU settings. Its executable hash begins
`40688fff02d6`. The [chromosome 20 comparison](../README.md) uses
the same sources compiled in the development checkout. Zig is the
[ReleaseFast build](../ports/README.md#executables), and Goose G3 is
the [tuned build](../README.md).

## Verified TSV output

| Command | Full passes | Bytes per pass | SHA-256 prefix |
| --- | ---: | ---: | --- |
| [only-depth](only.json) | 9 | 24,429,821,675 | `6e76415163045ed9` |

For `only-depth`, Zig led at one and 16 threads. At 16 the ranges
overlap. Blood led at 32 threads and used 217 MiB, compared with
137 MiB for Zig and 997 MiB for Goose G3. At 32 Zig needed fewer
total CPU seconds than Blood (244 compared with 286).

## Elapsed seconds

| Command | Threads | Blood | Zig | Goose G3 | Blood speedup vs 1 |
| --- | ---: | ---: | ---: | ---: | ---: |
| [only-depth](only.json) | 1 | 218.674 | **206.476** | 236.254 | 1.00× |
| [only-depth](only.json) | 16 | 28.022 | **27.010** | 36.531 | 7.80× |
| [only-depth](only.json) | 32 | **23.415** | 25.614 | 35.271 | 9.34× |

## Peak memory in MiB

Median peak RSS of the process. Timings send output to the null device.

| Command | Threads | Blood | Zig | Goose G3 |
| --- | ---: | ---: | ---: | ---: |
| [only-depth](only.json) | 1 | 32.8 | **28.4** | 59.8 |
| [only-depth](only.json) | 16 | 109.1 | **77.0** | 478.8 |
| [only-depth](only.json) | 32 | 217.3 | **136.5** | 996.8 |

## CPU seconds

Median user plus system time summed across all threads.

| Command | Threads | Blood | Zig | Goose G3 |
| --- | ---: | ---: | ---: | ---: |
| [only-depth](only.json) | 1 | 218.64 | **205.84** | 241.36 |
| [only-depth](only.json) | 16 | 233.71 | **218.11** | 259.25 |
| [only-depth](only.json) | 32 | 285.54 | **243.81** | 273.33 |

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
runs=bench/results/2026-12-23/scaling/genome
python3 bench/thread_tables.py "$runs"/*.json
python3 bench/replay.py --blood target/blood-perbase-fresh "$runs"/*.json \
  --data HG00157.final.bam --scratch /dev/shm --out target/genome
```
