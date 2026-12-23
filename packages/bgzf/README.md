# bgzf

Read, seek and write BGZF streams in Blood. Uses [`io`](../io/README.md),
[`deflate`](../deflate/README.md) and the Blood task pool. The underlying
block format is specified in [SAM v1, section 4.1](https://samtools.github.io/hts-specs/SAMv1.pdf).
The example copies a BGZF stream on stdin to plain stdout.

[API reference](https://sstadick.github.io/bloodverse/api.html#bgzf) · [Manifest](package.blood) · [Download workspace](https://sstadick.github.io/bloodverse/downloads/bgzf.zip)

```blood
namespace example

pub fn main() -> u8 {
    provide { std.sys.Host } {
        let source = io.Reader.stdin()
        let reader = bgzf.Reader.new(move source)
        defer reader.close_quiet()
        loop {
            let chunk = reader.fill_buf() ?? return 1
            if chunk.len() == 0 { break }
            std.sys.Stdio.write_out(chunk) ?? return 1
            reader.consume(chunk.len())
        }
        0
    }
}
```

## Read and seek

Open a file with `Reader.open(path)?` or transfer an `io.Reader` to
`Reader.new`. `fill_buf`, `buffer`, `peek`, `consume` and `read_bytes`
work like the plain reader. Views expire at the next mutating call.
Lookahead can span multiple blocks. `close_quiet` consumes the handle.

Each member must have the BGZF flags and one `BC` subfield. Additional
well-framed extra subfields are allowed. The reader checks block lengths,
the compressed payload, uncompressed size and CRC-32 before exposing any
bytes from a block. It skips empty members and reads through physical EOF.
A markerless stream of complete blocks is readable. After reading to EOF,
`has_eof_marker()` tells you whether the last member was the canonical
28-byte marker. Ordinary gzip files can be decoded with `deflate`.

Save `r.tell()` before reading a record. Restore that position in a file
with `r.seek(saved)?`. A virtual offset combines a 48-bit file address and
a 16-bit uncompressed byte position. Use `virtual_offset`, `block_address`
and `block_offset` to convert. Arithmetic on packed offsets cannot measure
a record's length across blocks.

Use `r.buffer_before(end)` when processing records up to an exclusive
virtual offset. It returns the current buffer only when all its bytes
precede `end`. An empty result can indicate a block that straddles the
boundary. Read one record and compare `tell()` with `end` again.
This method performs no I/O.

For random access by uncompressed byte position, open a
[bgzip `.gzi` index](https://www.htslib.org/doc/bgzip.html) with
`let index = bgzf.Gzi.open(path)?` and call `r.seek(index.locate(pos)?)?`.
The first block starts at zero. `parse_gzi` checks the offset pairs and
`locate` searches them in logarithmic time. The file and index must match.
Reading the selected byte also checks the decoded block and detects EOF.

To build an index as a side effect of a sequential read, call
`r.start_index()?` before any input. Read through physical EOF and use
`let index = r.take_index()?` and `index.encode(mut out)` to append
its binary representation to a `std.bytes.Bytes` buffer. Seeking is
unavailable while collecting offsets.

## Plain or compressed input

Use `Input.open(path)?` or `Input.new(move reader)?` when a stream may
be plain or BGZF. Both inspect the gzip signature without consuming
the first record. Use `peek`, `buffer`, `consume`, `read_bytes` or
the `io.BufRead` interface. Close with `close_quiet()`. Use `Reader`
for virtual offsets and indexes. Ordinary gzip has no BGZF block size
and fails validation.

## Write

- `Writer.create(path, level)?` creates or truncates a file.
  `Writer.new(move output, level)?` accepts any `io.Writer`, including
  `Writer.atomic` or stdout. Use levels 0 through 9.
- `Writer.parallel(move output, level, workers)?` uses up to the requested
  number of compression workers. Zero selects the task pool width. Provide
  `std.tasks.PoolTasks` at the application entry point. The package and
  dependency manifests declare `.Fs`, `.Stdio` and `.Scheduler`.
- `write(bytes)?` accepts any length. Each block holds at most 65,280 bytes.
  Incompressible input fits using stored DEFLATE blocks. Each worker retains
  buffers and its own compression state, with at most one queued block per
  worker. The parent writes compressed blocks in input order.
- `reserve_record(n)?` keeps the next `n` bytes together when `n <= PAYLOAD`.
  Call `tell()?` afterward to get a virtual address. This finishes queued
  blocks, so frequent position requests can reduce parallelism.
- `flush()?` seals a partial block. `close()?` finishes output and writes
  the EOF marker. Call `abort()` on write failure to discard staged files.

[Reader tests](reader_tests.blood) · [Writer tests](writer_tests.blood) · [Index tests](gzi_tests.blood)
