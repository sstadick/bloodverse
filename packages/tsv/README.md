# tsv

Stream tab-separated records from [`io.Reader`](../io/README.md). Reads
arbitrary bytes. Call `row.is_utf8()` when an application requires text.
The reader imposes no column schema.

[API reference](https://sstadick.github.io/bloodverse/api.html#tsv) · [Manifest](package.blood) · [Download workspace](https://sstadick.github.io/bloodverse/downloads/tsv.zip)

```blood
namespace example

priv fn count_rows(mut table: tsv.Reader<io.Reader>) -> u64
    needs { std.sys.Fs, std.sys.Stdio } fails { std.sys.IoError, tsv.Error } {
    let count: u64 = 0
    while table.next()? {
        let row = table.row()
        if row.len() >= 2 { count += 1 }
    }
    count
}

pub fn main() -> u8 {
    provide { std.sys.Host } {
        let source = io.Reader.stdin()
        let table = tsv.Reader.new(move source)
        defer table.close_quiet()
        let count = count_rows(mut table) ?? return 1
        std.sys.Stdio.write_out("$count\n") ?? return 1
        0
    }
}
```

The example counts records containing at least two fields.
After `next()` returns true, `row()` borrows the current record until the
next call. `row.number` starts at one and counts nonempty logical records.
`row.field(i)` accepts a zero-based index below `row.len()`.

- Ignore a single initial UTF-8 BOM and blank physical lines. Accept CR,
  LF and CRLF. A final record does not need a line ending.
- Double quotes at the start of a field protect tabs and line breaks.
  Two consecutive quotes within a quoted field decode to one. An unfinished
  quote or extra bytes after the closing quote fail with a record number.
- `push_field(mut out, bytes)` writes one escaped field. Supply separators
  and the line ending yourself. `tab_u64(mut out, value)` appends a tab
  and an unsigned decimal field together. `end_row_u64(mut out, value)`
  appends the tab and field followed by a line feed.
- Unquoted records contained within a read buffer borrow its bytes.
  Quoted and split records reuse a scratch buffer. Memory grows with the
  largest record and its field count, independent of the number of records.

## Visiting rows

`reader.visit_with(request, visit)?` processes the remaining records in
order. Both callbacks can return errors. After a visit fails, another
`next_with` or `visit_with` call resumes after the failing row. The visitor
receives a borrowed `Row`. Use its field methods just as after `next()`.
For short unquoted four-column records the parser can handle several
visits per input buffer. Other shapes, quotes, and records crossing a
refill use the same parser as `next_with`.

`row.plain_bytes()` can return the original tab-delimited record without
the line terminator. It returns `None` when the parser used scratch
space, including for quoted input. `row.push_plain(mut out)` appends the
same bytes with an LF and returns `true`. When the bytes are unavailable
it returns `false` and leaves `out` unchanged. Validate the fields before
copying if the output requires a particular spelling. The
[reader tests](reader_tests.blood) cover borrowed and quoted records.

## Other input sources

`Reader<S>` owns an `io.BufRead` source. The default `next()` and
`close_quiet()` methods use `io.Reader`. For another source, pass an inline
refill function to `next_with`. It receives the source and the minimum
number of bytes requested. It should leave fewer bytes only at EOF.
The callback can return the source's own errors.

For example, both plain and BGZF sources support the callback
`{ mut source, n => let _ = source.peek(n)? }`. Use `into_source()` to
recover the input after the current record and close it.
