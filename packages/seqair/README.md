# seqair

Read and write SAM and BAM records. Build and query BAI or CSI indexes. The
parser reads little-endian fields from borrowed buffers. It uses
[`bgzf`](../bgzf/README.md) for block checks, lookahead and virtual offsets,
[`io`](../io/README.md) for files and [`bstr`](../bstr/README.md) for
byte operations. This example prints query names from BAM on stdin.

```blood
namespace example

pub fn main() -> u8 {
    provide { std.sys.Host } {
        let input = io.Reader.stdin()
        let source = bgzf.Reader.new(move input)
        let reader = seqair.Reader.new(move source) ?? return 1
        defer reader.close_quiet()
        loop {
            let result = reader.next() ?? return 1
            let .Some(record) = result else { break }
            std.sys.Stdio.write_out(record.name()) ?? return 1
            std.sys.Stdio.write_out(b"\n") ?? return 1
        }
        0
    }
}
```

## Record access

`Reader.open(path)?` opens a file. `header()` borrows the original header
text and dictionary. Use `reference_id(name)` for a byte lookup and
`name(id)` or `length(id)` for the inverse mapping or sequence length.
Reference IDs follow the header order.

`next()?` borrows a record until the next mutating call. Consume or copy
it before advancing the stream. `parse_record(body, reference_count)?`
also works on a BAM body without its four-byte length prefix. A record
has zero-based `pos` and exclusive `end`, with a one-base query span for
placed unmapped or zero-span records. A missing position or ID is `-1`.
`base(i)` decodes one ASCII base, `base_code(i)` returns its BAM nibble
and `quality(i)` returns raw Phred values, including 255 for missing
quality. `decode_bases(mut dst)` decodes all bases into a caller-provided
slice of length `seq_len`. `packed()`, `qualities()`, `aux()` and `bytes()` return views.

Iterate `0..record.cigar_len.to_u64()` and read `record.cigar(i)`.
The low four bits identify `MIDNSHP=X` in that order. Shift right by
four to get the length. The parser checks field bounds, tag sizes,
opcodes and sequence consumption. It resolves the `CG:B,I` extension
for long CIGARs and keeps the original auxiliary bytes available.

