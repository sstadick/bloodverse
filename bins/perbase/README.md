# blood-perbase

Build these [Perbase](https://github.com/sstadick/perbase) commands with
`make build` in the repository root. They run as a single Blood executable
without a runtime dependency on Rust, Goose or HTSlib. Run
`target/blood-perbase help` for the command list or
`target/blood-perbase help base-depth` for a command's options.
`-V` and `--version` identify the development build.

Try `make demo` for a [complete local example](../../tools/demo.sh)
that runs all three commands on two synthetic records.

Both depth commands take a coordinate-sorted [BAM](../../packages/seqair/README.md#indexed-access)
with BAI or CSI, or a [CRAM 3.0 or 3.1](../../packages/cram/README.md) with
CRAI. The [reader](../../packages/alignments/README.md) detects the format
from the file bytes. For `reads.cram` put `reads.cram.crai` or `reads.crai`
beside the input. Run `make cram-example` then `target/cram --crai reads.cram`
to generate the index. Supply `-r reference.fa` for CRAM with an external
reference. Embedded and reference-free files can omit `-r`. The decoder
uses local files only. CRAM blocks compressed with bzip2 or XZ need
the corresponding [system library](../../packages/cramextras/README.md).

## base-depth

To include reference characters, pass an indexed FASTA. The [reference reader](../../packages/faidx/README.md)
uses the adjacent `.fai` file and, for BGZF data, a `.gzi` index.

```sh
target/blood-perbase base-depth reads.bam
target/blood-perbase base-depth reads.cram -r reference.fa
target/blood-perbase base-depth reads.bam -z -k -r reference.fa -b targets.bed
target/blood-perbase base-depth reads.bam -F 3848 -q 20 -Q 20 -t 6 -o counts.tsv
target/blood-perbase base-depth reads.bam -m --mate-resolution-strategy BaseQualMapQualIUPAC
```

Output is TSV in reference order. By default positions start at one.
`-z` starts them at zero. Empty results have no header. `-k` adds a row
for every uncovered position in the selected regions.

| Columns | Meaning |
| --- | --- |
| `REF`, `POS` | Reference name and position |
| `REF_BASE` | Original case-preserved FASTA character, only with `-r` |
| `DEPTH` | Passing bases and deletions |
| `A C G T N` | Base counts. Input ambiguity, absent bases and qualities below `-Q` contribute N. Missing BAM qualities have numeric value 255. |
| `R Y S W K M` | Two-base IUPAC results from mate resolution |
| `INS` | Insertion events anchored after a passing base |
| `DEL` | Passing deletions |
| `REF_SKIP` | Passing reference skips from CIGAR `N`, excluded from depth |
| `FAIL` | Reads rejected by mapping quality or flag filters, after optional grouping |
| `COUNT_OF_MATE_RESOLUTIONS` | Passing groups with multiple contributions at this position |
| `NEAR_MAX_DEPTH` | True when admitted raw depth exceeds the limit minus one percent rounded down |

The filters `-f`, `-F` and `-q`, selection `-b`, `-B` and `-M`, scheduling
`-c` and `-t`, and output `-o`, `-Z`, `-T` and `-L` follow the
[only-depth options](#only-depth) below. The per-worker buffering target
`-C` defaults to 64 MiB for base counts. Additional options follow.

| Option | Behavior |
| --- | --- |
| `-Q`, `--min-base-quality-score` | Minimum base quality, 0 through 255. Defaults to 0. A low-quality base still contributes to depth. |
| `-D`, `--max-depth` | Whole-read admission limit before filtering or grouping. Defaults to 100,000. See [admission semantics](../../packages/pileup/README.md#optional-depth-limit). |
| `--max-region-bytes` | Logical read payload per region from 1 to 4,294,967,295. Defaults to the upper bound. Includes records later rejected by the depth limit. |
| `--ref-cache-size` | Maximum cached FASTA windows per worker. Defaults to 10. Zero disables caching. |
| `-m`, `--mate-fix` | Resolve all overlapping reads with the same query name, including unpaired and secondary records. |
| `--mate-resolution-strategy` | Case-insensitive preference rule for `-m`. Defaults to `Original`. |

### Mate resolution

Passing reads win over rejected ones. `Original` prefers higher MAPQ,
then the first-in-pair flag. This rule also covers missing sequence,
deletions and reference skips. `IUPAC` combines disagreeing bases and
`N` reports disagreement as unknown. Prefix `FirstInPair`, `IUPAC` or `N`
with `BaseQualMapQual` or `MapQualBaseQual` to compare the two qualities
in that order before resolving ties. For example, `MapQualBaseQualN`
uses MAPQ first, base quality second, and calls unresolved conflicts N.
Base quality filtering happens after choosing the representative.

For three or more reads sharing a name at a position, the order of
comparisons can change the answer. For example, under `IUPAC` two
called bases tie, but a comparison involving a deletion falls back
to mapping quality. Blood ranks a new entry against the earlier entries
from last to first, stopping at the first one it loses to. It uses the
top two entries to resolve a conflict. This follows Goose. The
[21-read example](../../tests/base.py) calls `R C R` in Blood, Goose
and Zig. The Rust 1.4.1 build called a deletion at the middle position.

Without `-m`, [streaming counts](../../packages/pileup/README.md#streaming-counts)
work directly on packed bases. With `-m`, overlapping reads can affect one
another, so the program retains active records and processes completed
positions in batches. Each batch targets 256 KiB of new logical
payload and can grow when long reads cross batch boundaries.
A repeated query name starts a new group when its next alignment
begins at or beyond the furthest end seen for that name. With `Original`,
if each group has at most two reads, the same read wins throughout
their intersection. The
counter [masks the losing overlap](../../packages/pileup/README.md#summing-selected-reads)
and keeps both reads in the raw depth. More complex groups and choices
that depend on each base use column traversal.

For per-base output, [the writer](base.blood) combines the depth and
A, C, G, T, N fields when they all fit in single digits. When a single
base accounts for the entire two-digit depth, those two nonzero fields
share the same digits. Mixed counts and the IUPAC columns use ordinary
[TSV numeric fields](../../packages/tsv/README.md).

When `-Q` is zero and the strategy does not compare base quality,
the mate buffers omit quality scores. On CRAM this can also skip
decompressing independent quality streams. The logical payload limit
is independent of resident memory. Peak usage also depends on simultaneous alignments,
reference windows, buffers and worker count.

## only-depth

CRAM coverage reads CIGAR, flags, coordinates and mapping quality. Mate
correction also retains query names. Independent unused blocks skip
decompression after checksum validation.

```sh
target/blood-perbase only-depth reads.bam
target/blood-perbase only-depth reads.cram -r reference.fa
target/blood-perbase only-depth reads.bam -n -k -z -b targets.bed
target/blood-perbase only-depth reads.bam -F 3848 -q 20 -t 6 -Z -o depth.tsv.bgz
target/blood-perbase only-depth reads.bam -z | target/blood-perbase merge-adjacent
```

The default output has `REF`, `POS`, `END` and `DEPTH` columns.
Coordinates start at one, with `END` exclusive. For example, the first
three positions are `[1, 4)` by default and `[0, 3)` with `-z`.
Equal-depth runs include empty stretches and stop at the end of each
job. Pipe these runs through `merge-adjacent` to merge across job
boundaries on sorted, nonduplicated targets.

| Option | Behavior |
| --- | --- |
| `-n`, `--no-merge` | Output individual positions. By default omit zero-depth positions in this mode. |
| `-k`, `--keep-zeros` | Include zero-depth positions with `-n`. |
| `-z`, `--zero-base` | Subtract one from both output coordinates. |
| `--bed-format` | Omit the header, leave field four empty and put depth in field five. Use `-z` for BED coordinates. |
| `-x`, `--fast-mode` | Count whole fetch spans, including reference skips and the one-position fetch span of zero-length alignments. Conflicts with `-m`. |
| `-m`, `--mate-fix` | Union covered blocks from eligible same-name mates. |
| `-q`, `--min-mapq` | Minimum mapping quality from 0 to 255. Defaults to 0. |
| `-f`, `--include-flags` | Require every bit in this decimal 16-bit SAM mask. Defaults to 0. |
| `-F`, `--exclude-flags` | Reject any bit in this mask. Defaults to 0. |
| `-b`, `--bed-file` | Select zero-based half-open intervals from BED. |
| `-B`, `--bcf-file` | Add VCF or BCF positions to the target set. Each record selects one position. |
| `-M`, `--skip-merging-intervals` | Preserve duplicates and overlaps among requested intervals. |
| `-r`, `--ref-fasta` | Indexed FASTA for CRAM with an external reference. BAM coverage needs no reference. |
| `-c`, `--chunksize` | Bases per job without target files. Defaults to 1,000,000. |
| `-t`, `--threads` | Thread budget, capped at the Blood task pool width. Defaults to that width. |
| `-C`, `--channel-size-modifier` | Decimal GB of result buffering per worker. Defaults to 4 MiB for runs and 32 MiB for `-n`. |
| `-o`, `-Z`, `-T`, `-L` | Same output options as `merge-adjacent`. Compression defaults to four workers for depth. |

### Counting and regions

The default counts `M`, `=`, `X` and `D` operations. Reference skips
advance the position. Insertions and clipping add no reference positions.
The [counter](../../packages/coverage/README.md) adds and subtracts at the
boundaries of each covered block. An eligible mate is paired, has the
same reference as its mate and has either half its absolute template
length or its mate-start distance below the record span. For parity with
Perbase, when unioning mate blocks the first sorted block determines
whether the last position of the current job is included.

The [interner](../../packages/bstr/README.md#intern-byte-strings)
assigns an integer ID to each distinct eligible query name within a
job. The counter keeps the first block for each ID and can extend it
directly on overlapping or touching spans with a later start.
Ties, earlier starts and disconnected spans use the sorted path.
The [decimal cursor](../../packages/bstr/README.md#write-coordinate-pairs)
can reuse the preceding endpoint when writing the next run. With `-n`
it advances by one position per row. Both paths preserve the public
chunk boundaries.

[Region files](../../packages/regions/README.md) accept plain or BGZF data.
Targets are clipped to the reference, ordered by the alignment dictionary
and merged across touching or overlapping spans unless `-M` is set.
Unrestricted regions always use `-c`. With target files, Perbase intersects
each requested span with windows of `chunksize × max(1, threads − 2)`.
This can change run breaks when `-t` changes. With `-M` the same
position can appear more than once.

On BAM, parallel `only-depth` without `-m` can subdivide a large job
into queries of about 65,536 bases to keep more workers busy. The
ordered writer joins equal-depth runs across these internal cuts.
It keeps the breaks at the original chunk and target boundaries.
The BAM and CRAM indexes also let the scheduler group short jobs
that have no candidate records. Each region is still processed.

For plain TSV the number of depth workers is at most `max(1, threads − 1)`.
For BGZF output it is at most `max(1, threads − 2)`, with compression
controlled separately by `-T`. Each worker opens its own input stream
and shares the immutable dictionary and index. The writer drains
results in job order and returns spent buffers to a
[shared pool](../../packages/io/README.md#reusing-output-buffers).
With one depth worker, a plain TSV file can still use a separate
writer if the runtime has spare threads and the queue budget allows.
Standard output is synchronous in this case. Set `BLOOD_THREADS=1`
to restrict the Blood task pool to one thread.

`-C` takes a decimal number of gigabytes per worker. A queue holds at
least one batch. Its target is at most 64 MiB, with a 2 GiB ceiling
divided across active slots. Batches end on row boundaries after 256 KiB
or, for a target below 1 MiB, after 64 KiB. A long row can exceed the
target. Budgets below 64 KiB can reduce the number of active slots.
Subdivided BAM queries can use two queue slots per worker. They
divide the same byte budget between those slots.

At larger budgets, every worker can start a job. To limit memory while
preserving output order, the first eight jobs can fill their queues.
Later jobs may write eight batches before waiting. With `-m`, twelve jobs
can fill their queues and later jobs begin with four batches. The writer
moves this window forward with every completed job. The limit applies
when `-C` exceeds 4 MiB and the queue can hold more than the initial
batches. Read records, coverage pages and codec buffers use additional
memory. A single worker can be faster when most regions contain no reads.

See the [thread measurements](../../bench/results/2026-12-23/scaling/README.md)
for elapsed time, peak RSS and CPU time on the same input.

## merge-adjacent

Supply sorted plain or BGZF TSV, or omit the input to read a pipe.

```sh
target/blood-perbase merge-adjacent [OPTIONS] [INPUT]
target/blood-perbase merge-adjacent depth.tsv -o runs.tsv
target/blood-perbase merge-adjacent depth.tsv.gz -Z -T 4 -L 2 -o runs.tsv.gz
printf 'a\t0\t1\t2\na\t1\t3\t2\na\t3\t5\t4\n' | target/blood-perbase merge-adjacent -n
```

```text
REF	POS	END	DEPTH
a	0	3	2
a	3	5	4
```

| Option | Behavior |
| --- | --- |
| `INPUT` | Read a file. With `-` or no path, read stdin. |
| `-n`, `--no-header` | Input starts with data in `REF POS END DEPTH` order. Extra fields are ignored. |
| `-o FILE`, `--output FILE` | Write a regular file. `-` selects stdout, the default. |
| `-Z`, `--bgzip` | Encode BGZF output on a file or stdout. |
| `-T N`, `--compression-threads N` | Use up to N compression workers. Defaults to the Blood task pool width. |
| `-L N`, `--compression-level N` | Level 0 through 9. Defaults to 2. Zero emits stored blocks. |
| `-h`, `--help` | Show usage and exit. |
| `--` | Treat the next argument as an input path even if it begins with `-`. |

### Record rules

Provide rows in reference and position order. The command makes one pass.
It neither sorts nor verifies the order. It extends the active run if the
next reference and depth match and the next position is at or before the
active end. The incoming end replaces the previous end, even for a nested
interval. This follows Perbase and can shorten a run.

- With a header, column order is flexible. `REF`, `POS` and `DEPTH` are
  required. `chrom`, `chromStart`, `chromEnd` and `COV` are accepted aliases
  for `REF`, `POS`, `END` and `DEPTH` respectively. Names are case-sensitive.
  Duplicate recognized columns or aliases are errors.
- An absent `END` column or an empty `END` field means `POS + 1`. Headerless
  input still needs the third field. Numbers are checked unsigned 64-bit
  decimal values. A leading plus is allowed. No spaces are stripped.
- Records must be UTF-8 and have consistent widths. [TSV quoting](../../packages/tsv/README.md)
  permits tabs, quotes and line endings in a reference name.
- Output always uses `REF`, `POS`, `END` and `DEPTH` with tabs and LF.
  No data rows means no output, including no header.

## Files and failures

Errors write a diagnostic to stderr and return status 1. Record numbers count
nonempty logical records starting at one, including the header. Stdout may
already contain complete batches when an error occurs.

File output uses a sibling temporary file and a final rename. A parse failure
leaves the destination intact. The command refuses to replace a symlink, a
special file, or an input file identified by path or file ID. Use a pipe or
shell redirection for stream destinations. As with other shell commands,
redirecting stdout to the input file truncates it before the program starts.

## Compression

For `merge-adjacent`, input filenames ending in `.gz`, `.gzip`, `.bgz` or `.bgzf` select
[BGZF](../../packages/bgzf/README.md). Other paths and stdin carry plain
TSV. For an ordinary gzip stream, pipe `gzip -dc input.tsv.gz` into
`target/blood-perbase merge-adjacent`. The output format depends only on
`-Z`. Without this flag, even a path ending in `.gz` receives plain data.

See [BGZF file sizes and elapsed times](../../bench/results/2026-12-23/scaling/levels/README.md)
for level and worker choices on a 20.7-million-row depth TSV.

For `merge-adjacent`, parallelism applies to block compression. Use `-T 1`
to bound compression to a single worker. The merge processes input in
order and holds only the current run, record buffers and compression
workspace. An unquoted row with the four standard columns and canonical
decimal fields can be copied directly after validation. The
[TSV reader](../../packages/tsv/README.md#visiting-rows) recognizes three
tabs before LF and the writer can append a short row in one fixed-width
copy. A [controlled comparison](../../bench/README.md#merge-controls)
checks string equality and row copying inside the merge loop. If another row
extends that run, the writer replaces the provisional record before
flushing the buffer.

See the [roadmap](../../docs/roadmap.md) for alignment formats and next steps.

[Base-count tests](../../tests/base.py) · [Coverage tests](../../tests/only.py) · [Merge tests](../../tests/merge.py) · [Benchmarks](../../bench/README.md)
