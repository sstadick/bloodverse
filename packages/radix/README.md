# radix

Stable, ascending integer-key sorting with reusable scratch space.
The package has no runtime dependencies beyond Blood.

[API reference](https://sstadick.github.io/bloodverse/api.html#radix) · [Manifest](package.blood) · [Download workspace](https://sstadick.github.io/bloodverse/downloads/radix.zip)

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

Already sorted input uses no scratch. When sorting repeated batches,
keep the scratch object alive between calls. It retains capacity for
two buffers of key and index pairs. Each pair uses 16 bytes.

The [tests](sort_tests.blood) check allocation-free scratch reuse, stable
duplicates, owning strings and the full key width.