Query names must contain just one NUL, at the end. When a name including
its terminator spans 33 to 64 bytes, the parser checks its first and
last 32 bytes with two vector loads. They may overlap. Other lengths
use bounded byte search. The [reader comparison](../../bench/README.md#bam-decoding-and-counting)
also measures `bstr.find_byte` on subslices and checks the effect of
forced inlining.

Call `record.aux_fields()` and advance the cursor with `next()` to
borrow optional fields in order. Each `AuxField` exposes the two-byte
`name`, its one-byte `kind` and the raw `data`. Strings include their
trailing NUL. Arrays begin with the element type and a little-endian
32-bit count. The cursor skips only the `CG` array that supplied the
long CIGAR. Call `valid_name()` to check SAM naming rules independently.

## SAM input

Open a file with `SamReader.open(path)?` or pass an `io.Reader` to
`SamReader.new(move input)?`. Both accept plain or BGZF SAM, including
CRLF and a final line without LF. Both return the same `Record` views as
the BAM reader. Input can be unsorted. The stream consumes a malformed
alignment before reporting a parse failure. The header and individual
lines are each limited to 16 MiB. Ordinary gzip is unsupported.

For data already in memory, call `parse_header(text)?` and reuse a
`SamParser.new()`. Call `parser.parse(header, line)?` for each row.
For custom buffered input, `read_sam_header` takes a refill callback
and leaves the first alignment unread. Names must identify header
references or use `*`. A zero position clears the reference ID.
An unavailable reference or CIGAR sets the unmapped flag. SAM letters
outside the BAM alphabet and `.` map to `N`. The parser checks decimal
field ranges and converts Phred+33 to raw scores.

## Output

Use [cram.Writer](../cram/README.md#write-reference-free-cram) to send
records or caller-owned alignments to a self-contained CRAM file.

Call `header.write_bam(mut writer)?` once on a fresh `bgzf.Writer`, then
`record.write_bam(mut writer)?` for each alignment. Close the writer to
finish the stream. Raw BAM copies keep all auxiliary bytes. Use the
input reference order throughout. Records small enough to fit in one
BGZF block stay together. Larger records span consecutive blocks.

For new records, fill a `seqair.Alignment` with a name, packed CIGAR
words, zero-based positions, ASCII IUPAC sequence, raw quality scores
and binary BAM auxiliary fields. Empty qualities encode missing scores.
`seqair.encode(alignment, header.len(), mut buffer)?` replaces a
`Vec<u8>` and returns a validated record borrowing it. Its storage
can be reused after the last use of that record. For up to 65,535
CIGAR operations and no tags, the encoder can return this view directly.
It shares query length and reference span checks with the parser. For
tags and longer CIGARs it parses the final body to validate the layout
and resolve any `CG` array. The [encoder tests](encode_tests.blood)
compare the fields on both sides of the 65,535-operation boundary.

For SAM output, `header.format_sam(mut text)?` and
`record.format_sam(header, mut text)?` each replace a `Vec<u8>` with
LF-terminated text. The header writer checks the binary dictionary
against any text dictionary and supplies missing `@SQ` lines. Records
expand long CIGARs and omit their storage-only `CG` array. Integer
fields use decimal `i`, arrays keep their subtype and floats use
round-trip formatting. Numeric qualities above 93 cannot be represented
as standard Phred+33. A first quality of 255 indicates missing scores.

Both readers have `into_parts()` so a program can keep the owned header
while advancing the records. See the [transcoder](../../examples/transcode/main.blood)
for SAM, BAM, pipes and parallel compression.

## Indexed access

For coordinate-sorted files, keep the reader, index and cursor alive
across requests. `Index.open_for(path)?` looks for `file.bam.csi`,
`file.csi`, `file.bam.bai` and `file.bai` in order. `Index.open(path)?`
selects an explicit index. `parse_index(bytes)?` takes the decoded bytes.

```blood
let index = seqair.Index.open_for(path)?
let cursor = seqair.Cursor.new()
reader.fetch(index, mut cursor, tid, begin, end)?
while reader.next_in(mut cursor)? is .Some(record) {
    // An alignment overlapping [begin, end). Apply flag filters here.
}
```

The query first collects, sorts and coalesces candidate chunks. The
reader checks overlaps, preserves file order and supports backwards
queries. A new `fetch` cancels an unfinished query. Use one reader
and cursor per worker. Avoid interleaving seeks or sequential reads
with a query. `tell()` and `seek(offset)?` operate on record boundaries.

For multiple workers, `reader.into_parts()` returns the owned `Header`
and a `Records` handle at the current position. Each worker can use
`Records.reopen(path, header)?` for a new stream on the same file. This
shares one immutable dictionary and avoids parsing the header on every
worker. Call `close_quiet` on each stream when finished.

On a `Records` handle, `records.visit_in(mut cursor, visit)?` consumes
all remaining hits. Each callback borrows the record until it returns.
A callback can fail. Start a new query after an error. The reader
parses consecutive records in the same decoded buffer together and
refills for records that cross a block boundary.

Each reader remembers up to 16 layouts of short optional fields.
A [layout](layout.blood) describes type positions and string boundaries.
It checks type bytes, terminators and the absence of embedded NULs
on every use. Arrays, including long CIGARs, always use the full parser.
The cache never retains borrowed bytes or tag values.

`index.may_overlap(tid, begin, end)` is a conservative scheduling hint.
A negative result rules out hits for a valid query. A positive one
can mean only that a coarse bin intersects the interval. Use `fetch`
to validate the query and read records.

A BAM and its index must refer to the same file. The reader checks the
reference count and rejects backwards coordinates it encounters. A stale
index with plausible offsets can still miss records. BAI supports positions
below 2²⁹. CSI accepts shifts up to 31 and depths up to 10. Coordinates
must fit in 32 bits. Sequential reads also accept unsorted BAM.

For index creation, call `reader.build_index(csi, mut bytes)?` on a
seekable BAM reader. It rewinds and validates coordinate order, including
a final group of unplaced records. It serializes one reference at a
time into a `Vec<u8>`, including per-reference counts and the final
unplaced count. Write BAI directly. Write CSI through `bgzf.Writer`.
The example stages the index before replacing an existing file.
If several indexes exist, remove stale ones before querying.

## Try it

```sh
make bam-example transcode-example
target/transcode sam bam sorted.sam 4 > reads.bam
target/bam --csi reads.bam
target/bam reads.bam
target/bam reads.bam chr1 0 150 chr2 400 630
target/transcode bam sam reads.bam > copy.sam
```

The [example](../../examples/bam/main.blood) outputs name, reference ID,
start, end, flags, mapping quality, CIGAR, sequence and the quality sum.
The [handwritten fixtures](../../tests/bam.py) exercise split blocks,
duplicate ranges and corrupt input. [Comparisons with pysam](../../tests/hts.py)
check record summaries, transcodes, index counts and the order of
overlapping records. [Round-trip fixtures](../../tests/transcode.py)
exercise optional fields, long reads and malformed text.

See [SAM v1 sections 4 and 5](https://samtools.github.io/hts-specs/SAMv1.pdf)
and the [CSI specification](https://samtools.github.io/hts-specs/CSIv1.pdf).
