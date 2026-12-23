# coverage

Count overlapping half-open intervals on a numeric axis. The counter
stores depth differences at endpoints and visits maximal equal-depth
runs, including uncovered positions. It depends only on
[`bitvec`](../bitvec/README.md).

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

For up to 1,048,576 positions the first nonempty span allocates a flat
array of signed 16-bit differences. A byte marks each group of
64 positions. A SIMD comparison finds up to 32 marked groups at a time.
Within a group, four vector loads locate nonzero differences. Both arrays
are padded with zeroes. Reset clears only those
groups when fewer than one in five were marked.

Only endpoint differences use the smaller representation. The running
depth remains a signed 64-bit count. When a change leaves the range
−32,767 through 32,767, the slot holds a marker and an auxiliary map
tracks the full signed difference until reset. It can still cancel to
zero. A million positions use about 1.93 MiB for the array and flags,
plus any map entries. See the [comparison of six layouts and writers](../../bench/results/2026-12-23/scaling/counters/README.md).

For longer axes the counter uses pages of 8,192 differences, each with a
`bitvec` bitmap. Only pages containing endpoints are needed, even for a span
crossing millions of positions. The page directory takes about 4 bytes
per 8,192 positions. The [benchmark guide](../../bench/README.md#interval-coverage)
explains how to compare workloads.

The [tests](counter_tests.blood) compare with a dense model and check
allocation-free reuse on a billion positions. [Comparisons](../../bench/coverage/main.blood)
time reset, counting and traversal together. For millions of short,
densely packed intervals a flat array can be faster. The paged layout
keeps sparse workloads small and avoids a full scan of the axis.
