# bstr

Search, split and transform arbitrary bytes, including embedded NULs, partial
scalars and invalid UTF-8. The package has no external dependencies and asks
for no host capabilities. It works directly on Blood's `[u8]`. Strings,
fixed arrays, `Vec<u8>` and `std.bytes.Bytes` can all be passed as inputs.

```blood
namespace example

pub fn main() {
    let data = b"id\t42\r\nbad\t\xff\n"
    let records = bstr.lines(data)
    while records.next() is .Some(line) {
        let .Some(pair) = bstr.split_once_str(line, "\t") else { continue }
        let (key, value) = pair
        if bstr.equal(key, "id") {
            assert (bstr.parse_u64(value) ?? 0) == 42
        } else {
            assert bstr.to_str_lossy(value) == "�"
        }
    }
}
```

[Use this package](../../README.md#use-a-library) · [Runnable example](../../examples/bytes/main.blood)
· [Test and benchmark](../../bench/README.md)

## Choosing an operation

| Task | Functions |
| --- | --- |
| Compare and search | `equal`, `starts_with_str`, `ends_with_str`, `contains_str`, `find`, `rfind` |
| Reuse a pattern | `let f = bstr.finder(p)` then `f.find(s)`, or `finder_reverse(p)` then `f.rfind(s)` |
| Search for a byte | `find_byte(s, b)`, `rfind_byte(s, b)`, `memchr(b, s)`, `memrchr(b, s)` |
| Search sets | `memchr2`, `memchr3`, `memrchr2`, `memrchr3`, `find_byteset`, `find_not_byteset` and their `rfind` forms |
| Find text in bytes | `find_char` and `rfind_char` match a scalar's literal UTF-8 encoding |
| Visit offsets | `find_iter` and `rfind_iter` |
| Split | `split_str`, `splitn_str`, `split_once_str` and their `rsplit` forms |
| Read records | `lines`, `lines_with_terminator`, `lines_by_byte` |
| Read a number | `parse_u64` accepts ASCII decimal digits with an optional leading plus and checks overflow |
| Write a number | `push_u64(mut buffer, value)` appends unsigned decimal digits to `std.bytes.Bytes` |
| Write coordinate pairs | [`push_pair` and `DecimalCursor`](#write-coordinate-pairs) append two decimal fields with one separator |
| Reuse names | [`Interner`](#intern-byte-strings) assigns stable integer IDs to distinct byte strings |
| Whitespace | `is_whitespace`, `fields`, `trim`, `trim_start`, `trim_end` and predicate variants ending in `_with` |
| Decode | `decode_utf8`, `decode_last_utf8`, their `_lossy` forms, `chars`, `char_indices`, `utf8_chunks` |
| Validate or repair | `is_ascii`, `find_non_ascii_byte`, `is_utf8`, `validate_utf8`, `to_str_lossy`, `to_str_lossy_into` |
| Edit bytes | `replace`, `replacen`, `replace_into`, `replacen_into`, `repeatn`, `reverse_bytes`, `reverse_chars` |
| ASCII case | `to_ascii_lowercase`, `to_ascii_uppercase`, `make_ascii_lowercase`, `make_ascii_uppercase` |
| Printable bytes | `escape_bytes`, `unescape_bytes`, `escape_bytes_into`, `unescape_bytes_into` |

Run `blood map --sig --docs packages/bstr` from the workspace root to see
the current signatures. `blood show bstr.find` displays the implementation.

### Intern byte strings

When names repeat across records, `bstr.Interner` assigns a compact
`u32` ID to each distinct value. It copies a new key into a shared
buffer once. Repeated keys reuse the ID. The equality check compares
all bytes after hashing. No UTF-8 validation is required.

```blood
let names = bstr.Interner.new()
let id = names.intern(b"read\x00a")?
assert names.intern(b"read\x00a")? == id
assert bstr.equal(names.get(id), b"read\x00a")
assert names.lookup("missing") is .None
names.clear()
```

IDs start at zero. `get(id)` borrows a value until the next mutation.
All IDs remain valid as the table grows. `clear()` releases them
together and retains the allocation. A new distinct key after
`u32.MAX` keys fails with `std.Overflow`. See the [tests](interner_tests.blood)
for empty keys, binary data, collisions, growth and reuse.

### Write coordinate pairs

`push_pair(mut out, a, separator, b)` appends two unsigned decimal
fields with any single byte between them. It works with every pair
of `u64` values, including equal or decreasing values. When writing
many adjacent positions, keep a `DecimalCursor` to reuse the digits
of one field in the next.

```blood
let out = std.bytes.Bytes.new()
let cursor = bstr.DecimalCursor.new()
for pos in 9999998..10000002 {
    cursor.adjacent(mut out, pos, '\t')
    out.push_byte('\n')
}
```

`adjacent` writes `pos` and `pos + 1`. The caller must supply a
position below `u64.MAX`. For intervals of varying lengths, use
`cursor.pair(mut out, start, separator, end)`. The cursor can reuse
packed digits when an interval starts at the previous endpoint.
Both methods accept skipped positions,
backwards jumps and a different destination buffer on each call.
[Formatting tests](decimal_pair_tests.blood) exercise carries and
arbitrary separators.

## Offsets, ownership and edge cases

- Searches return an `i64` byte offset, or `-1`. Match cursors yield
  `Option<u64>`. Substring matches consumed by a cursor never overlap.
  `find("ababa", "aba")` returns 0 and `rfind` returns 2.
- Empty patterns match every byte boundary, even within a UTF-8 scalar.
  `split_str("a", "")` produces `""`, `"a"`, `""`. `splitn_str(s, p, n)`
  limits the number of pieces. `replacen(s, p, to, n)` limits replacements.
- Cursors and finders borrow the input and pattern. Keep both live and
  unchanged. Finish using the slice from `next()` before advancing again.
  `.Some(empty)` is a field, `.None` is exhaustion. `split_once_str` returns
  `.Some((before, after))` or `.None`. Reverse splitting yields the right
  piece first, except `rsplit_once_str` keeps the pair in input order.
- Lines remove LF or CRLF. A trailing LF adds no extra line. A bare CR,
  including one at EOF, stays in the data. `lines_by_byte` uses a scalar
  loop with the same semantics.
- `fields` skips empty pieces and recognizes Unicode White_Space.
  `fields_with(s, predicate) { field => ... }` accepts a predicate on `u32`.
  For manual consumption use `cursor.next_with(predicate)`.
- `decode_utf8` returns `(scalar, width, valid)`. `validate_utf8` returns
  `(valid_prefix_length, error_length)`. Zero means valid, -1 means an
  incomplete suffix, and 1 through 3 give the malformed length. Lossy
  operations substitute U+FFFD once per maximal malformed subpart.
  `reverse_chars` preserves bytes within each subpart or scalar. There is
  no grapheme segmentation or Unicode case mapping.
- `escape_bytes` and `to_str_lossy` produce owned `str`. Escaping preserves
  all bytes on round-trip through `unescape_bytes`. It uses `\0`, `\t`,
  `\r`, `\n`, `\\` and uppercase `\xHH`. Unknown escapes stay literal.
  Owned byte transforms produce `std.bytes.Bytes`. `_into` appends to a
  separate buffer. `make_ascii_*` and `reverse_*` require writable slices.

## Performance

A byte scan uses word probes for short inputs and bounded SIMD loads on longer
ones. For widths from 16 through 31, two 16-byte loads cover the slice.
A single mask includes a bit at the slice length to mark a miss. Line cursors, whitespace fields and forward single-byte splits
retain a 64-bit delimiter mask across calls. Field scans check possible
Unicode whitespace lead bytes with the scalar decoder.

Equality checks length first. It uses `std.bytes.eq` for up to 64 bytes.
For longer inputs it checks the first and last 32 bytes before comparing
up to four vectors at a time. The final comparison may overlap bytes
already checked. A difference near either end of a large slice can
therefore skip the scan through the middle.

Substring search checks nearby matches before ranking probe bytes.
It checks the first possible alignment in the search direction before
setting up a vector scan. The one-byte loops sit outside the main
substring path. For patterns of two through four bytes, SIMD compares
all bytes at once. Longer
patterns use two probes, verify surviving candidates in order, and switch
to Two-Way search if false matches get too frequent. A missing byte in a
compact alphabet filter can rule out an entire window on long patterns.
The final SIMD load may overlap positions already known to have missed.
Every load stays inside the supplied slice.

Short sets use direct comparisons, word probes or a pair of 16-byte SIMD
loads. Large sets use a pair of SIMD lookup
tables or Blood's nibble tables on eligible forward scans. The decimal
parser handles one- and two-digit values directly. A full eight-byte field
fits in one word. Other widths use groups of four digits and a bytewise
finish that also locates malformed input. The decimal writer uses a
table of digit pairs for up to 16 digits. For wider values, Blood’s
`Bytes.push_u64` won the [width comparison](../../bench/README.md#blood-versus-the-standard-library)
against the all-width pair implementation on the test machine.

On longer inputs, single-byte substitution and ASCII case conversion write
directly into spare capacity. For a one-byte pattern and a short replacement
of a different width, counting matches first sizes the output. Sparse matches
use bulk copies. Dense matches use bounded vector copies for short runs.
Escaping validates long inputs before skipping non-ASCII text in bulk.
Lossy repair tracks bytes with the high bit set in 32-byte windows, then
decodes each candidate in order. An incomplete sequence at the end of a
window can continue into the next one.

See the [benchmarks](../../bench/README.md) for workloads and comparisons.

The test suite enforces zero heap allocations and zero implicit buffer copies
in a loop combining lines, UTF-8 checks, prepared search, splitting and trimming.
Owned results and growing a user buffer naturally allocate.

See [NOTICE](NOTICE) and [LICENSE](LICENSE) for attribution.
