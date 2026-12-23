# faidx

Read indexed FASTA and FASTQ files. `Reader` uses the offset and line
layout in the adjacent [`.fai` file](https://www.htslib.org/doc/faidx.html)
to seek directly to a requested range. Plain files use [`io`](../io/README.md).
BGZF files also need a matching [`.gzi` index](../bgzf/README.md#read-and-seek).
Detection uses the gzip magic bytes, so the filename extension is optional.

`parse` works on in-memory index bytes and does no I/O.

```blood
namespace example

pub fn main() -> u8 {
    let index = faidx.parse("chr1\t120\t6\t60\t61\n") ?? return 1
    assert index.reference_id("chr1") is .Some(0)
    assert index.entry(0).length == 120
    0
}
```

## Fetch ranges

```blood
let r = faidx.Reader.open(path)?
defer r.close_quiet()
let out = std.bytes.Bytes.new()
r.fetch("chr1", 59, 64, mut out)?
assert out.len() == 5
```

Ranges are zero-based and half-open. An empty range at the end is valid.
Reversed and out-of-bounds ranges return `Error.Bounds`. Missing names or
IDs return `Error.Unknown`. Use `r.index().reference_id(name)` once and
`r.fetch_id(id, begin, end, mut out)?` for repeated requests. For a FASTQ
index with six fields, `r.fetch_quality` returns the original quality
characters. Fetches replace the contents of `out` and preserve its capacity.

Each handle retains its own buffers. Sequence case is preserved and the
reader checks the LF or CRLF separators crossed by a request. It detects
truncated input and impossible index layouts. Rebuild the indexes after
editing a file, since valid offsets alone cannot detect a stale index.

From the repository root, `make faidx-example` builds the
[range reader](../../examples/faidx/main.blood). Use
`target/faidx --index reference.fa` to generate `reference.fa.fai`.
For BGZF, the same command creates the matching `.gzi` in the same pass.
[The indexer](../../examples/faidx/index.blood) validates the complete
input before writing. It replaces existing regular index files. Each file
is published atomically, so a write error between the two renames may
require rerunning the command. Run
`target/faidx reference.fa chr1 0 8 chr1 59 64` to print two slices.
[The interoperability tests](../../tests/hts.py) compare random slices
to pysam and the original bytes.
