# intervals

Sort, merge and query half-open intervals. Assign each reference a numeric
ID and use the optional tag to look up an application record. The package
needs no I/O capabilities or other libraries.

```blood
namespace example

pub fn main() {
    let rows: Vec<intervals.Interval> = [
        intervals.Interval { sequence: 3, begin: 15, end: 30, tag: 2 },
        intervals.Interval { sequence: 3, begin: 10, end: 20, tag: 1 }
    ]
    let index = intervals.Index.build(move rows)
    let hits = index.find(3, 18, 25)
    let sum: u64 = 0
    while hits.next() is .Some(x) { sum += x.tag.to_u64() }
    assert sum == 3
}
```

All four fields are `u32`. `begin` is inclusive and `end` is exclusive.
`overlap(a, b)` tests whether two intervals on the same sequence share
a position. Touching spans can be merged but have no overlap. Inverted or
empty intervals contain no positions.

- `sort(mut slice)` orders records by sequence, begin, end, then tag.
  It preserves duplicate rows. If the input is already in order, the
  initial check returns without allocating.
- `coalesce(mut rows)` sorts a `Vec<Interval>`, drops empty rows and
  unions touching or overlapping intervals, keeping the first sorted tag.
- `Index.build(move rows)` consumes the vector and indexes all nonempty
  spans. `items()` borrows them in sorted order. Like the block lookup in
  [goose-bio](https://github.com/sstadick/goose-bio), a binary max tree
  skips whole groups even if one early interval extends over many later
  rows. Each leaf covers 32 records.
- `find(sequence, begin, end)` borrows the index. Call `next()` for matches
  in sorted order. A cursor uses constant space and no heap allocation.

- `Tree.build(move rows)` builds a balanced interval tree with one extra
  `u64` per retained interval. It stores the largest end under each
  midpoint in sorted order. Queries can skip subtrees inside a block.
- Both structures provide `visit(sequence, begin, end, hit)?` for sorted
  matches. A callback error ends the traversal. Use `coverage(sequence,
  begin, end)` to get a `Coverage` with the number of matches in `count`
  and the size of the clipped union in `bases`. Duplicate intervals
  increase the match count and contribute their shared positions once.

For example, with spans `[0,4)`, `[2,6)` and `[9,15)`, querying `[3,10)`
matches three intervals and covers four bases. The
[BED benchmark](../../bench/bedcov/main.blood) uses the same query
against both indexes.

## Repeated coverage queries

When only the number of matches and the size of their union matter,
build a `Profile` for each sequence. For example, on a single axis
the following three intervals include a duplicate.

```blood
let builder = intervals.ProfileBuilder.new()
builder.add(1, 5)?
builder.add(3, 9)?
builder.add(3, 9)?
let p = builder.build()
assert p.depth(4) == 3
let answer = p.coverage(2, 6)
assert answer.count == 3 && answer.bases == 4
```

The builder ignores empty or reversed spans and accepts up to
4,294,967,295 nonempty intervals per axis. It sorts starts and ends
independently. The profile retains the running number of starts, ends
and covered bases at each distinct coordinate. A small directory
narrows endpoint searches. Its size scales with the number of changes,
including for sparse intervals near the largest coordinate.

`coverage(begin, end)` subtracts the number of ends at or before `begin`
from the number of starts strictly before `end`. The query takes at most
two binary searches regardless of how many intervals overlap. To retrieve
the original records, use `Index` or `Tree`.

See the [profile checks](profile_tests.blood) for comparisons with the
block index on dense, sparse and duplicate inputs.

The [tests](interval_tests.blood) compare queries with a linear scan,
including long spans, tied coordinates, empty queries and multiple axes.
[Measurements](../../bench/README.md#intervals-and-sorting) include the
cost of building the index separately from querying it.
