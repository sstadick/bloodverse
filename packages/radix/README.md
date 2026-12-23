# radix

Stable, ascending integer-key sorting with reusable scratch space.
The package has no runtime dependencies beyond Blood.

```blood
namespace example

pub fn main() {
    let items = [5u64, 512, 7, 256]
    let scratch = radix.Scratch.new()
    scratch.sort_by(mut items, { x => x & 255 })
    assert items[0] == 512 && items[1] == 256
    assert items[2] == 5 && items[3] == 7
}
```

`sort_by(mut values, key)` creates temporary scratch. Reuse a
`Scratch.new()` across calls to retain capacity. Both take a mutable
slice and a pure function returning `u64`. The key can be evaluated
multiple times. Equal keys keep their input order.

Small inputs use `insertion_sort`. Larger unsorted inputs use two
buffers of 16-byte key and index pairs. The sort skips constant bytes,
scatters from the least significant varying byte upwards, then permutes
the original values in place. Only the final permutation moves payloads.
Already sorted input uses no scratch.

See the [comparison with Blood's key sort](../../bench/README.md#intervals-and-sorting).
On the measured 32-bit coordinate workloads Blood's built-in sort won.
For repeated calls the [tests](sort_tests.blood) check allocation-free
scratch reuse, stable duplicates, owning strings and the full key width.
