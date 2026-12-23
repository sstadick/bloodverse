# cram

Read and write [CRAM 3.0 and 3.1](https://samtools.github.io/hts-specs/CRAMv3.pdf)
and build or query a CRAI index. Each record is a borrowed
[`seqair.Record`](../seqair/README.md#record-access), with the same
zero-based positions, packed CIGAR and base access as BAM.

```blood
namespace example

pub fn main() -> u8 {
    let idx = cram.parse_index(b"0\t1\t42\t512\t128\t2048\n") ?? return 1
    assert idx.len() == 1 && idx.has_bins(0) && !idx.has_bins(1)
    0
}
```

## Stream records

[The example program](../../examples/cram/main.blood) emits SAM. Use an
indexed local FASTA for external references. Pass `-` to the example,
or an empty reference path to the library, for reference-free files or
slices with an embedded reference. No URL or header path is followed.

```sh
make cram-example
target/cram --crai reads.cram
target/cram reads.cram reference.fa > reads.sam
target/cram self-contained.cram - > self-contained.sam
target/cram reads.cram reference.fa chr1 200 450 chr2 0 100
```

For a pure Blood reader, provide `std.sys.Host` and `cramcodecs.Builtin`
at the entry point. To enable bzip2 or XZ blocks, provide `std.sys.Host`,
`cramextras.Native` and `cramextras.System` instead. See the
[system provider](../cramextras/README.md) for the manifest entries.

`Reader.open(path, reference)?` returns a linear reader. Defer
`reader.close_quiet()` and call `reader.next()?` until `.None`.
For simultaneous use of a record and its header, call `into_parts()`
once and then `records.next(header)?`. Close the separated record
stream. Finish with each record before advancing. Mate fields are
resolved within a slice. Lossy names use the file basename and a counter.

## Write reference-free CRAM

The writer stores bases, qualities, names, ordered tags and detached
mate fields without a reference FASTA. It produces one multi-reference
slice per container. Use a sorted input if you plan to create an index.

```sh
make cram-example
target/cram --from-bam reads.bam > reads.cram
target/cram --from-sam reads.sam 2 0 5000 > reads-3.0.cram
target/cram --crai reads.cram
target/cram reads.cram - > check.sam
```

The three optional numbers are compression level, minor version and
maximum records per slice. Use `-` for stdin. Pass an `io.Writer` to
`cram.Writer.new` for a file, stdout or an atomic destination. The
writer needs `std.sys.Fs` and `std.sys.Stdio`. Encoding uses Blood's
[DEFLATE library](../deflate/README.md) and needs no external provider.
The [example](../../examples/cram/main.blood) handles both SAM and BAM.

```blood
let (h, rows) = seqair.Reader.open(path)?.into_parts()
defer rows.close_quiet()
let dest = io.Writer.atomic(output, 420)?
let writer = cram.Writer.new(move dest, h, cram.WriterOptions { level: 2 })?
try {
    while rows.next()? is .Some(record) { writer.write(record)? }
} catch { e => { writer.abort(); fail e } }
writer.close()?
```

`write` copies the record into reusable streams. For caller-owned
fields use `write_alignment` with a [seqair.Alignment](../seqair/README.md#output).
`flush` completes a pending container and drains the I/O buffer.
`close` appends the EOF marker and commits staged files. Check both
operations for errors. A failed write or flush prevents further output.
Use `abort` to release the writer after an error. Direct file creation
truncates the destination. Only an atomic writer can undo earlier flushes.

| WriterOptions field | Default | Meaning |
| --- | ---: | --- |
| `minor` | 1 | Version 3.0 or 3.1 |
| `level` | 6 | Zero stores raw blocks. Levels 1–9 use gzip when smaller. |
| `records_per_slice` | 10,000 | Close the slice before adding another record |
| `max_record_bytes` | 16 MiB | Maximum BAM payload and query length, including missing sequence |
| `max_slice_bytes` | 64 MiB | Conservative admission budget for record data, at most 256 MiB |

A missing sequence uses its CIGAR length for admission. Per-record
budgets include space for features, qualities, tags and names. The
record and slice limits bound payloads. Reusable buffers, compression
state and framing use additional memory.

CRAM decoding normalizes `=` and `X` to `M`, drops zero-length
operations and merges adjacent identical operations. A mapped record
needs a position, a reference and a nonempty CIGAR. An unmapped record
must have zero mapping quality and no CIGAR. Empty names, inconsistent
mate flags, out-of-range coordinates, reserved `cF` tags and nonstandard
double tags are rejected. Input and output must share the same reference
dictionary. This writer does not sort, build an index, fetch a reference
or use entropy codecs.

## Indexed access

`cram.build_index(path, mut out)?` writes plain CRAI text to a `Vec<u8>`.
It checks coordinate order and compressed block CRCs in one pass. It
reads positions and reference spans without loading FASTA or materializing
SAM records. Multi-reference slices have one entry per reference. The
example's `--crai` command writes BGZF to `reads.cram.crai` with an atomic
rename after a successful scan. Existing regular file permissions survive.
It rejects symlinks and aliases of the source file.

`Index.open_for(path)?` looks for `reads.cram.crai` and then `reads.crai`.
Plain, gzip and BGZF indexes are accepted. `parse_index` consumes plain
CRAI bytes. Unplaced rows do not participate in range queries.

Use a shared immutable index and one `Cursor.new()` per reader.
Call `reader.fetch(index, mut cursor, tid, begin, end)?` and then
`reader.next_in(mut cursor)?`. Coordinates are zero-based and end-exclusive.
A new query replaces the previous one. The reader deduplicates slice
addresses, checks the CRAI offsets and sizes against the container, then
filters records by actual span. It reuses the most recently decoded slice.
Supply the matching index and a coordinate-sorted file. Use separate
handles for sequential and indexed access.

## Selecting fields

The optional final argument to `Reader.open` and `Reader.new` is a
`cram.Fields` value. Omitted fields are absent on the returned BAM record.
The library keeps flags, coordinates, mates, CIGAR and mapping quality in
every mode.

| Mode | Name | Bases | Qualities | Auxiliary tags |
| --- | --- | --- | --- | --- |
| `.All`, the default | Yes | Yes | Yes | Yes |
| `.Bases` | Yes | Yes | Yes | No |
| `.Sequence` | Yes | Yes | Filled with 255 | No |
| `.NamedSpans` | Yes | No | No | No |
| `.Spans` | `*` | No | No | No |

Use `.Sequence` when the consumer needs the bases but will ignore their
quality. Use `.Bases` or `.All` for any comparison of base qualities.

Independent unused streams can skip decompression. Their block CRCs are
still checked. A stream shared with required data must be decoded. Use
`.All` to exercise the entire decoding path. The external reference
requirement also applies to span queries.

## Limits and validation

A reader buffers the current container and reconstructs a slice at a time.
There is a 256 MiB limit on a container and on aggregate decoded block
bytes per slice, and a 16 MiB limit on individual record fields. Multiple
buffers and codec tables contribute to peak memory. A full sequential read
requires the EOF container. A range query visits only the selected slices.

Supported block methods include raw, gzip and the
[entropy codecs](../cramcodecs/README.md). An unsupported encoding returns
`cram.Error.Unsupported`. The reader checks header and block CRCs and compares
nonzero single-reference slice digests with the local FASTA window. Multi-reference
slices use an initial pass to size the reference windows. The FASTA may be
[plain or BGZF](../faidx/README.md). The index builder works on existing CRAM
files. Use [seqair](../seqair/README.md) to write alignments as SAM or BAM.

The [writer benchmark](../../bench/results/2026-12-23/README.md#reference-free-cram-output)
compares time, peak memory and file size with samtools on the same input.
[Writer checks](../../tests/cram_writer.py) validate lengths, CRCs and
block compression. [Independent decoding tests](../../tests/cram_output.py)
check Blood files against the original BAM with HTSlib.
[Compatibility tests](../../tests/cram.py) compare all record fields,
tags, CRAI rows, shuffled queries with both index writers and readers,
and both Perbase commands on generated files.
