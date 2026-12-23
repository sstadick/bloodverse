# Measuring packages

Compare implementations on the same inputs, verify the answers and keep
slower cases in the report. Repeat measurements on the target CPU. Run the
commands below from the repository root.

| Package | Run |
| --- | --- |
| [Byte strings](#blood-versus-the-standard-library) | `make bench` |
| [Bit vectors](#bit-vectors) | `make bench-bitvec` |
| [Intervals and sorting](#intervals-and-sorting) | `make bench-intervals` |
| [Coverage](#interval-coverage) | `make bench-coverage` |
| [Pileup](#pileup-depth-limits) | `make bench-pileup` |
| [BAM records](#bam-decoding-and-counting) | `make bench-stages-build` |
| [CRAM output](#reference-free-cram-output) | `make cram-example` |

See [benchmark results](results/README.md) for interactive comparisons,
reports and raw samples. For end-to-end commands, use the
[Perbase benchmark guide](perbase.md).

## Blood versus the standard library

```sh
make bench
make bench-build
python3 bench/report.py --save target/before.tsv
# Edit the library and rebuild
make bench-build
python3 bench/report.py --baseline target/before.tsv --save target/after.tsv
```

The [Blood driver](bytes.blood) uses `--opt 3` and generated in-memory
inputs. Each pair checks matching results, doubles the repetition count
until either batch takes about 2 ms, and alternates execution order across
11 samples. The clock runs around a whole batch. The input slice start
and output pass through `black_box` to keep the work inside the loop.

The report divides batch medians by the repetition count. A `std/bstr`
ratio above 1 favors `bstr`. The optional baseline column reports the
percentage change in `bstr` time, so positive means slower. Names, lengths
and check values must agree. Use `--fail-above 15` with `--baseline` for
a local 15% slowdown threshold. CI checks the results without timing thresholds.
A single noisy run is rarely decisive.

The pairs compare specific operations on their common input domain. For
example, line data uses LF or CRLF, decimal data contains whole unsigned
fields and the UTF-8 workloads include valid and malformed data. Replacement
checks the full result first. The timed operations take the same prevalidated
ASCII string, produce an owned result with `bstr.replace` or `std.text.replace`
and return its length. Both select the same source with a black-boxed index.
Long scans, early hits and short inputs can have different winners.
The same newline locations drive forward and reverse byte search. The
two- and three-delimiter cases compare `bstr.memchr2` and `bstr.memchr3`
with `std.bytes.find_byte2` and `std.bytes.find_byte3`. Fixed short
patterns and longer strings also run in both directions.

The 64 KiB comparisons place a single mismatch at the start, middle or
end and include an equal pair to measure the complete scan.
Variable equality workloads make 2,048 comparisons per timed call, with
random offsets and lengths up to 16, 64 or 256. The `equal-var` cases use
matching values. The `mixed-var` cases include equal values, a mismatch
on the first or last byte, and unequal lengths. The size column gives the
backing buffer size. The check counts equal pairs.

The [number writer](write.blood) compares `bstr.push_u64` and
`std.bytes.Bytes.push_u64`. Each timed call writes 2,048 unsigned integers
into a cleared buffer with room for all the digits. There is one workload
per decimal width, and a shuffled mix. The size column counts bytes of
output. The driver checks the complete output before and after timing.

The [coordinate benchmarks](coordinates.blood) write 2,048 pairs of
decimal integers with a tab between the fields. `adjacent` writes a
position and its successor with a reusable `bstr.DecimalCursor`.
`range` supplies both endpoints to `bstr.push_pair`. The `runs` case
uses `DecimalCursor.pair` to append a sequence of intervals, with
occasional jumps in the mixed-width workload. Each compares
against two calls to `Bytes.push_u64` and one to `push_byte`. The inputs
include seven-, eight- and nine-digit numbers and a mixture of widths.

The [interner benchmarks](names.blood) assign IDs by first occurrence
to 4,096 names with 16, 2,048 or 4,096 distinct values. The three widths
are 16, 39 and 64 bytes. The longer names share a prefix. Both the
`bstr.Interner` and `std.Map<str, u32>` paths reuse storage, validate
UTF-8 when a name is new and return the sum of IDs. The driver checks
every distinct ID and key after timing. A batch reads
64, 156 or 256 KiB.

## Bit vectors

```sh
make bench-bitvec
taskset -c 7 python3 bench/report.py --library bitvec --save target/flags.tsv
```

The [driver](bitvec/main.blood) compares `bitvec.BitVec` with
`std.BitSet` on one million bits with set-bit spacings 1, 2, 64 and
4096. It alternates two masks that differ at the last bit. Before the
11 timed rounds it checks both results against independently calculated
sums or counts. The size column is packed input bytes.

`ones` sums indices. A compiler can simplify that calculation for a full
word. `gather` sums seeded 32-bit values at those indices, a closer model
of reading depth changes. `count` measures the population count alone.
Neither building the masks nor generating the values is timed.

## Intervals and sorting

```sh
make bench-intervals
taskset -c 7 python3 bench/report.py --library intervals --save target/ranges.tsv
```

The [driver](intervals/main.blood) uses generated 16-byte records from
eight references, with random, tied or ordered starts. It alternates
implementations over nine rounds. Input generation and restoring the
unsorted vector are outside the clock. Each sort checks the complete
output. Read the baseline column according to the workload.

| Workload | Bloodverse | Baseline |
| --- | --- | --- |
| `key`, `reuse` | Stable `radix` by start, with fresh or preallocated scratch | `std.slice.sort_by_key` by start |
| `sort` | `intervals.sort` by all four fields | `std.slice.sort_unstable` in the same order |
| `build` | Sort and construct `intervals.Index` | Sort only with `std` |
| `query` | Query the existing index | Full scan checking each record for overlap |

The lookup times divide the batch by 256 independent queries and include
summing the tags of matching records. Query width, nesting and density
affect the result. A direct scan can be cheaper for a single query if
the index has to be built first.

### BED queries

[Biofast](https://github.com/lh3/biofast) exercises loading, sorting and
indexing one BED file and answering queries from another. The
[driver](biofast.py) reads the two original Biofast v1 BED files, runs
the comparison in both directions and verifies every result against a
known output hash. Supply the directory containing `ex-anno.bed` and
`ex-rna.bed`, plus any compatible two-argument comparison binaries.

```sh
make bench-bedcov-build
target/bedcov loaded.bed queries.bed
target/bedcov loaded.bed queries.bed --block
target/bedcov loaded.bed queries.bed --tree
python3 bench/biofast.py --data /path/to/biofast-data-v1 --cpu 7 \
  --scratch /dev/shm --out target/biofast --program Goose=/path/to/bedcov_goose
python3 bench/scaling.py --report target/biofast/*.json
```

The default Blood program builds a cumulative profile per sequence.
`Block` uses the same binary with `--block` for the block index. `Tree`
selects the implicit interval tree with `--tree`. The output lists
the first three query fields, the number of hits and the union length
inside that query. Each program writes the same five fields to a
temporary file through stdout. Loading, parsing, indexing, querying,
formatting and writing are all timed.

## Interval coverage

`make bench-coverage` adds sorted intervals to axes of 1,000,000 and
2,097,152 positions, covering the direct and paged paths. It checks the run boundaries and depths against two alternatives. One
clears and scans a flat array. The other uses `std.BitSet` to remember
changed positions. The [driver](coverage/main.blood) reports median
nanoseconds over 15 trials in rotating order, including reset and run
traversal. Input generation and sorting are outside the clock. The
clustered series starts intervals in 10,000 positions near the center.
The spread series uses the entire axis. Workload names record axis size,
layout and interval count.

## Pileup depth limits

`make bench-pileup` compares [pileup.Store.admit](../packages/pileup/README.md#optional-depth-limit)
with an eager `std.BinaryHeap<std.Reverse<u32>>`. Both paths read the
same sorted starts and ends, keep reads that end exactly at the current
start and materialize a decision per read. The library marks records in
the store. The comparison writes a separate Boolean array, removing
expired ends at each new position and pushing each admitted end.
The [driver](admission/main.blood) compares all decisions before timing
and after each pair of runs.

```sh
make bench-pileup-build
taskset -c 7 python3 bench/report.py --library pileup --save target/pileup.tsv
```

Each operation admits records for one whole region. Each fixture contains
200,000 spans. The bytes column counts two 32-bit coordinates per span.
The generator draws lengths from 75 through 225 using the same seed.
The suffix is the depth limit. Limits of 64, 512 and 100,000 exercise
both frequently binding and loose limits.

| Fixture | Starts | Length multiplier |
| --- | --- | ---: |
| `spread` | One every four positions | 1 |
| `groups` | Four per position | 1 |
| `dense` | 32 per position | 1 |
| `long` | One per position | 100 |

Each timing is the median of 11 alternating trials. Input generation,
store construction and per-record verification are outside the timer.
Both paths reuse allocated space. See the [BAM stages](#bam-decoding-and-counting)
for times that include input, parsing and counting.

## Compare other implementations

[`bench/direct.blood`](direct.blood) also speaks Jaiverse's command and
checksum protocol. On Linux with Python 3.11+, point the wrapper at
[Jaiverse](https://github.com/sstadick/jaiverse/tree/main/bench) and
[goose-bstr](https://github.com/sstadick/goose-bstr). Select a permitted
CPU with `taskset -pc $$`. These examples use CPU 7.

```sh
make bench-build
python3 bench/siblings.py --jaiverse ../jaiverse \
  --goose ../goose-projects/gooseverse/packages/goose-bstr \
  --cpu 7 --boundary --samples 0 --output target/verify.csv
```

That checks Blood against the driver's expected checksums, including
boundary cases. For five-way timing, build the peer executables in the
Jaiverse checkout using its [benchmark guide](https://github.com/sstadick/jaiverse/blob/main/bench/README.md).

```sh
python3 bench/siblings.py --jaiverse ../jaiverse \
  --goose ../goose-projects/gooseverse/packages/goose-bstr \
  --cpu 7 --peers jai rust goose mojo --samples 5 --sample-ms 6 \
  --output target/comparison.csv
```

To isolate a code change, save your original executable with
`cp target/bench target/before`. After rebuilding, include
`--variant before=target/before` in the timing command. You can supply
several saved executables and omit `--peers` to measure only Blood builds.
The CSV names each build and the JSON records the executable hashes.
Keep separate source snapshots for older variants.

The wrapper uses temporary symlinks and checks peer hashes from
`target/compare/build.json` in Jaiverse. Each driver gets the same source
bytes, needle and operation. Its native clock excludes I/O and setup.
Prepared searches reuse a finder. One-shot search, counting and iterators
include pattern setup. The Blood driver specializes the timing loop for each
operation and black-boxes input views on each iteration. Checksum verification
includes the timed repetitions.
The external driver rotates engines, saves raw batch times and records
binary, fixture and source hashes in JSON. Use a fresh output path per run.

## Repeated searches and short records

The [Rebar adapter](rebar/main.blood) implements the memchr benchmark
protocol. It uses `memchr` and its reverse and multi-byte variants on each
remaining slice. One-shot substring counts repeat `find`. Prebuilt counts
reuse a `Finder`. Two multi-pattern models search lists of patterns.
Every timed sample performs the whole operation. Input parsing and sample
serialization are outside the timer.

Start with the same peer build as above. Use a local clone of
[memchr 2.8.3](https://github.com/BurntSushi/memchr/tree/5fdb40c054e1fff359a2f7bdf7f87a13b34b465d).
The [wrapper](memchr.py) adds Blood to Jaiverse's engine registry in memory.
The driver exports the pinned fixtures to temporary storage. It verifies
189 operations on 96 fixtures for every selected implementation before
timing. Each operation has up to 50 ms of warmup, 100 ms for measurements
and a 20,000-iteration cap. Use `--rounds 0` for verification alone.

```sh
make bench-rebar-build
python3 bench/memchr.py --jaiverse ../jaiverse --memchr /path/to/memchr \
  --cpu 7 --peers jai rust memchr goose mojo --rounds 3 --output target/rebar
```

For a separate pass over 14,972 dictionary records, extract `in.gz`
from [find-memchr](https://github.com/gsauthof/find-memchr/tree/6b0e99b54c9b60b9aaf615d33437a8139162524f).
The runner scans each line and finds its first pipe.

```sh
make bench-build
gzip -dc /path/to/find-memchr/in.gz >target/aspell-records
python3 bench/siblings.py --jaiverse ../jaiverse \
  --goose ../goose-projects/gooseverse/packages/goose-bstr \
  --cpu 7 --peers jai rust goose mojo --records target/aspell-records \
  --samples 9 --sample-ms 50 --output target/records.csv
```

## BAM decoding and counting

The [stage benchmark](stages/main.blood) measures how much time each
path takes before TSV formatting. Use a coordinate-sorted BAM with a
matching index. [The driver](stages.py) needs pysam for the independent
reference pass and GNU time for peak RSS. A saved report can be read
with the Python standard library.

```sh
make bench-stages-build
python3 bench/stages.py --input reads.bam --cpu 7 --save target/stages.json
python3 bench/stages.py --report target/stages.json
```

To compare the block reader with [libdeflate](controls/libdeflate.c),
install its development headers and library. This optional control accepts
the standard 18-byte BGZF header. It verifies each raw stream, uncompressed
length and CRC. It does not parse BAM records. Repeat `--blocks-control`
to add another program with the same `blocks FILE` interface. Use
`--program Label=PATH` to compare another build on all five stages.

```sh
cc -O3 bench/controls/libdeflate.c -ldeflate -o target/libdeflate-blocks
target/libdeflate-blocks --version
python3 bench/stages.py --input reads.bam --cpu 7 \
    --blocks-control libdeflate=target/libdeflate-blocks --save target/controls.json
```

The [reader controls](controls/readers.py) build four isolated copies
under `target/`. `Clean` rebuilds the unmodified sources. Each of the
three other copies differs from Clean in one respect.
`Bstr` uses `bstr.find_byte` on a slice for BAM names and string tags.
`NoHint` omits the decoded size hint for BGZF. `Auto` leaves inlining
of the buffer, frame and parser functions to the compiler. The script checks each
substitution against the current source and leaves the checkout intact.

```sh
python3 bench/controls/readers.py
python3 bench/stages.py --input reads.bam --cpu 7 \
    --program Clean=target/stages-clean --program Bstr=target/stages-bstr \
    --program NoHint=target/stages-nohint \
    --program Auto=target/stages-auto --blocks-control libdeflate=target/libdeflate-blocks \
    --save target/reader-comparison.json
```

| Stage | Work included | Check |
| --- | --- | --- |
| `blocks` | Sequential BGZF decoding, checksums and framing | Total uncompressed bytes from Python gzip |
| `records` | Stream and validate BAM records | Sum of mapped spans from pysam |
| `indexed` | Fetch one million bases per job and clip overlaps | Same span sum |
| `runs` | Add coverage endpoints and visit runs | Sum of run lengths times depth |
| `pileup` | Accumulate base counts, deletions and skips | Sum of raw depth |

The span sum includes reference skips and excludes unmapped reads.
Each clipped interval contributes its length only once across chunks.
These times are cumulative. Indexed and sequential reads use different
access patterns, so subtracting adjacent times gives only a rough estimate
of the cost of a stage.

## Reference-free CRAM output

[The conversion driver](cram_writer.py) measures reading BAM, encoding
CRAM 3.1 and writing a regular file. It needs Linux, GNU time and
[pysam](../tests/requirements.txt). Select one allowed CPU and a scratch
directory with room for one output. The example uses the small
[BAM from Seqair](https://github.com/sstadick/seqair/blob/6da4be2d59f87c0e076e7cfc8b2f561fe6909396/tests/data/test.bam).
The input may also be a local BAM with the
[supported alignments](../packages/cram/README.md#write-reference-free-cram).

```sh
make cram-example
target/oracles/bin/python bench/cram_writer.py --cpu 7 --scratch /dev/shm \
    --input ../seqair/tests/data/test.bam --samtools "$(command -v samtools)" \
    --save target/encode.json
python3 bench/cram_writer.py --report target/encode.json
```

Both converters write reference-free files with a target of 10,000
records per slice. After each run the driver uses HTSlib to read the
file. It hashes the reference dictionary and every SAM record, retaining
row order, sorting auxiliary fields and normalizing CIGAR operations.
The hash must match the original BAM. Validation time is excluded.
The [writer tests](../tests/cram_output.py) separately check binary fields,
tag order, long CIGARs and random access.

Use `--levels 0 2 6` to select a subset of levels and `--samples N` to
change the five-run default. Omit `--samtools` to measure Blood alone
or add `--program Label=PATH` for a build with the same CLI as the Blood
example. Levels are specific to each encoder. Compare size, time and
peak RSS together.
