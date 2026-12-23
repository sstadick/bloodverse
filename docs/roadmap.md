# Road to Perbase

[`merge-adjacent`, `only-depth` and `base-depth`](../bins/perbase/README.md)
connect the libraries to the three Perbase workflows.
The [Goose port](https://github.com/sstadick/goose-perbase) and
[Rust Perbase](https://github.com/sstadick/perbase) are reference programs
for compatibility and performance.

## Where to find the sibling libraries

The directory layout follows [Gooseverse](https://github.com/sstadick/gooseverse)
and [Mojoverse](https://github.com/sstadick/mojoverse). Packages under
`packages/` each own a manifest, tests, guide and license. Executables
live under `bins/`. A single Blood workspace and lockfile build this
checkout. Like [Jaiverse](https://github.com/sstadick/jaiverse), the two
lowest layers support arbitrary byte strings and stand alone with
[small examples](../README.md#use-a-library).

| Sibling area | Bloodverse entry points | Compatibility boundary |
| --- | --- | --- |
| Goose, Mojo and Jai `bstr` | [bstr](../packages/bstr/README.md) | The [API check](../tests/api.py) compares exported names against Goose and Mojo, plus functions and cursor methods against Jai. The [Rust oracle](../tests/differential.py) checks behavior separately. |
| Buffered I/O | [io](../packages/io/README.md), [tsv](../packages/tsv/README.md) | Borrowed reads, seeking, delimited input and staged file output |
| Goose `opts` and Mojo `mojopt` | [opts](../packages/opts/README.md) | The CLI owns its help text and validation. |
| Goose `bio` and Mojo `bio`, `lapper` and `radix-sort` | [intervals](../packages/intervals/README.md), [radix](../packages/radix/README.md), [fastx](../packages/fastx/README.md), [faidx](../packages/faidx/README.md) | Numeric interval axes keep file names and application payloads outside the index. |
| Packed flags | [bitvec](../packages/bitvec/README.md), [coverage](../packages/coverage/README.md) | Worker-local mutation, borrowed iteration and equal-depth runs |
| DEFLATE and BGZF | [deflate](../packages/deflate/README.md), [bgzf](../packages/bgzf/README.md) | The codec uses Blood compression kernels. BGZF adds parallel output and virtual offsets. |
| Seqair | [seqair](../packages/seqair/README.md), [cram](../packages/cram/README.md), [alignments](../packages/alignments/README.md), [pileup](../packages/pileup/README.md) | Read and write SAM, BAM and CRAM 3. Build CRAI and query slices. The CRAM writer uses reference-free slices with raw or gzip blocks. |
| Perbase | [blood-perbase](../bins/perbase/README.md) | Three commands with indexed input for depth and plain or BGZF streams for merging |
| Documentation and SIMD | [Documentation builder](build.py), [byte scans](../packages/bstr/byte_scan.blood) | Blood provides declaration extraction and vector types. The site and optimized kernels use those facilities directly. |

See the [benchmark guide](../bench/README.md) for the standard library,
other Blood implementations and sibling comparisons. Each library can
evolve independently while the end-to-end tests check command output.

## Current dependencies

```text
bstr ──▶ io ──────────▶ tsv, fastx
  └───────────────────▶ tsv
         io ──────────▶ bgzf
deflate ──────────────▶ bgzf
bstr, io and bgzf ────▶ seqair, faidx
seqair ───────────────▶ pileup
seqair, faidx, bgzf, bstr, io, deflate and cramcodecs ──▶ cram
seqair, cram, cramcodecs, bgzf, bstr and io ──▶ alignments
cramcodecs ──▶ cramextras (optional system decoders)

intervals, bstr, io and bgzf ──▶ regions
bitvec ───────────────▶ coverage
```

An arrow points from a library to a user of that library. `bstr` and
`deflate` can each be copied alone. [`bitvec`](../packages/bitvec/README.md)
is also independent. Its ordered traversal lets the
[coverage counter](../packages/coverage/README.md) visit changed pages. `tsv` uses `io.BufRead` with an inline
refill callback, so applications can use a compressed source without
adding a codec dependency to the parser.

[`intervals`](../packages/intervals/README.md) orders targets and merges
overlaps. Use the block index or the implicit
tree to enumerate matches. A cumulative profile answers counts and union
lengths without visiting each matching interval. The general
[`radix`](../packages/radix/README.md) package supports repeated sorts
with retained buffers. Both packages can be used independently.

[`seqair`](../packages/seqair/README.md) reads and writes SAM and BAM,
borrows packed sequences and CIGAR operations, and builds and queries BAI and CSI.
[Randomized checks](../tests/hts.py) compare the stream and shuffled
queries with pysam.

[`fastx`](../packages/fastx/README.md) streams FASTA and FASTQ and builds
reference indexes. [`faidx`](../packages/faidx/README.md) retrieves indexed sequence and quality
slices with the same [BGZF reader](../packages/bgzf/README.md).

[`regions`](../packages/regions/README.md) selects BED, VCF and BCF intervals.
[`opts`](../packages/opts/README.md) handles flags and values for each
command. [Coverage checks](../tests/only.py) compare flag filters, mate
blocks, repeated targets, output order and errors to independent expectations.

[`pileup`](../packages/pileup/README.md) groups alignment events by
position, with a separate streaming counter for calls that do not need
read names. [Mate and base-count tests](../tests/base.py) include
batch boundaries, quality filters, depth caps and reference selection.

[`cram`](../packages/cram/README.md) writes reference-free CRAM 3,
reads reference-free and reference-based files and builds and queries CRAI, with
[`cramcodecs`](../packages/cramcodecs/README.md) for entropy decoding.
Perbase opts into [`cramextras`](../packages/cramextras/README.md) for
files with bzip2 or XZ streams.
[`alignments`](../packages/alignments/README.md) supplies one indexed reader to
both depth commands. [Cross-reader tests](../tests/cram.py) cover external,
embedded and reference-free slices, lossy names, mates and corrupted blocks.
[Writer tests](../tests/cram_output.py) check records, indexes and both
depth commands against the original BAM.

## Next milestones

| Area | Reusable work | Evidence before moving on |
| --- | --- | --- |
| Byte search | Improve short misses and UTF-8 transforms | Check short hits, long scans, boundary cases and the sibling comparisons. |
| File formats | Broaden codec compatibility and measure reference-free indexing | Check record identity and indexed query results with an independent reader. |
| Performance | Reduce the single-core cost of compressed input and TSV formatting | Use the [BAM stages](../bench/README.md#bam-decoding-and-counting) to separate parsing from counting. Compare complete output digests and peak memory. |

Gooseverse also includes documentation tooling, SIMD helpers and graphics. Blood already offers documentation commands and SIMD
types. Extract reusable vector utilities as multiple consumers
emerge. Graphics can develop independently of the Perbase sequence.

For each milestone, compare throughput, memory and output against the
reference programs. Keep the independent libraries useful outside this CLI.
