# Byte strings and TSV merging on 23 December 2026

Ryzen 9 3950X, Linux x86-64, Blood 0.0.19 built with `--opt 3`.
The single-core measurements used CPU 7. The merge with four workers
used CPUs 4 through 7. The direct comparisons and merge workloads use
generated data. The dictionary and Rebar measurements use text fixtures.
See the [method and reproduction commands](../../../README.md).

To verify the saved samples and recompute the summaries, run

```sh
python3 bench/summary.py bench/results/2026-12-23/bstr
```

These results predate changes to decimal parsing, pattern matching and
the benchmark drivers. The optional `--check-sources` flag also requires
a checkout matching the source hashes in the archived manifests.

## Five byte-string implementations

Each ratio is the geometric mean of peer time divided by Blood time,
weighted equally by workload. Each time is the median of five batches
with a 6 ms target. Ratios above 1 favor Blood. The last column counts
how often Blood took less time than Jai.

| Suite | Cases | Jai / Blood | Rust / Blood | Goose / Blood | Mojo / Blood | Blood wins vs Jai |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| Substring | 186 | 0.95× | 8.83× | 2.45× | 2.50× | 55 |
| Byte operations | 29 | 1.31× | 2.73× | 3.99× | 7.71× | 25 |
| Byte sets | 52 | 1.39× | 3.18× | 1.72× | 2.69× | 40 |

Jai led the substring suite. Blood had the lowest geometric mean
time in the other two groups. The five-driver suite includes one-shot
and prepared searches. Other workloads can give different rankings.

