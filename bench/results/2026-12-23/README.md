# Perbase measurements on 23 December 2026

Ryzen 9 3950X, x86-64 Linux 6.8, Blood 0.0.19 with `--opt 3`. Each row
reports median elapsed milliseconds from five rotating process runs.
The driver checks output size and SHA-256 across engines first. Peak RSS
comes from a separate run. These are local results for the executable
digests recorded in the reports. They include reading indexed input and
formatting output to the null device. Other data and machines may change
the rankings.

See the [byte string and merge report](bstr/README.md) for `merge-adjacent`
and the underlying byte operations.

The depth tables below predate changes to output queues and mate handling.
The [thread scaling comparison](scaling/README.md) uses a larger real input,
regular output files and tuned comparison binaries. It records wall time,
CPU time and peak RSS.

## BAM

| Command | Input | -t | Blood ms | Rust ms | Goose ms | Blood peak MiB |
| --- | --- | ---: | ---: | ---: | ---: | ---: |
| only-depth | sparse | 1 | 9.29 | 411.30 | 27.72 | 10.5 |
| only-depth | sparse | 6 | 16.21 | 416.04 | 26.42 | 28.5 |
| only-depth | spread | 1 | 120.58 | 562.59 | 133.56 | 10.5 |
| only-depth | spread | 6 | 83.48 | 464.26 | 83.50 | 38.2 |
| only-depth | cluster | 1 | 70.88 | 165.17 | 90.15 | 3.0 |
| only-depth | cluster | 6 | 21.83 | 168.97 | 41.33 | 5.2 |
| base-depth | sparse | 1 | 76.60 | 548.51 | 147.14 | 2.8 |
| base-depth | sparse | 6 | 46.51 | 819.43 | 73.17 | 44.5 |
| base-depth | spread | 1 | 418.55 | 4141.69 | 2391.04 | 3.0 |
| base-depth | spread | 6 | 184.48 | 4238.24 | 757.44 | 136.0 |
| base-depth | cluster | 1 | 208.20 | 3773.86 | 2268.47 | 2.8 |
| base-depth | cluster | 6 | 57.14 | 4095.39 | 655.47 | 7.8 |
| base-depth -m | spread pairs | 1 | 280.42 | 1482.58 | 447.02 | 4.5 |
| base-depth -m | cluster pairs | 1 | 315.70 | 1291.29 | 348.94 | 5.0 |
| only-depth | local BAM | 1 | 102.14 | 3372.84 | 246.48 | 11.2 |

## CRAM 3.1

The [only-depth](cram-only-depth.json) and [base-depth](cram-base-depth.json)
reports use indexed external FASTA with `-r`. CRAM was measured after
adding field selection. Blood checks the compressed blocks and skips
independent streams that a depth command can omit. The input generator
uses controlled mismatches, clipping, indels and skips against a repeating
reference. The default BAM generator uses a fixed read sequence and no
FASTA. Compare engines within each table.

| Command | Input | -t | Blood ms | Rust ms | Goose ms | Blood peak MiB |
| --- | --- | ---: | ---: | ---: | ---: | ---: |
| only-depth | sparse | 1 | 19.22 | 38.05 | 45.66 | 15.0 |
| only-depth | sparse | 6 | 22.35 | 40.37 | 36.84 | 39.0 |
| only-depth | spread | 1 | 386.42 | 799.50 | 786.28 | 12.5 |
| only-depth | spread | 6 | 152.49 | 800.51 | 258.00 | 45.2 |
| only-depth | cluster | 1 | 338.09 | 467.80 | 743.71 | 5.8 |
| only-depth | cluster | 6 | 89.71 | 474.53 | 216.27 | 11.5 |
| base-depth | sparse | 1 | 95.23 | 569.29 | 180.65 | 15.2 |
| base-depth | sparse | 6 | 57.77 | 828.54 | 86.97 | 64.5 |
| base-depth | spread | 1 | 895.16 | 3912.20 | 2702.57 | 15.2 |
| base-depth | spread | 6 | 321.14 | 3985.31 | 840.48 | 183.8 |
| base-depth | cluster | 1 | 686.58 | 3988.41 | 2681.63 | 15.2 |
| base-depth | cluster | 6 | 187.61 | 4337.73 | 779.74 | 39.2 |

