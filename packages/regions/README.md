# regions

Read BED intervals and individual VCF or BCF positions into a reusable
[`Vec<intervals.Interval>`](../intervals/README.md). The caller resolves
names and sets the coordinate range of each reference. This example reads
BED on standard input and counts nonempty intervals on a 100-base axis.

[API reference](https://sstadick.github.io/bloodverse/api.html#regions) · [Manifest](package.blood) · [Download workspace](https://sstadick.github.io/bloodverse/downloads/regions.zip)

```blood
namespace example

priv fn resolve(name: [u8]) -> Option<regions.Reference> {
    if bstr.equal(name, "a") { return .Some(regions.Reference { id: 0, length: 100 }) }
    .None
}

pub fn main() -> u8 {
    provide { std.sys.Host } {
        let input = io.Reader.stdin()
        defer input.close_quiet()
        let rows: Vec<intervals.Interval> = []
        regions.read_with(mut input, .Bed, resolve, mut rows,
            { mut r, n => let _ = r.peek(n)? }) ?? return 1
        let count = rows.len()
        std.sys.Stdio.write_out("$count\n") ?? return 1
        0
    }
}
```

For a single BED line, `regions.bed(line, record)?` borrows the name
from the input and parses the first three fields. Use the coordinates
directly or map the name to your own sequence IDs with a resolver like
the one above.

Use `regions.read(path, .Variants, resolve, mut rows)?` for VCF or BCF
and `.Bed` for BED. Files can be plain or BGZF. `read_with` takes a
custom [buffered reader](../io/README.md) and refill operation. Reading
appends in file order. A failed call may have appended earlier records.
Use `intervals.coalesce(mut rows)` to sort and union the results.

- BED uses the first three tab-separated fields. The start is inclusive
  and the end exclusive. The parser skips blank, comment, track and
  browser lines. Additional fields, including BED blocks, are ignored.
- VCF needs at least eight columns. A positive one-based `POS` selects
  the single interval `[POS - 1, POS)`, regardless of allele length.
- BCF 2.2 uses the zero-based position and its header's contig order
  or explicit `IDX` values. The parser checks section lengths and skips
  genotype and annotation payloads. Use a dedicated validator to check
  the fields this reader skips. See the
  [VCF and BCF specification](https://samtools.github.io/hts-specs/VCFv4.5.pdf).
- Coordinates are checked 32-bit integers. Intervals are clipped to
  reference lengths. Empty spans are discarded. Unknown references,
  reversed BED intervals and truncated BCF records fail.

The [native tests](region_tests.blood) use a source that exposes exactly
the requested lookahead to exercise every refill boundary.
