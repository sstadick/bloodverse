# Perbase on the earlier BAM and TSV datasets

Each time is the median of three new runs on the same Ryzen 9 3950X
as the [full chromosome 20 benchmarks](../README.md), with all 32
logical CPUs available. Wall times include opening the input, parsing
and writing a regular file on tmpfs. Per-process peak RSS excludes that
file. The [driver](../../../../scaling.py) checks the size and SHA-256
of the uncompressed result outside the timer. All workloads have
independent expected hashes from the earlier comparisons.

| Command | Input | Options |
| --- | --- | --- |
| `only-depth` and `base-depth` | 10 Mb chromosome 20 BAM, 2,239,035 mapped reads | `-t N -c 1000000` |
| Depth with `-m` | High-depth window, 101,141 mapped reads | `-m -t N -c 1000000 -Z -T 2 -L 2` |
| `merge-adjacent`, BGZF | First million TSV rows with header | `-Z -T N -L 2` |
| `merge-adjacent`, plain | All 20,675,663 TSV rows with header | Serial |

The 10 Mb BAM retains the complete reference dictionary. Most references
are empty. The subset covers `chr20:[10000000,20000000)`. Ten 1 Mb
chunks carry the main workload. Two neighboring chunks see 28 and 15
boundary-crossing reads. Extra workers need finer subdivisions to
share this work. The dense `chr1:[155850000,155950000)` window fits
inside one chunk. Its two compression workers stay fixed.
The [CRAM comparison](../cram/README.md) uses the same 10 Mb interval.

## Executables

Zig and Zig Safe are the Zig 0.17.1 native ReleaseFast and ReleaseSafe
builds. Goose is the Gooseverse nightly build of Goose Perbase at
`e84cc768`. Rust is native Perbase 1.4.1. Mojo is Mojoverse's
`mojo-perbase` 0.1.0 built with `1.3.0.dev2026112605`.
All five executables match the SHA-256 values in the Zigverse release
checkpoints. C is `c-perbase` from the sibling C project. The comparison
uses the default output backend for each program. See the JSON files
for exact builds and input identities. Rust and Goose here differ from
the tuned R7 and G3 executables.

## Findings

Blood had the lowest median wall time in 15 of the 22 settings and
Zig ReleaseFast in the other seven. All 462 runs matched their expected
decoded TSV hashes. The 10 Mb BAM separates the two tasks clearly.

- Zig was faster at every budget for `only-depth`. At 32 threads it took
  0.121 s compared with 0.168 s for Blood.
- Blood was faster at every budget for `base-depth`. At 16 threads it
  took 0.491 s and 396 MiB compared with 0.568 s and 820 MiB for Zig.
  Blood's best elapsed time was 0.488 s at eight threads.
- Plain merge took 0.942 s for Blood and 1.825 s for Zig. The file is
  already mostly merged. For longer runs of the same depth see the
  [generated comparison](../../bstr/README.md).
- The dense BAM has a single counting job. Many of the times there
  differ by only a few milliseconds.

## Elapsed seconds

