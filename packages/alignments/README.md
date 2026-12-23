# alignments

Use one interface for [BAM](../seqair/README.md) and [CRAM](../cram/README.md)
records. The first four bytes select the format. The reader retains any
buffered bytes and returns a `seqair.Header` and a linear record stream.

[API reference](https://sstadick.github.io/bloodverse/api.html#alignments) · [Manifest](package.blood) · [Download workspace](https://sstadick.github.io/bloodverse/downloads/alignments.zip)

```blood
namespace example

pub fn main() -> u8 {
    provide { std.sys.Host, cramcodecs.Builtin } {
        try {
            let input = io.Reader.stdin()
            let (header, records) = alignments.Records.new(move input, "stdin")?
            defer records.close_quiet()
            while records.next(header)? is .Some(rec) {
                std.sys.Stdio.write_out(rec.name())?
                std.sys.Stdio.write_out(b"\n")?
            }
            0u8
        } catch { _ => 1u8 }
    }
}
```

The example uses only the decoders implemented in Blood. For CRAM with
bzip2 or XZ blocks, see the [optional system decoders](https://sstadick.github.io/bloodverse/packages/cramextras/index.html).

For files, use `alignments.Records.open(path, reference)?`. Both constructors
accept an optional indexed FASTA path and an optional [CRAM field
selection](../cram/README.md#selecting-fields). BAM returns its complete
borrowed record regardless of this selection.

## Indexed files

For an existing reader `r`, use `r.index_path(path)?` to locate the
sidecar, then `r.read_index(header, sidecar)?`. Share the immutable header
and index between workers. Each worker calls
`index.reopen(path, header, reference, fields)?` and creates an
`alignments.Cursor.new()` once. Defer `close_quiet()` on each stream.

`r.fetch(header, index, mut cursor, tid, begin, end)?` selects a zero-based,
half-open interval. Call `r.next_in(header, mut cursor)?` until `.None`.
Use the record before advancing. Call `fetch` again to replace the query.
Keep the header, file and index together. Do not interleave sequential and
indexed reads on the same stream.

For scheduling, `index.may_overlap(tid, begin, end)` rules out
regions that do not meet any candidate blocks. Coarse ranges can
give a positive result for an empty query. Always use `fetch` to
validate coordinates and find overlapping reads.

To consume all remaining hits at once, call
`r.visit_in(header, mut cursor, visit)?`. The callback borrows each
record only during the call. A failure stops traversal. Start a
new query before reading again. For BAM, the reader can validate
multiple records in one decoded buffer before advancing the stream.

Applications that handle a single format can depend on `seqair` or `cram`
directly. This adapter adds no per-record ownership transfer.
