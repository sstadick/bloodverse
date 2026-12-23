# bstr

Search, split and transform arbitrary bytes, including embedded NULs, partial
scalars and invalid UTF-8. The package has no external dependencies and asks
for no host capabilities. It works directly on Blood's `[u8]`. Strings,
fixed arrays, `Vec<u8>` and `std.bytes.Bytes` can all be passed as inputs.

[API reference](https://sstadick.github.io/bloodverse/api.html#bstr) · [Manifest](package.blood) · [Download workspace](https://sstadick.github.io/bloodverse/downloads/bstr.zip)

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

## Reuse and allocation

For one search, call `find` or `rfind`. If the pattern stays fixed across
records, prepare a finder once and keep the pattern alive.

```blood
let error = bstr.finder("ERROR")
let records = bstr.lines("INFO ready\nERROR retry\n")
while records.next() is .Some(line) {
    if error.find(line) == 0 { assert bstr.ends_with_str(line, "retry") }
}
```

Use the borrowed slices from cursors while the input is live. For owned
output, reuse a `std.bytes.Bytes` buffer across calls to the `_into`
functions. Clear it before each call when you want to replace its contents.
The buffer can allocate when an append exceeds its capacity.

See [NOTICE](NOTICE) and [LICENSE](LICENSE) for attribution.