## Reference-free CRAM output

The [writer benchmark](cram-writer.json) uses 29,358 records from a
1,581,777-byte [Seqair BAM](https://github.com/sstadick/seqair/blob/6da4be2d59f87c0e076e7cfc8b2f561fe6909396/tests/data/test.bam).
The [driver](../../cram_writer.py) rotated Blood and samtools 1.22.1
through five rounds on CPU 7. Each timing includes reading BAM and
writing CRAM 3.1 to a regular file on tmpfs. Each file was then decoded
by HTSlib through pysam 0.24.1. All 50 outputs matched the original
reference dictionary and ordered records after CIGAR normalization
and sorting the tags. See the [reproduction steps](../../README.md#reference-free-cram-output).

| Level | Program | Time ms | Range ms | Peak MiB | Size MB |
| ---: | --- | ---: | ---: | ---: | ---: |
| 0 | Blood | 22.61 | 22.4–23.7 | 9.5 | 7.685 |
| 0 | samtools | 40.52 | 39.4–40.9 | 13.3 | 6.505 |
| 1 | Blood | 29.78 | 29.6–31.4 | 8.3 | 1.244 |
| 1 | samtools | 89.89 | 88.9–90.1 | 18.1 | 0.804 |
| 2 | Blood | 29.19 | 29.0–29.3 | 8.5 | 1.264 |
| 2 | samtools | 145.84 | 145.7–147.3 | 20.0 | 0.790 |
| 6 | Blood | 66.55 | 66.5–66.9 | 9.0 | 0.998 |
| 6 | samtools | 279.48 | 279.0–279.8 | 19.5 | 0.738 |
| 9 | Blood | 140.38 | 140.1–140.8 | 9.5 | 0.974 |
| 9 | samtools | 1730.18 | 1724.0–1735.1 | 31.0 | 0.731 |

At its default level 6, Blood took 66.55 ms. Its file was 35% larger
than samtools at the same numbered level. Increasing Blood to level 9
saved 23,522 bytes and more than doubled the time. Level 2 gave the
shortest time among the compressed Blood files. The level numbers
are encoder-specific. Blood uses raw and gzip blocks, while samtools
can use additional codecs. Even level 0 files have different layouts.

## Reproduce

See the [benchmark guide](../../README.md) for setup. From the repository
root with pysam 0.24.1 installed, supply the two comparison executables.

```sh
make build
peers="--program Rust=../perbase/target/release/perbase --program Goose=../goose-projects/goose-perbase/build/goose-perbase"
for mode in only-depth base-depth; do
    taskset -c 4-9 python3 bench/depth.py --command "$mode" $peers --save "target/$mode.json"
    taskset -c 4-9 python3 bench/depth.py --command "$mode" --cram-version 3.1 $peers --save "target/cram-$mode.json"
done
taskset -c 7 python3 bench/depth.py --command base-depth --threads 1 --mates \
    --axes 1 --reads 100000 --case spread --case cluster $peers --save target/mates.json
d=bench/results/2026-12-23
python3 bench/depth_summary.py "$d"/*-depth.json "$d/mates.json" "$d/tiny.json"
make bench-coverage-build
taskset -c 7 target/bench-coverage
```

The [only-depth](only-depth.json) and [base-depth](base-depth.json)
reports use CPUs 4 through 9 even at `-t 1` so programs can run helper
threads. Four populated references, each one chunk long, limit the
available parallelism. Both spread and cluster have 800,000 reads in
total. Sparse has 8,000 reads plus 512 empty references. CPU 7 alone
ran [50,000 pairs](mates.json) per layout and a [local BAM](tiny.json)
with 217,454 records and 3,366 references. The latter file is outside
the repository. Use `--bam PATH --threads 1` for local data.

Extra workers cost memory for ordered output and can slow short jobs.
Six-thread spread `only-depth` was effectively tied with Goose.
For `base-depth` the spread case grew from 3 MiB to 136 MiB as workers
queued output behind earlier references. Use `-C` to limit buffered output.

## Counting endpoints

[Coverage measurements](coverage.tsv) compare 20 workloads against two
flat arrays, one with a `std.BitSet` index and one using a full scan.
Each number is the median time in nanoseconds for reset, updates and
traversal. All implementations returned the same checksum. The
[previous measurements](coverage-earlier.tsv) used 64-bit differences
and one flag per position for the smaller axis.

On one million positions, the [compact counter](../../../packages/coverage/README.md)
used 16-bit differences with a 64-bit overflow table. Byte flags mark
groups of 64 positions. The [Perbase trials](scaling/counters/README.md)
compare several layouts and their peak memory on real alignments.

| Shape | Intervals | Earlier µs | Current µs | Flat µs | Indexed µs |
| --- | ---: | ---: | ---: | ---: | ---: |
| spread | 10 | 9.75 | 1.73 | 451.56 | 7.60 |
| cluster | 10 | 6.66 | 1.61 | 450.30 | 5.59 |
| spread | 1,000 | 69.47 | 52.55 | 483.19 | 62.80 |
| cluster | 1,000 | 18.45 | 14.29 | 464.09 | 16.40 |
| spread | 25,000 | 890.13 | 768.09 | 1137.54 | 691.58 |
| cluster | 25,000 | 133.61 | 112.51 | 512.76 | 99.29 |
| spread | 200,000 | 2604.58 | 2254.25 | 3254.99 | 2020.94 |
| cluster | 200,000 | 696.52 | 674.39 | 796.68 | 549.81 |
| spread | 1,000,000 | 7604.18 | 6192.85 | 4528.53 | 5943.00 |
| cluster | 1,000,000 | 3361.04 | 3212.78 | 2709.64 | 2627.93 |

The compact path improved on the previous build in all ten cases.
The simple full scan still wins for one million spread intervals, and
the indexed reference wins for many clustered inputs. The 2,097,152-position
axis keeps the sparse page layout. On ten clustered spans that took
2.22 µs, versus 14.72 µs for the indexed array. For one million spread
intervals the paged traversal needed 13.40 ms and the indexed array
7.67 ms.

## BAM processing stages

The [stage measurements](stages.json) show where a single CPU spends time
before formatting the output. Each row times a separate cumulative path.
The input is the same 852 MB BAM as the [thread scaling report](scaling/README.md).
All five runs per stage were pinned to CPU 7. The decoded byte count
matched Python gzip. Mapped reference spans and the total depth-weighted
length matched pysam. See [what each stage counts](../../README.md#bam-decoding-and-counting).

| Stage | Blood s | Clean s | Bstr s | NoHint s | Auto s | libdeflate s | Blood peak MiB |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| `blocks` | 3.173 | 3.167 | 3.174 | 3.250 | 3.167 | 3.566 | 1.8 |
| `records` | 3.694 | 3.691 | 3.707 | 3.769 | 3.800 | — | 3.5 |
| `indexed` | 3.909 | 4.061 | 4.040 | 4.140 | 3.982 | — | 4.3 |
| `runs` | 4.088 | 4.204 | 4.188 | 4.277 | 4.123 | — | 6.0 |
| `pileup` | 6.685 | 6.749 | 6.700 | 6.804 | 6.643 | — | 4.3 |

All 130 runs matched either 6,626,630,233 decoded bytes or a span sum
of 2,333,712,031. The [C control](../../controls/libdeflate.c) uses
libdeflate 1.22. The block times include opening the file, I/O,
BGZF framing and CRC checks. On this input Blood decoded 2.09 GB/s of
uncompressed data and the C control decoded 1.86 GB/s. Their different
read loops also affect these times.

The [reader controls](../../controls/readers.py) use an empty compiler
database. Compare each with Clean. Blood used the [existing database](scaling/compiler/README.md).

- NoHint omits the decoded block size hint. The median rose from
  3.167 s to 3.250 s for blocks. Times also increased on each later stage.
- Bstr searches a slice with `bstr.find_byte` for read names and tags.
  Clean uses `std.bytes.find_byte` with offsets in the record. Medians
  differed by less than 1% in every stage.
- Auto lets the compiler choose whether to inline six reader functions.
  Its sequential record loop was slower than Clean. The three indexed
  workloads ran faster.

These stages time cumulative paths. Indexed fetch reopens regions, so
subtracting sequential time from indexed time would mix two access
patterns. The [thread measurements](scaling/README.md) include forming
and writing the real output.
