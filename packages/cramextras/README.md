# cramextras

Optional system decoders for bzip2 and XZ blocks inside CRAM. To keep
an application entirely in Blood, use [cramcodecs](../cramcodecs/README.md)
alone with `cramcodecs.Builtin`. Use this package when the input
contains blocks that require a system decoder.

Add `Dep { name: "cramcodecs" }` and
`Dep { name: "cramextras", allow_ffi: true }` to your package. Supply
the native entry point and the implementation together at the application
boundary.

[API reference](https://sstadick.github.io/bloodverse/api.html#cramextras) · [Manifest](package.blood) · [Download workspace](https://sstadick.github.io/bloodverse/downloads/cramextras.zip)

```blood
namespace example

pub fn main() -> u8 {
    provide { cramextras.Native, cramextras.System } {
        let decoder = cramcodecs.Decoder.new(1024)
        let out: Vec<u8> = []
        decoder.decode_with(5, b"\x20\x04ACGT", 4, mut out) ?? return 1
        assert std.bytes.eq(out, b"ACGT")
        0
    }
}
```

The [C adapter](legacy.c) looks up a library on first use of its method.
The example above only uses the built-in method 5 and loads neither.
The application needs no codec development headers. On Linux, method 2
and bzip2 streams within method 6 use `libbz2.so.1.0` or `libbz2.so.1`.
Method 3 uses `liblzma.so.5`. The loader also has paths for system libraries
on macOS. Linux is the tested platform.

The [bzip2](https://sourceware.org/bzip2/manual/manual.html)
and [XZ](https://tukaani.org/xz/liblzma-api/container_8h.html)
buffer decoders must write exactly the declared size. The XZ decoder
has a 256 MiB memory limit. A missing library or entry point reports
`cramcodecs.Error.Unsupported`. Initialization runs once per library per
process. Each worker owns its output and decoding state.