| Command | Threads | Blood | Zig | Zig Safe | Goose | Rust | Mojo | C | Blood speedup vs 1 |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| [only-depth](bam-only.json) | 1 | 0.715 | **0.628** | 0.664 | 0.932 | 5.342 | 0.825 | 0.881 | 1.00× |
| [only-depth](bam-only.json) | 8 | 0.189 | **0.146** | 0.150 | 0.258 | 2.323 | 0.222 | 0.249 | 3.78× |
| [only-depth](bam-only.json) | 16 | 0.154 | **0.133** | 0.151 | 0.287 | 2.625 | 0.201 | 0.261 | 4.66× |
| [only-depth](bam-only.json) | 32 | 0.168 | **0.121** | 0.147 | 0.393 | 3.392 | 0.226 | 0.287 | 4.25× |
| [base-depth](bam-base.json) | 1 | **1.589** | 1.639 | 1.919 | 4.991 | 8.357 | 3.330 | 4.650 | 1.00× |
| [base-depth](bam-base.json) | 8 | **0.488** | 0.519 | 0.757 | 1.298 | 5.079 | 0.997 | 1.251 | 3.26× |
| [base-depth](bam-base.json) | 16 | **0.491** | 0.568 | 0.830 | 1.121 | 5.561 | 0.915 | 1.020 | 3.24× |
| [base-depth](bam-base.json) | 32 | **0.537** | 0.599 | 0.859 | 1.185 | 7.433 | 0.923 | 1.041 | 2.96× |
| [only-depth -m (BGZF)](spike-only.json) | 1 | **0.045** | 0.049 | 0.046 | 0.309 | 2.464 | 0.111 | 0.090 | 1.00× |
| [only-depth -m (BGZF)](spike-only.json) | 8 | **0.044** | 0.050 | 0.049 | 0.111 | 0.591 | 0.083 | 0.067 | 1.02× |
| [only-depth -m (BGZF)](spike-only.json) | 16 | **0.048** | 0.051 | 0.052 | 0.143 | 0.617 | 0.092 | 0.075 | 0.94× |
| [only-depth -m (BGZF)](spike-only.json) | 32 | 0.054 | **0.051** | 0.058 | 0.244 | 1.491 | 0.116 | 0.103 | 0.84× |
| [base-depth -m (BGZF)](spike-base.json) | 1 | **0.075** | 0.078 | 0.086 | 0.391 | 3.974 | 0.404 | 0.383 | 1.00× |
| [base-depth -m (BGZF)](spike-base.json) | 8 | 0.072 | **0.071** | 0.082 | 0.368 | 4.581 | 0.361 | 0.344 | 1.04× |
| [base-depth -m (BGZF)](spike-base.json) | 16 | **0.072** | 0.075 | 0.088 | 0.398 | 5.102 | 0.370 | 0.333 | 1.05× |
| [base-depth -m (BGZF)](spike-base.json) | 32 | 0.080 | **0.073** | 0.094 | 0.455 | 6.454 | 0.361 | 0.338 | 0.94× |
| [merge-adjacent (BGZF)](merge.json) | 1 | **0.096** | 0.200 | 0.198 | 0.214 | 0.314 | 0.797 | 0.214 | 1.00× |
| [merge-adjacent (BGZF)](merge.json) | 4 | **0.071** | 0.172 | 0.173 | 0.207 | 0.216 | 0.710 | 0.214 | 1.35× |
| [merge-adjacent (BGZF)](merge.json) | 8 | **0.061** | 0.156 | 0.160 | 0.197 | 0.217 | 0.710 | 0.226 | 1.56× |
| [merge-adjacent (BGZF)](merge.json) | 16 | **0.060** | 0.148 | 0.144 | 0.196 | 0.218 | 0.705 | 0.234 | 1.58× |
| [merge-adjacent (BGZF)](merge.json) | 32 | **0.060** | 0.138 | 0.138 | 0.201 | 0.222 | 0.719 | 0.248 | 1.58× |
| [merge-adjacent (plain)](serial.json) | 1 | **0.942** | 1.825 | 1.856 | 4.120 | 4.468 | 14.958 | 4.606 | 1.00× |

## Peak memory in MiB

Median peak RSS of the process. The output file is separate.

