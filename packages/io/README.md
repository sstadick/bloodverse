# io

Blocking, buffered, binary-safe input and output. Depends only on
[`bstr`](../bstr/README.md). A complete [line filter](../../examples/lines/main.blood)
demonstrates the lifetime and error handling of both handles.

This example echoes records, including non-UTF-8 bytes, with one LF
after each. An incomplete final line is still a record.

```blood
namespace example

pub fn main() -> u8 {
    provide { std.sys.Host } {
        let source = io.Reader.stdin()
        defer source.close_quiet()
        let dest = io.Writer.stdout()
        try {
            while source.read_line()? is .Some(line) { dest.write_line(line)? }
        } catch {
            std.sys.IoError { .. } => { dest.abort(); return 1 }
        }
        dest.close() ?? return 1
        0
    }
}
```

## Input

`Reader.open(path)` opens a file. `Reader.from_file(move fd, size)` takes
ownership of a descriptor and controls refill size. `Reader.stdin()` leaves
stdin open. The default is 64 KiB. The following operations share a position.

| Call | Result |
| --- | --- |
| `r.read_line()?` | Borrowed line without LF or CRLF. Preserves bare CR, empty records and arbitrary bytes. `.None` at EOF. |
| `r.read_until(delimiter)?` | Same, but includes the delimiter when present. |
| `r.read_bytes(mut dst, n)?` | Append up to `n` bytes to `std.bytes.Bytes`. Returns the number read. |
| `r.peek(n)?` | Borrow up to `n` bytes without advancing. May wait for input or EOF. |
| `r.fill_buf()?` | Borrow an available chunk. Empty means EOF. |
| `r.consume(n)` | Advance within the chunk. Requires `n <= r.buffer().len()`. |
| `r.position()` | Offset of the next unread byte, excluding lookahead. |
| `r.seek(at)?` | Move to an absolute file offset. A later read reports any underlying positional I/O error. |
| `r.read_at(at, n, mut dst)?` | Append up to `n` bytes at an absolute file offset without moving the cursor. |
| `r.size()?` | Read the file size in bytes. |

A borrowed slice expires at the next mutating operation. To retain it,
copy with `out.push_bytes(line)`. Reads spanning refills can grow the buffer
to the longest record or lookahead. Use `fill_buf` and `consume` when a
caller requires a hard memory bound. `r.close()?` reports close errors.
`defer r.close_quiet()` is convenient when only read errors matter.

## Buffered sources

`io.BufRead` has two operations for parsers. `unread()` borrows the
available bytes and `advance(n)` consumes up to that many bytes. Neither
performs I/O. The caller supplies a separate refill operation that can
report the errors of the underlying source. Both `io.Reader` and
[`bgzf.Reader`](../bgzf/README.md) implement this interface. See
[`tsv.Reader.next_with`](../tsv/reader.blood) for an example.

Use `io.until_len` to request a delimited prefix without advancing a
buffered source. `io.skip_with` skips bytes across refills. Both take
the same callback as `tsv.Reader.next_with`. [Region parsing](../regions/regions.blood)
uses these operations on plain and BGZF input.

## Output

`Writer.create(path)?` truncates the destination immediately.
`Writer.atomic(path, mode)?` stages a sibling file until a successful
`close`. `Writer.stdout()` leaves stdout open. `Writer.from_file(move fd, size)`
takes ownership of a descriptor. `write` copies short chunks into the buffer
and bypasses it for a chunk at least as large as its capacity. `write_line`
adds one LF. `flush` makes buffered bytes visible to the underlying stream.

Close after successful writes. Call `abort` after failure to discard pending
bytes and remove an atomic writer's temporary file. Already sent output on
a direct stream cannot be rolled back. Neither flush nor close promises
power-loss durability.

Before writing a companion file such as an index, use
`sidecar_mode(source, destination)?` with `Writer.atomic`. It returns
0644 for a fresh path and preserves the permission bits of an existing
regular file. It rejects symlinks and detectable aliases of the input.
Use a trusted directory, since the check precedes the staged write.

## Reusing output buffers

`BufferPool.new(capacity, retained)` creates a thread-safe cache with
space for `retained` idle byte buffers. The cache starts empty. `take()`
returns empty `std.bytes.Bytes`, allocating only when no buffer is
available. Pass the buffer to its next owner by moving it. The last
consumer calls `pool.recycle(move buffer)`. The pool drops any buffer
whose capacity changed, and any that arrive when the cache is full.
`pool.release()` closes the pool after all users finish.

The limit applies to idle buffers. A separate bounded channel can limit
queued work. Resetting the length leaves the old bytes in the allocation.
See [ordered Perbase output](../../bins/perbase/parallel.blood) for a
producer and consumer sharing a pool.

## Positioning

`w.position()` includes unflushed bytes. On a direct file, `w.seek(at)?`
flushes any pending bytes before moving to the absolute offset. Atomic
writers, stdin and stdout reject seeks. Use a regular file opened without
append mode for positional writes.

Both positions start at zero. For a pre-positioned descriptor passed to
`from_file`, positions are relative to the starting point until the first
seek. Thereafter, reads and writes use absolute file offsets. A seek beyond
EOF is allowed. Reads there are empty. Writing past EOF may leave a hole.

The reader and writer are linear. Blood checks that all exits consume each
handle. I/O uses `std.sys.Fs` and `std.sys.Stdio`. Inspect the exact capability
and error rows with `blood map --sig --docs packages/io`.
