# fastx

Read records from FASTA or FASTQ or build a reference index. This
package depends on [`bstr`](../bstr/README.md) and [`io`](../io/README.md).
It accepts non-UTF-8 data when streaming. It preserves the original
case and joins wrapped lines, dropping LF or CRLF terminators.

[API reference](https://sstadick.github.io/bloodverse/api.html#fastx) · [Manifest](package.blood) · [Download workspace](https://sstadick.github.io/bloodverse/downloads/fastx.zip)

```blood
namespace example

pub fn main() -> u8 {
    provide { std.sys.Host } {
        let reader = fastx.Reader.new(io.Reader.stdin())
        defer reader.close_quiet()
        while (reader.next() ?? return 1) {
            let record = reader.record()
            let n = record.sequence.len()
            std.sys.Stdio.write_out(record.name) ?? return 1
            std.sys.Stdio.write_out("\t$n\n") ?? return 1
        }
        0
    }
}
```

The example prints name and length. A header starts with `>` for FASTA
or `@` for FASTQ. Its first word gives the name and the rest is the
comment. FASTQ needs a `+` line followed by exactly as many quality
characters as sequence bytes. A quality line may start with `@` or `>`.
Finish with a borrowed record before advancing the reader.

## Index creation

Call `reader.index(mut out)?` at the start of a plain file to append
[`.fai` text](https://sstadick.github.io/bloodverse/packages/faidx/index.html) to a `std.bytes.Bytes` buffer. During
indexing, the reader counts sequence bytes instead of joining entire
sequences. It retains the index, names and enough input for the longest
line. Names must be unique and valid UTF-8. Sequences must be nonempty
and consistently wrapped, with only the final line allowed to be
shorter. FASTQ quality lines must use the same layout as the sequence.
An indexing failure restores the previous output length.

`Reader<S>` accepts any `io.BufRead`. For [BGZF](https://sstadick.github.io/bloodverse/packages/bgzf/index.html),
use `next_with` or `index_with` and a refill callback such as
`{ mut source, n => let _ = source.peek(n)? }`. Recover the original
source with `into_source()` to close it. To build a `.gzi` at the same
time, start index collection on the BGZF reader before the first
read, then take the index from the recovered reader after EOF.