| Command | Threads | Blood | Zig | Zig Safe | Goose | Rust | Mojo | C |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| [only-depth](bam-only.json) | 1 | **7.0** | 10.2 | 10.6 | 15.5 | 63.9 | 24.5 | 11.8 |
| [only-depth](bam-only.json) | 8 | 42.8 | **28.7** | 29.6 | 66.8 | 231.8 | 65.2 | 53.0 |
| [only-depth](bam-only.json) | 16 | 61.8 | **56.2** | 57.4 | 148.5 | 318.4 | 129.2 | 117.5 |
| [only-depth](bam-only.json) | 32 | **68.2** | 80.5 | 79.6 | 313.0 | 447.1 | 253.2 | 245.0 |
| [base-depth](bam-base.json) | 1 | **5.2** | 44.4 | 52.5 | 159.2 | 473.6 | 185.8 | 146.2 |
| [base-depth](bam-base.json) | 8 | **286.2** | 597.5 | 625.0 | 908.0 | 2192.2 | 962.3 | 841.5 |
| [base-depth](bam-base.json) | 16 | **396.0** | 819.8 | 934.1 | 1508.5 | 3410.9 | 1544.9 | 1391.8 |
| [base-depth](bam-base.json) | 32 | **402.5** | 828.5 | 955.1 | 1547.8 | 6994.9 | 1549.8 | 1395.2 |
| [only-depth -m (BGZF)](spike-only.json) | 1 | **15.2** | 15.3 | 17.0 | 23.0 | 20.8 | 39.0 | 19.8 |
| [only-depth -m (BGZF)](spike-only.json) | 8 | **14.5** | 15.7 | 20.3 | 69.2 | 47.0 | 77.5 | 59.8 |
| [only-depth -m (BGZF)](spike-only.json) | 16 | 16.5 | **15.9** | 25.0 | 143.2 | 88.8 | 140.0 | 123.8 |
| [only-depth -m (BGZF)](spike-only.json) | 32 | 20.8 | **16.4** | 34.5 | 291.8 | 172.2 | 263.5 | 251.8 |
| [base-depth -m (BGZF)](spike-base.json) | 1 | **21.2** | 28.0 | 30.6 | 56.2 | 191.1 | 71.2 | 48.0 |
| [base-depth -m (BGZF)](spike-base.json) | 8 | **15.8** | 31.8 | 36.9 | 63.8 | 1016.3 | 71.5 | 49.5 |
| [base-depth -m (BGZF)](spike-base.json) | 16 | **17.8** | 31.9 | 41.9 | 76.0 | 2340.5 | 71.5 | 51.5 |
| [base-depth -m (BGZF)](spike-base.json) | 32 | **22.0** | 32.6 | 51.4 | 100.8 | 4990.0 | 72.2 | 55.8 |
| [merge-adjacent (BGZF)](merge.json) | 1 | 3.5 | 5.2 | 5.5 | 3.5 | 4.5 | 15.5 | **3.0** |
| [merge-adjacent (BGZF)](merge.json) | 4 | 4.8 | 7.0 | 7.5 | 5.0 | 5.6 | 16.8 | **4.5** |
| [merge-adjacent (BGZF)](merge.json) | 8 | **6.2** | 9.2 | 10.0 | 7.2 | 7.4 | 18.5 | 6.8 |
| [merge-adjacent (BGZF)](merge.json) | 16 | **8.2** | 14.0 | 15.0 | 11.8 | 10.8 | 21.8 | 10.8 |
| [merge-adjacent (BGZF)](merge.json) | 32 | **13.0** | 23.2 | 25.2 | 20.8 | 16.5 | 28.0 | 20.0 |
| [merge-adjacent (plain)](serial.json) | 1 | 3.0 | 4.8 | 4.8 | **2.2** | 3.8 | 15.2 | **2.2** |

## CPU seconds

Median user plus system time summed across all threads.

| Command | Threads | Blood | Zig | Zig Safe | Goose | Rust | Mojo | C |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| [only-depth](bam-only.json) | 1 | 0.70 | **0.67** | 0.72 | 0.99 | 6.57 | 0.90 | 0.96 |
| [only-depth](bam-only.json) | 8 | 0.82 | **0.78** | 0.80 | 1.07 | 7.76 | 0.93 | 0.96 |
| [only-depth](bam-only.json) | 16 | **0.91** | 0.93 | 0.97 | 1.42 | 15.66 | 1.01 | 1.08 |
| [only-depth](bam-only.json) | 32 | 1.04 | **0.98** | 0.99 | 2.29 | 49.63 | 1.48 | 1.49 |
| [base-depth](bam-base.json) | 1 | **1.57** | 2.04 | 2.33 | 5.57 | 11.68 | 3.90 | 5.25 |
| [base-depth](bam-base.json) | 8 | **1.92** | 2.32 | 3.13 | 5.69 | 13.21 | 4.35 | 5.58 |
| [base-depth](bam-base.json) | 16 | **2.07** | 2.59 | 3.54 | 6.31 | 15.42 | 4.97 | 5.99 |
| [base-depth](bam-base.json) | 32 | **2.16** | 2.71 | 3.64 | 6.47 | 19.25 | 5.01 | 6.06 |
| [only-depth -m (BGZF)](spike-only.json) | 1 | **0.04** | **0.04** | **0.04** | 0.30 | 2.50 | 0.11 | 0.08 |
| [only-depth -m (BGZF)](spike-only.json) | 8 | 0.05 | **0.04** | **0.04** | 0.26 | 2.88 | 0.13 | 0.10 |
| [only-depth -m (BGZF)](spike-only.json) | 16 | 0.07 | **0.04** | **0.04** | 0.43 | 5.28 | 0.22 | 0.19 |
| [only-depth -m (BGZF)](spike-only.json) | 32 | 0.15 | **0.04** | 0.05 | 0.86 | 34.50 | 0.64 | 0.61 |
| [base-depth -m (BGZF)](spike-base.json) | 1 | **0.07** | 0.07 | 0.07 | 0.40 | 4.00 | 0.42 | 0.38 |
| [base-depth -m (BGZF)](spike-base.json) | 8 | 0.08 | **0.07** | 0.09 | 0.41 | 4.67 | 0.40 | 0.37 |
| [base-depth -m (BGZF)](spike-base.json) | 16 | 0.10 | **0.08** | 0.09 | 0.50 | 5.27 | 0.41 | 0.37 |
| [base-depth -m (BGZF)](spike-base.json) | 32 | 0.18 | **0.07** | 0.09 | 0.63 | 6.76 | 0.40 | 0.38 |
| [merge-adjacent (BGZF)](merge.json) | 1 | **0.08** | 0.19 | 0.19 | 0.29 | 0.30 | 0.80 | 0.30 |
| [merge-adjacent (BGZF)](merge.json) | 4 | **0.12** | 0.29 | 0.29 | 0.37 | 0.38 | 0.89 | 0.33 |
| [merge-adjacent (BGZF)](merge.json) | 8 | **0.13** | 0.33 | 0.33 | 0.37 | 0.39 | 0.91 | 0.41 |
| [merge-adjacent (BGZF)](merge.json) | 16 | **0.16** | 0.40 | 0.39 | 0.38 | 0.40 | 0.90 | 0.56 |
| [merge-adjacent (BGZF)](merge.json) | 32 | **0.19** | 0.44 | 0.45 | 0.40 | 0.41 | 0.92 | 0.90 |
| [merge-adjacent (plain)](serial.json) | 1 | **0.92** | 2.31 | 2.34 | 4.11 | 4.46 | 14.96 | 4.59 |

