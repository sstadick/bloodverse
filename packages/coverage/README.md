# coverage

Count overlapping half-open intervals on a numeric axis. The counter
stores depth differences at endpoints and visits maximal equal-depth
runs, including uncovered positions. It depends only on
[`bitvec`](../bitvec/README.md).

[API reference](https://sstadick.github.io/bloodverse/api.html#coverage) · [Manifest](package.blood) · [Download workspace](https://sstadick.github.io/bloodverse/downloads/coverage.zip)

```blood
namespace example

pub fn main() {
    let c = coverage.Counter.new(12)
    c.add(1, 8)
    c.add(3, 10)
    let total: u64 = 0
    let runs: u64 = 0
    c.runs() { begin, end, depth =>
        total += (end - begin).to_u64() * depth
        runs += 1
    }
    assert total == 14 && runs == 5
    c.reset(3)
    c.runs() { a, b, d => assert a == 0 && b == 3 && d == 0 }
}
```

- `Counter.new(length)` creates a zero-based axis with a `u32` length.
- `add(begin, end)` accepts intervals in any order. Both bounds must be
  at most `len()` and `begin <= end`. Empty spans have no effect.
- `runs` visits positive-length runs in ascending order. Counts must fit
  in an `i64`. The callback sees a nonnegative `u64`. A failed callback
  stops traversal without changing the counts.
- `reset(length)` reuses buffers across calls. Keep one counter per
  worker. The counter retains peak capacity in each layout until dropped.

## Memory usage

For axes up to 1,048,576 positions, memory grows with the length of the
axis. A million positions use about 1.93 MiB for differences and flags.
Large changes at a single endpoint can require additional storage. The
depth returned to the callback retains its full range.

For longer axes, the counter allocates pages of 8,192 positions only
where endpoints occur. A long interval can span many empty pages at
no additional cost beyond the page directory. The directory uses about
four bytes per 8,192 positions.

The [tests](counter_tests.blood) compare with a dense model and check
allocation-free reuse on a billion positions.
