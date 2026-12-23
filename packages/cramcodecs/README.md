# cramcodecs

Decode entropy-coded [CRAM blocks](https://samtools.github.io/hts-specs/CRAMcodecs.pdf)
in Blood. The package has no I/O capability or third-party runtime dependency.
Give each worker one decoder and reuse its output buffer. The example
uses a verbatim block inside an rANS Nx16 frame.

[API reference](https://sstadick.github.io/bloodverse/api.html#cramcodecs) · [Manifest](package.blood) · [Download workspace](https://sstadick.github.io/bloodverse/downloads/cramcodecs.zip)

```blood
namespace example

pub fn main() -> u8 {
    let decoder = cramcodecs.Decoder.new(1024)
    let out: Vec<u8> = []
    decoder.decode(5, b"\x20\x04ACGT", 4, mut out) ?? return 1
    assert std.bytes.eq(out, b"ACGT")
    0
}
```

The caller supplies the method, compressed bytes and expected decoded size
from the surrounding block. A successful call replaces the output with that
many bytes. A failed call clears it. Reuse the same instance across methods.

| Method | Decoder |
| ---: | --- |
| 4 | rANS 4×8, orders zero and one |
| 5 | rANS Nx16, four or 32 lanes, with packing, runs and stripes |
| 6 | Adaptive arithmetic coding, including runs, packing and stripes |
| 7 | FQZComp quality scores |
| 8 | Tokenized read names |

The size limit applies to individual decoded buffers. Models, tables and
scratch space consume additional memory. The enclosing [CRAM reader](https://sstadick.github.io/bloodverse/packages/cram/index.html)
verifies CRCs and handles raw and gzip blocks.

`Decoder.decode` uses `Builtin`. It returns `Error.Unsupported` for bzip2
(method 2), XZ (method 3) or bzip2 nested in an arithmetic stream. Use
`Decoder.decode_with` with an `External` service to support those encodings.
The [system provider](https://sstadick.github.io/bloodverse/packages/cramextras/index.html) is optional.

[Block tests](decode_tests.blood) · [Name decoding tests](names_tests.blood)
