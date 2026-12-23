# Measurements on 22 December 2026

Measured on a Ryzen 9 3950X, x86-64 Linux 6.8, Blood 0.0.19 at `--opt 3`.
Single-core runs used CPU 7. The four-worker merge used CPUs 4 through 7.
These are local synthetic workloads. Other data, compiler versions and CPUs
can change the rankings. See the [method and commands](../../README.md).

## Blood versus Blood

Selected medians from the [34 paired byte workloads](paired.tsv).
Each time is nanoseconds per operation. A ratio above 1 favors `bstr`.

| Workload | Input bytes | bstr | std | std / bstr |
| --- | ---: | ---: | ---: | ---: |
| Missing byte | 24 | 3.54 | 2.36 | 0.67× |
| Missing byte | 65,536 | 494.86 | 499.21 | 1.01× |
| Decimal parse | 9 | 5.89 | 10.43 | 1.77× |
| Short lines | 65,536 | 7,597.42 | 15,561.12 | 2.05× |
| Dense false substring candidates | 65,536 | 1,342.76 | 28,945.73 | 21.56× |
| UTF-8 repair on malformed bytes | 73,728 | 97,999.00 | 251,796.25 | 2.57× |

The short byte search favored the standard library. The large miss was
close. The dense pattern is a deliberately difficult case with many
false candidates. That ratio says little about typical text.

The [bit-vector results](bitvec.tsv) also depend on density. Gathering
values at set positions took 136 µs versus 760 µs for `std.BitSet` with
every bit set. At spacing 64 it took 26.1 µs versus 22.9 µs. At spacing
4096 it took 3.66 µs versus 5.81 µs. The standard library led on population
counts at all four spacings. Full words allow the compiler to simplify
a sum of indices, so prefer the gather timings for data-dependent work.

## Interval ordering and lookup

On 65,536 random intervals, ordering all fields took 1.20 ms versus
3.89 ms with the standard comparison sort. The interval sorter uses the
standard integer-key implementation on large groups after measuring it
against the custom stable radix sort. With one coordinate key, the standard
library took 0.71 ms and radix took 1.26 ms. Scratch reuse avoided allocation
but did not speed up this input.

Building the index including sorting took 1.36 ms. A lookup on that index
took 79 ns versus 23.9 µs scanning all rows. A small number of queries may
not pay back the build cost. See the [interval measurements](intervals.tsv)
and [workload definitions](../../README.md#intervals-and-sorting).

## Five byte-string implementations

The entries are geometric means of peer median time divided by Blood
median time, with equal weight for each workload within a suite.
Above 1 favors Blood. The suites have different mixes of inputs.

| Suite | Workloads | Jai / Blood | Rust / Blood | Goose / Blood | Mojo / Blood |
| --- | ---: | ---: | ---: | ---: | ---: |
| Substring search | 186 | 0.79× | 7.27× | 2.02× | 2.06× |
| Byte operations | 29 | 1.11× | 2.30× | 3.38× | 6.55× |
| Byte sets | 52 | 0.70× | 1.61× | 0.87× | 1.36× |

Jai led on substring search and byte sets. Goose also beat Blood on byte
sets. The operations suite combines very different tasks. For instance,
Jai repaired the malformed text fixture in about 57 µs, Blood in 97 µs.
The Rust column uses Jaiverse's Rust adapters and their chosen algorithms.
The aggregates describe this harness, not language-wide performance.

The [peer CSV](peers.csv) includes five batch timings per engine and
workload. The [manifest](peers.json) records source and executable hashes,
compiler versions and CPU details. These runs used locally built drivers
from [Jaiverse](https://github.com/sstadick/jaiverse/tree/2ec74fd5d7d4b8a57303e417b0db33bdb0bc0959/bench).
The separate boundary run checked 1,071 Blood results including the
267 timed workloads.

## Perbase merge-adjacent

Median wall time in milliseconds for one million rows. Smaller is faster.
Run size controls how many rows collapse into one output interval. Timing
includes startup, input reads and writes to the null device. Decoded output
digests matched before timing. Plain runs used seven repetitions. BGZF runs
used five, with compressed input and level 2 output.

| Input and output | Run size | Blood | Rust 1.4.1 | Goose |
| --- | ---: | ---: | ---: | ---: |
| Plain | 1 | 54.61 | 183.09 | 152.46 |
| Plain | 7 | 35.86 | 121.43 | 137.55 |
| Plain | 1,000,000 | 31.82 | 110.41 | 134.38 |
| BGZF, 1 worker | 1 | 108.71 | 267.59 | 240.52 |
| BGZF, 1 worker | 7 | 54.09 | 148.64 | 165.92 |
| BGZF, 1 worker | 1,000,000 | 42.85 | 124.31 | 149.97 |
| BGZF, 4 workers | 1 | 88.89 | 204.10 | 183.35 |
| BGZF, 4 workers | 7 | 53.78 | 140.40 | 160.11 |
| BGZF, 4 workers | 1,000,000 | 43.52 | 124.93 | 151.50 |

Four compression workers helped most when every row was emitted. For
one output run the extra workers had little to do. Compression settings
share a level number across engines but can produce different file sizes.
See the raw [plain](plain.json), [one-worker](compressed-1.json) and
[four-worker](compressed-4.json) samples and executable digests.

## Recompute the tables

From the repository root, check the CSV digest, per-engine input and result
consistency, batch medians and decoded merge output digests.

```sh
python3 bench/summary.py bench/results/2026-12-22
```

Use `--check-sources` to also compare the benchmarked `bstr` and Blood
byte driver sources with the current tree. Source changes after this
snapshot will cause that optional check to fail.
