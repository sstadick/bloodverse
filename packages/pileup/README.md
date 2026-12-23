# pileup

Visit columns of a coordinate-sorted series of alignments. The store
takes [`seqair.Record`](../seqair/README.md) values and retains the
names, CIGAR operations, packed sequences and raw qualities it needs.
Auxiliary tags stay with the original reader.

This example takes a BAM on standard input, keeps mapped records from
the first reference and prints the number of covered positions.

```blood
namespace example

pub fn main() -> u8 {
    provide { std.sys.Host } {
        let source = bgzf.Reader.new(io.Reader.stdin())
        let r = seqair.Reader.new(move source) ?? return 1
        defer r.close_quiet()
        let s = pileup.Store.new(64000000)
        while (r.next() ?? return 1) is .Some(record) {
            if record.tid == 0 { let _ = s.push(record) ?? return 1 }
        }
        let scratch = pileup.Scratch.new()
        let positions: u64 = 0
        s.columns(0, std.u32.MAX, mut scratch) { pos, entries =>
            assert entries.len() != 0
            positions += 1
        }
        std.sys.Stdio.write_out("$positions\n") ?? return 1
        0
    }
}
```

## Store and traverse

- `Store.new(max_bytes)` limits logical record payload. Count one byte
  per name character, four per CIGAR operation and two per query base
  including its quality. The packed representation uses less space for
  sequence. Account separately for metadata, scratch and spare capacity.
  Set the optional second argument to `false` to omit qualities. Entries
  then report 255 for every base and the logical payload limit is unchanged.
- `push(record)?` returns false for unmapped or unplaced records. It
  rejects a change of reference, decreasing start or payload overflow.
  Zero-span alignments can participate in read admission but contribute
  no columns. Read IDs are insertion indices. `clear()` invalidates IDs
  and retains the allocated buffers for the next region.
- `columns(begin, end, mut scratch, visit)` visits covered positions in
  a zero-based, half-open interval. Each column borrows entries in input
  order until the callback returns. A visitor can propagate failures.
  Supply the same scratch buffer for successive regions.
- Use `s.read(e.read.to_u64())` for the source flags and mapping quality.
  Bases use the stored orientation. The original BAM quality of 255
  denotes missing quality. `qpos` counts query positions from zero or
  is -1 for a deletion, reference skip or absent sequence.
- An insertion after a position has positive `indel`. A following
  deletion has negative `indel`. Padding between insertions is skipped.
  `Op.Deletion` and `Op.RefSkip` describe the current position separately.

## Streaming counts

Use `pileup.Counter` when the caller only needs position totals. It
retains pending pages and alignment ends instead of the full set of
names and sequences. A long deletion, skip or failed record needs
updates only at its two endpoints. The callback receives position and
`Summary` in increasing order, with no calls for uncovered positions.

```blood
let c = pileup.Counter.new(100000, std.u32.MAX)
c.reset(begin, end)
while reader.next_in(mut cursor)? is .Some(rec) {
    let passed = rec.mapq >= 20
    let _ = c.push(rec, passed, 15, { pos, row => emit(pos, row.depth()) })?
}
c.finish() { pos, row => emit(pos, row.depth()) }
```

The second threshold above is the minimum base quality. Input ambiguity
codes and low-quality bases count as N. The constructor sets the depth
limit and the same logical payload cap as `Store`. Reset the counter
between regions and after an error. The [comparison tests](counter_tests.blood)
check the streaming totals against column traversal. See
[Perbase's counting loop](../../bins/perbase/stream.blood) for an application.

## Summing selected reads

Use `store.summaries(begin, end, min_quality, mut counter, select, visit)?`
to count a loaded range without building lists for each position.
`select(index)` runs once per admitted overlapping read and returns a
`Selection`. The default includes the entire read. Set `passed` to false
to record failures, or set `mask_begin` and `mask_end` to exclude a
half-open interval from its contribution. For example, mask just the
overlap on the losing read in a pair and set `resolved` if the winner
passed. `visit(position, summary)` still receives the raw number of
admitted reads at the position, including the masked ones.

The counter reuses its pages across calls. Admission comes from the store.
Use [column traversal](columns.blood) when the winner can change from
one position to the next. [Tests](selection_tests.blood) compare the
masked sums with explicit per-position choices.

## Bounded batches

`Batches.new(limit, max_bytes, target)` accepts the same region-wide
limits as `Counter`. An optional fourth argument controls whether the
store retains qualities. It defaults to `true`. `target` sets the desired amount of new payload
before a callback. Each callback receives a store and a disjoint
half-open range to process. Read IDs are local to this call. Reads still
active at the next start are retained in input order. The next batch
waits for at least as much new data as was retained, so densely
overlapping reads do not force a full copy on each new start.

Call `reset(begin, end)`, then `push(record, visit)?` on each alignment,
and `finish(visit)?` for the last range. See
[the bounded-memory tests](batches_tests.blood) for a comparison to
a single store, including records crossing several boundaries.

## Optional depth limit

By default all retained records participate. Call `s.admit(limit)` after
loading a region to apply the same read admission rule as Perbase.
An alignment ending at the current start still occupies a slot. The first
read at a new start can bypass the limit, except at the initial cursor
on reference zero at position zero. Consequently a column may contain
more entries than the limit. Applying a larger limit again can restore
previously excluded reads. See [the boundary tests](pileup_tests.blood)
and [the independent column checks](../../tests/base.py).

### Tracking active ends

A read can occupy a slot until the next start exceeds its end. For
sorted input the number of saved ends, including expired ones, is an
upper bound on occupancy. If that number is below the limit, a new read
will fit and we can defer removing expired ends.

The [admission code](admit.blood) starts with room for the smaller of
4,096 ends and the requested limit. When it reaches that threshold,
it removes all expired ends in one pass. If more than half remain it
can double the threshold up to the smaller of 65,536 and the limit.
When it cannot grow and more than three quarters remain, it moves the
active ends into a min-heap for the rest of the region. Keeping the
heap on dense regions avoids scanning the same long-lived spans for
every read. A heap may hold more entries than the nominal limit because
the first read at a new position can bypass the limit.

The [tests](admit_tests.blood) cover repeated compactions, equal starts
and ends, a switch with 65,536 active reads and reset after a dense
region. The [benchmark](../../bench/README.md#pileup-depth-limits)
compares every admission against an eager `std.BinaryHeap` on the same
sorted input.
