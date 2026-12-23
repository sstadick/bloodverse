# bitvec

A packed flag array with a logical length independent of which bits are set.
Use a vector for membership tests, to mark changed positions or to
visit a sparse selection in ascending order.

[API reference](https://sstadick.github.io/bloodverse/api.html#bitvec) · [Manifest](package.blood) · [Download workspace](https://sstadick.github.io/bloodverse/downloads/bitvec.zip)

```blood
namespace example

pub fn main() {
    let bits = bitvec.BitVec.new(130)
    bits.set_range(63, 129, true)
    assert bits.count_ones() == 66 && !bits.test(129)
    assert bits.any_set(64, 128)
    assert bits.set(64, false)
    let hits: u64 = 0
    bits.ones() { pos =>
        assert pos >= 63 && pos < 129 && pos != 64
        hits += 1
    }
    assert hits == 65
}
```

## Operations

| Operation | Meaning |
| --- | --- |
| `BitVec.new(n)` | Allocate `n` clear bits. |
| `v.len()` | Logical length in bits. |
| `v.words()` | Borrow packed `u64` words. Index zero is the low bit of the first word. |
| `v.reset(n)` | Clear the vector, keep capacity and set its length. |
| `v.resize(n, value)` | Keep the prefix. Give newly exposed bits the supplied value. |
| `v.test(i)` | Read one bit. |
| `v.set(i, value)` | Assign a bit and return the previous value. |
| `v.set_range(begin, end, value)` | Assign a half-open range. |
| `v.any_set(begin, end)` | Check the same half-open range for any set bit. |
| `v.count_ones()` | Count set bits using word population counts. |
| `v.ones() { i => ... }` | Visit set indices in ascending order, without allocating a result. |

Indices require `i < v.len()`. Ranges require `begin <= end <= v.len()`.
Empty ranges are valid. A vector uses one word per 64 logical bits, rounded
up. The final word's unused bits stay zero after shrinking or regrowing.
Mutations are local to one writer. Share a read-only view or give each
worker its own vector.

The [tests](bitvec_tests.blood) compare the vector with a byte per flag.
They cover word boundaries, early termination and allocation-free reuse.