## Earlier measurements from 26 November

The table below uses the final Zig builds. The [earlier checkpoints](../../../2026-11-26/zig/README.md)
show Mojo leading the 10 Mb BAM cases and Goose leading the external
CRAM cases before Zig's queue, decoding and counting changes.

These are historical wall seconds. They are separate from the new
timings above. The earlier comparison used CPUs 0–7 and storage-backed
output, with one warmup per program. It used three timed rounds except
for `only-depth` on the 10 Mb BAM at eight threads, which had seven.
The two Zig merge columns used `--io=uring`.

Source files are the ten `bench/checkpoints/release/*.json` reports in
Zigverse at `17bdeb348ab619db53feba763fdfa97ba210ee94`.
The input, program and decoded output hashes match the corresponding
new runs. There was no C column in this set.

| Input | Command | Threads | Zig | Zig Safe | Goose | Rust | Mojo |
| --- | --- | ---: | ---: | ---: | ---: | ---: | ---: |
| 10 Mb BAM | only-depth | 1 | 0.673 | 0.709 | 0.941 | 5.224 | 0.828 |
| 10 Mb BAM | only-depth | 8 | 0.171 | 0.196 | 0.273 | 2.267 | 0.219 |
| 10 Mb BAM | base-depth | 1 | 1.941 | 2.229 | 4.847 | 8.146 | 3.166 |
| 10 Mb BAM | base-depth | 8 | 0.746 | 0.914 | 1.316 | 5.063 | 1.005 |
| 10 Mb CRAM | only-depth | 8 | 0.264 | 0.310 | 0.804 | 2.310 | — |
| 10 Mb CRAM | base-depth | 8 | 0.969 | 1.175 | 1.789 | 5.426 | — |
| Dense BAM | only-depth -m (BGZF) | 8 | 0.053 | 0.046 | 0.120 | 0.551 | 0.078 |
| Dense BAM | base-depth -m (BGZF) | 8 | 0.071 | 0.078 | 0.360 | 4.244 | 0.349 |
| Full TSV | merge-adjacent (plain) | 1 | 1.945 | 1.972 | 4.165 | 4.524 | 14.969 |
| First 1M rows | merge-adjacent (BGZF) | 4 | 0.167 | 0.166 | 0.193 | 0.211 | 0.678 |

## Reproduction

Use the exact matching inputs in any local directory. Input sizes,
SHA-256 values and all command flags appear in the linked JSON reports.
Keep the indexes next to the corresponding files. The [input guide](../../../../fixtures.md)
explains how to regenerate both chromosome 20 BAMs and TSVs. The
[high-depth subset](https://github.com/sstadick/goose-perbase/blob/e84cc768234f3332237c609fe934178eaf46ebb6/bench/README.md#L480-L485)
uses a separate local BAM. The full TSV is the
`only-depth` output from the [chromosome 20 run](../README.md). The
smaller TSV consists of its header and the first million data rows.

```sh
make build
head -n 1000001 depth.tsv > first-million.tsv
python3 bench/replay.py bench/results/2026-12-23/scaling/ports/*.json \
  --data chr20-10mb.bam --data spike-window.bam --data depth.tsv \
  --data first-million.tsv --scratch /dev/shm --out target/repeated-ports \
  --program Zig=/path/to/zig-perbase --program Rust=/path/to/perbase
```

Repeat `--program LABEL=PATH` to include other builds.
