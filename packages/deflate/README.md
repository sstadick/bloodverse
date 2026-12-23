# deflate

Whole-buffer DEFLATE, zlib and gzip compression in Blood. This package
uses Blood's compression and checksum kernels, with reusable scratch space,
a stored fallback, an encoded size bound and strict raw-stream consumption
checks. No external dependencies.

[API reference](https://sstadick.github.io/bloodverse/api.html#deflate) · [Manifest](package.blood) · [Download workspace](https://sstadick.github.io/bloodverse/downloads/deflate.zip)

```blood
namespace example

pub fn main() -> u8 {
    let encoder = deflate.Compressor.new(2) ?? return 1
    let decoder = deflate.Decompressor.new()
    let compressed: Vec<u8> = []
    let data: Vec<u8> = []
    let size = encoder.compress(.Raw, "bytes", mut compressed)
    assert size <= deflate.bound(.Raw, 5)
    let wrote = decoder.decompress(.Raw, compressed, 5, mut data) ?? return 1
    assert wrote == 5 && std.bytes.eq(data, "bytes")
    0
}
```

- Choose `.Raw`, `.Zlib` or `.Gzip` on each call. Level `0` stores the
  original data. Levels `1` through `9` compress. Other levels are errors.
- Both operations append to `Vec<u8>` and return the number of bytes
  added. Call `clear()` to reuse an allocation. `bound(format, size)`
  includes framing. Its result must fit in a `u64`.
- The decompression limit applies to newly appended bytes. Zero permits
  only an empty result. On error the previous contents survive. Raw
  DEFLATE and zlib expect one complete stream with no trailing bytes.
  Gzip accepts concatenated members.
- If you know the decoded size of a raw or zlib stream, pass it as the
  optional last argument to `decompress`. This allocation hint is bounded
  by the output limit. It never disables length checks. BGZF supplies the
  expected size from its trailer, then checks the actual count and CRC.
- `crc32(previous, bytes)` starts at zero. `adler32(previous, bytes)`
  starts at one. Supply the previous return value to update a checksum.
- Each compressor or decompressor has independent mutable state. Use one
  per worker. For seekable block streams see [`bgzf`](https://sstadick.github.io/bloodverse/packages/bgzf/index.html).

Run `blood test --release packages/deflate` for the codec tests.