The [individual rows](peers.csv) include checksums, lengths, input hashes
and raw samples. A separate run checked 1,071 results including boundary
cases. The [manifest](peers.json) records build details and hashes.
The peer programs use the [Jaiverse adapters](https://github.com/sstadick/jaiverse/tree/2ec74fd5d7d4b8a57303e417b0db33bdb0bc0959/bench).
The ratios depend on their algorithm choices, preparation costs and timing loops.

## Real text and repeated searches

Each pass over [14,972 dictionary records](records.csv) reads the lines
and locates the first pipe in each one. All five drivers returned the
same check value of 720,242. These are medians of nine calibrated batches.

Blood 135 µs, Jai 141 µs, Mojo 145 µs, Goose 196 µs, Rust 312 µs.

The [input and build hashes](records.json) identify the 1,153,173-byte
uncompressed file. The [Rebar corpus](rebar/environment.json) includes 96
upstream fixtures and 189 complete operations. A sample may contain many
individual searches. Each engine and case uses the median of its three
round medians. Each group reports the geometric mean of the ratios.
Above 1 favors Blood. Rust uses `bstr` and memchr is the upstream Rust
implementation. The [November archive](../../2026-11-26/README.md#byte-strings)
covers the same case list with two earlier Goose compilers.

| Search | Cases | Jai | Rust | memchr | Goose | Mojo |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| All | 189 | 1.01× | 1.51× | 1.43× | 1.21× | 1.53× |
| One byte | 15 | 0.99× | 1.17× | 1.18× | 1.05× | 1.27× |
| Two bytes | 12 | 1.03× | 1.20× | 1.17× | 1.07× | 1.34× |
| Three bytes | 12 | 1.15× | 1.35× | 1.28× | 1.15× | 1.37× |
| One byte, reverse | 15 | 1.02× | 1.23× | 1.19× | 1.08× | 1.24× |
| Two bytes, reverse | 12 | 0.84× | 1.00× | 1.00× | 0.89× | 1.00× |
| Three bytes, reverse | 12 | 0.96× | 1.18× | 1.17× | 1.05× | 1.08× |
| Substring, one shot | 54 | 1.07× | 2.39× | 1.96× | 1.43× | 1.85× |
| Substring, prepared | 57 | 0.98× | 1.37× | 1.42× | 1.24× | 1.77× |

The overall ratio to Jai is close to parity. Blood did better on
forward three-byte search and one-shot substrings. Jai did better on
reverse two-byte search and prepared patterns. The relative time for
Rust changes considerably with the choice of benchmark and API.

Forward and reverse searches for two and three bytes use Bloodverse
kernels. Repeated searches on short remainders and frequent matches
exercise different paths from the direct tests. Small operations include
the cost of reading the clock. See [round 1](rebar/round-1.csv),
[round 2](rebar/round-2.csv), [round 3](rebar/round-3.csv) and the
[driver instructions](../../../README.md#repeated-searches-and-short-records).

## How much changed in the library?

The [build comparison](variants.csv) rotated six Blood builds through
the same fixtures, with five batches per build and a 4 ms target.
The [manifest](variants.json) identifies all six executables.

1. `before` rebuilds the [22 December](../../2026-12-22/README.md) sources.
2. `dispatch` specializes the timing loop per operation and keeps the old library.
3. `sets` adds short-set vector scans.
4. `patterns` adds the two-byte and three-byte pattern paths.
5. `transforms` includes the revised transformation, escape and UTF-8 code.
6. `blood` includes the current single-byte, set and delimiter scans.

The Driver column divides `before` time by `dispatch` time. Library
compares `dispatch` with `blood` using the same timing loop.
Combined compares `before` with `blood`. Latest search changes compares
`transforms` with `blood`. Build layout and timing noise can affect
individual rows even when a workload's code is unchanged.

| Suite | Driver | Library | Combined | Latest search changes |
| --- | ---: | ---: | ---: | ---: |
| Substring | 1.07× | 1.10× | 1.18× | 0.93× |
| Byte operations | 1.01× | 1.16× | 1.18× | 1.00× |
| Byte sets | 1.18× | 1.65× | 1.94× | 1.02× |

Compared with the Transforms build, substring search slowed by about
7% in this suite. The larger improvement over the December 22 build
includes both dispatch changes and library work. The changes since
Transforms had a small effect on the set and byte-operation averages.

## Blood versus the standard library

Selected medians from [96 paired workloads](paired.tsv). Times are in
nanoseconds per operation. Each pair checks matching answers before timing.
Bloodverse had the lower median in 78 cases. In 20 cases the ratio was within
5% of 1. The variable-length equality cases and number formatting cases
each process a batch of 2,048 items per operation.

| Operation | Bytes | bstr | std | std / bstr |
| --- | ---: | ---: | ---: | ---: |
| Equal strings | 11 | 2.58 | 3.07 | 1.19× |
| Equal strings | 65,536 | 975.49 | 978.16 | 1.00× |
| 2,048 equal pairs up to 256 bytes | 589,824 | 13,684 | 18,815 | 1.37× |
| 2,048 mixed comparisons up to 64 bytes | 196,608 | 5,462 | 4,634 | 0.85× |
| 2,048 mixed comparisons up to 256 bytes | 589,824 | 8,941 | 13,370 | 1.50× |
| First byte differs | 65,536 | 1.90 | 9.22 | 4.84× |
| Middle byte differs | 65,536 | 506.45 | 511.80 | 1.01× |
| Last byte differs | 65,536 | 2.13 | 981.87 | 460.15× |
| Missing byte | 24 | 2.60 | 3.15 | 1.21× |
| Missing byte | 65,536 | 494.37 | 497.29 | 1.01× |
| Early byte hit | 65,536 | 2.96 | 3.32 | 1.12× |
| Missing byte, reverse | 11 | 3.51 | 3.99 | 1.14× |
| Missing byte, reverse | 24 | 2.59 | 3.27 | 1.27× |
| Missing byte, reverse | 65,536 | 495.07 | 494.77 | 1.00× |
| Two missing delimiters | 65,536 | 740.01 | 745.79 | 1.01× |
| Three missing delimiters | 65,536 | 983.40 | 994.05 | 1.01× |
| Parse decimal | 2 | 2.11 | 5.16 | 2.45× |
| Parse decimal | 8 | 2.33 | 8.66 | 3.72× |
| Format 2,048 integers | 21,456 | 11,872 | 15,025 | 1.27× |
| Parse decimal | 9 | 5.57 | 9.15 | 1.64× |
| Short lines | 65,536 | 7,609 | 17,141 | 2.25× |
| Missing CRLF | 80,896 | 1,044 | 1,129 | 1.08× |
| Missing CRLF, reverse | 80,896 | 1,057 | 636.02 | 0.60× |
| Dense false candidates | 65,536 | 1,076 | 28,864 | 26.83× |
| Repair malformed UTF-8 | 73,728 | 65,930 | 259,144 | 3.93× |
| Replace one byte with another | 77,824 | 1,502 | 1,788 | 1.19× |
| Expand `=` to ` = ` | 77,824 | 20,054 | 58,303 | 2.91× |

For variable lengths, the byte column gives the size of one backing
buffer. Each pair starts at a precomputed offset, with lengths from one
to the stated maximum. Mixed comparisons include equal inputs, different
lengths and first- or last-byte differences. Small calls can differ
even when the compiler inlines a standard-library operation in both.

For a 64 KiB mismatch at the very end, checking both ends let Blood skip
almost the entire scan. A middle mismatch cost about the same in either
implementation. The direct standard-library call was faster for mixed
comparisons up to 64 bytes, reverse CRLF search and formatting 17–20
digits. See the [full merge controls](../scaling/copy/README.md) for a
separate comparison on short reference names.

## Perbase merge-adjacent

Median wall time in milliseconds for one million rows. Run size is the
number of adjacent rows combined into an output interval. These times
include startup, reading the input and writing to the null device. Output
digests matched before timing. Compressed trials include level 2 BGZF output.

| Input and output | Run size | Blood | Rust 1.4.1 | Goose |
| --- | ---: | ---: | ---: | ---: |
| Plain | 1 | 33.65 | 183.73 | 152.70 |
| Plain | 7 | 32.76 | 120.57 | 137.49 |
| Plain | 1,000,000 | 26.92 | 108.07 | 133.63 |
| BGZF, 1 worker | 1 | 86.23 | 268.53 | 239.65 |
| BGZF, 1 worker | 7 | 51.06 | 148.76 | 166.10 |
| BGZF, 1 worker | 1,000,000 | 36.43 | 123.78 | 149.35 |
| BGZF, 4 workers | 1 | 65.64 | 203.66 | 182.97 |
| BGZF, 4 workers | 7 | 50.50 | 139.69 | 158.87 |
| BGZF, 4 workers | 1,000,000 | 37.13 | 125.90 | 151.21 |

See the seven [plain](plain.json) samples and the five samples each for
[one worker](compressed-1.json) and [four workers](compressed-4.json).
The [larger comparison](../scaling/README.md) writes regular files and
includes 16 and 32 compression workers.
