# How the Perbase results changed on 26 November

Mojo had the lowest median on all four 10 Mb BAM comparisons in the
first set. Goose led both external-reference CRAM runs. Later that day
Zig ReleaseFast led all six. The Rust, Mojo and Goose executable hashes
stayed fixed throughout. Bloodverse retested those same binaries and
the last Zig builds in [December](../../2026-12-23/scaling/ports/README.md).

[Measured times and hashes](summary.csv) · [Samples](runs.json) ·
[Goose compiler comparison](../README.md) ·
[Current tables](../../2026-12-23/scaling/overview.md)

## Depth

Median wall seconds. Bold marks the lowest median in a row.
A dash indicates an unmeasured program. Dense means the 100 kb
spike window with mate handling and BGZF output using `-Z -T2`.
The other depth cases wrote plain TSV. CRAM used the chromosome 20 FASTA.

| Input | Command | `-t` | Zig build | Zig fast | Zig safe | Mojo | Goose | Rust |
| --- | --- | ---: | --- | ---: | ---: | ---: | ---: | ---: |
| 10 Mb BAM | `only-depth` | 1 | 1 MiB | 0.892 | 1.051 | **0.839** | 0.950 | 5.398 |
| 10 Mb BAM | `only-depth` | 1 | Tuned | **0.674** | 0.706 | 0.822 | 0.920 | 5.221 |
| 10 Mb BAM | `only-depth` | 1 | Release | **0.673** | 0.709 | 0.828 | 0.941 | 5.224 |
| 10 Mb BAM | `only-depth` | 8 | 1 MiB | 0.422 | 0.495 | **0.218** | 0.278 | 2.235 |
| 10 Mb BAM | `only-depth` | 8 | Tuned | **0.209** | 0.212 | 0.219 | 0.279 | 2.404 |
| 10 Mb BAM | `only-depth` | 8 | Release | **0.171** | 0.196 | 0.219 | 0.273 | 2.267 |
| 10 Mb BAM | `base-depth` | 1 | 1 MiB | 6.125 | 9.063 | **3.260** | 4.925 | 8.132 |
| 10 Mb BAM | `base-depth` | 1 | Tuned | **1.957** | 2.280 | 3.329 | 4.999 | 8.465 |
| 10 Mb BAM | `base-depth` | 1 | Release | **1.941** | 2.229 | 3.166 | 4.847 | 8.146 |
| 10 Mb BAM | `base-depth` | 8 | 1 MiB | 5.496 | 8.250 | **1.007** | 1.290 | 5.060 |
| 10 Mb BAM | `base-depth` | 8 | Tuned | **0.764** | 0.987 | 0.995 | 1.312 | 5.018 |
| 10 Mb BAM | `base-depth` | 8 | Release | **0.746** | 0.914 | 1.005 | 1.316 | 5.063 |
| 10 Mb CRAM | `only-depth` | 8 | 1 MiB | 0.798 | 0.885 | — | **0.785** | 2.333 |
| 10 Mb CRAM | `only-depth` | 8 | Tuned | **0.293** | 0.307 | — | 0.789 | 2.486 |
| 10 Mb CRAM | `only-depth` | 8 | Release | **0.264** | 0.310 | — | 0.804 | 2.310 |
| 10 Mb CRAM | `base-depth` | 8 | 1 MiB | 6.646 | 9.501 | — | **1.845** | 5.440 |
| 10 Mb CRAM | `base-depth` | 8 | Tuned | **0.926** | 1.159 | — | 1.827 | 5.422 |
| 10 Mb CRAM | `base-depth` | 8 | Release | **0.969** | 1.175 | — | 1.789 | 5.426 |
| Dense BAM | `only-depth -m` | 8 | 1 MiB | **0.072** | 0.075 | 0.080 | 0.110 | 0.565 |
| Dense BAM | `only-depth -m` | 8 | Tuned | 0.052 | **0.047** | 0.077 | 0.109 | 0.560 |
| Dense BAM | `only-depth -m` | 8 | Release | 0.053 | **0.046** | 0.078 | 0.120 | 0.551 |
| Dense BAM | `base-depth -m` | 8 | 1 MiB | 1.034 | 1.215 | **0.348** | 0.360 | 4.304 |
| Dense BAM | `base-depth -m` | 8 | Tuned | **0.072** | 0.081 | 0.354 | 0.364 | 4.369 |
| Dense BAM | `base-depth -m` | 8 | Release | **0.071** | 0.078 | 0.349 | 0.360 | 4.244 |

## What changed in Zig

The earliest build here used a 1 MiB output queue. Zigverse revision
`183d3a3` sized the queue using expected chunk output and the memory
budget. Two additional comparisons ran the previous and revised builds
in the same rotation on `base-depth -t 8` using the 10 Mb BAM.

| Trial | 1 MiB | Resized | Resized with buffered I/O | Mojo | Goose | Rust |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| Wall only | 5.569 | 2.262 | — | **1.014** | 1.335 | 5.153 |
| With RSS | 5.540 | 2.247 | 2.192 | **1.003** | 1.299 | 5.071 |

The queue change cut elapsed time by about 59% in both comparisons.
Median peak RSS rose from 26.2 to 293.0 MiB in the second. Both builds
still took longer than Mojo and Goose. The [CSV](summary.csv) includes
ReleaseSafe and RSS where measured.

The Zigverse development notes then describe direct counting over CIGAR
runs (`2eaf40c`), borrowed BAM records, ordered output blocks and
selective CRAM decoding (`1a3b121`, tuned). The release checkpoint
(`1f771ff`) aligned coverage work to index bins, formatted coordinates
with lookup tables and overlapped input and output for TSV merging.
Several changes landed between measurements. The table cannot assign
a separate speedup to each one.

## Merge-adjacent

Both comparisons used the release builds. The first million rows used
`-Z -T 4 -L 2`. The complete chromosome 20 TSV used plain output.

| Input | Zig fast io_uring | Zig safe io_uring | Zig fast threaded | Zig fast buffered | Mojo | Goose | Rust |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| 1M rows | 0.167 | **0.166** | 0.169 | 0.170 | 0.678 | 0.193 | 0.211 |
| Full TSV | **1.945** | 1.972 | 2.225 | 2.271 | 14.969 | 4.165 | 4.524 |

## Recheck

The November runs pinned the whole process to CPUs 0–7 on a Ryzen 9
3950X. Each program had a warmup. Timed rounds rotated the order and
measured regular file output through close without `fsync`. There
were three rounds, except for seven in the tuned and release
`bam-only-depth-t8` reports. The December runs use different CPU and
output settings. Compare programs within each row.

The [checker](../../../zig_archive.py) recomputes 141 medians from 463
timed invocations across 28 reports, including the paired controls.
It matches input and decoded output SHA-256 to ten December cases,
checks the executable hashes and validates plain output lengths.
Five of the six CRAM reports include the FASTA digest. The earliest
`only-depth` records only the reference filename.

```sh
python3 bench/zig_archive.py
python3 bench/zig_archive.py --csv | cmp - bench/results/2026-11-26/zig/summary.csv
```

The archive is self-contained. To check it against a local Zigverse
checkout with commit `17bdeb348ab619db53feba763fdfa97ba210ee94`,
run the following from the Bloodverse root. The extractor keeps each
original report's SHA-256 and removes local paths.

```sh
python3 bench/zig_archive.py --extract ../zig-projects/zigverse | cmp - bench/results/2026-11-26/zig/runs.json
```
