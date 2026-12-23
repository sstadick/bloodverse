# blood-perbase

Count depth, report individual bases or merge neighboring rows with
equal depth. Build the executable from the [repository root](../../README.md#get-started).

```sh
make build
target/blood-perbase help
target/blood-perbase help base-depth
```

| Command | Input | Output |
| --- | --- | --- |
| [`base-depth`](#base-depth) | Indexed BAM or CRAM | Base counts at each position |
| [`only-depth`](#only-depth) | Indexed BAM or CRAM | Depth runs or individual positions |
| [`merge-adjacent`](#merge-adjacent) | Sorted TSV file or stdin | Adjacent intervals with equal depth merged |

## Try it

Run `make demo` to generate a small alignment file and exercise all three
commands. The [demo](../../tools/demo.sh) writes BAM and CRAM copies and
checks that their base counts match. It prints zero-based, half-open
intervals after merging positions of equal depth.

```text
REF	POS	END	DEPTH
toy	0	1	0
toy	1	3	1
toy	3	5	2
toy	5	7	1
toy	7	8	0
```

Open `bam.tsv` and `depth.tsv` in the directory printed by the script to
inspect the individual positions. The [format examples](../../examples/README.md)
show how to convert SAM and build indexes.

## Alignment inputs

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
top two entries to resolve a conflict.
Reads sharing a name start a new group when the next alignment begins
at or beyond the furthest end already seen for that name.

The `--max-region-bytes` limit measures the logical read payload. Peak memory
also depends on simultaneous alignments, reference windows, output buffers
and worker count.

## only-depth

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
length or its mate-start distance below the record span. When merging mate
blocks, the first sorted block determines whether the last position of the
current job is included.

[Region files](../../packages/regions/README.md) accept plain or BGZF data.
Targets are clipped to the reference, ordered by the alignment dictionary
and merged across touching or overlapping spans unless `-M` is set.
Unrestricted regions always use `-c`. With target files, Perbase intersects
each requested span with windows of `chunksize × max(1, threads − 2)`.
This can change run breaks when `-t` changes. With `-M` the same
position can appear more than once.

## Threads and memory

`-t` sets the thread budget. For plain TSV, up to `max(1, threads − 1)`
workers process depth. With BGZF, that limit is `max(1, threads − 2)`.
Use `-T` to control compression separately or set `BLOOD_THREADS=1`
to restrict the Blood task pool to one thread.

`-C` sets the output buffering target in decimal gigabytes per worker.
Reducing it can lower memory use and limit concurrency. Allow additional
memory for read records, coverage data and codec buffers.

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
interval. A nested interval can therefore shorten a run.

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

For `merge-adjacent`, parallelism applies to block compression. Use `-T 1`
to limit compression to a single worker.

## Benchmarks

- [Four depth workloads at 32 threads](../../bench/results/2026-12-23/chr20/README.md)
- [Timings by input, command, threads and language](../../bench/results/2026-12-23/scaling/overview.md)
- [BGZF compression levels, file sizes and elapsed time](../../bench/results/2026-12-23/scaling/levels/README.md)
- [Interactive comparisons](https://sstadick.github.io/bloodverse/bench/results/index.html#current)
- [Reproduce the measurements](../../bench/perbase.md)
