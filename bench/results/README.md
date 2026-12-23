# Benchmark results

Local measurements on a Ryzen 9 3950X with Linux and Blood 0.0.19.
Lower times and smaller peak memory figures are better. Performance depends
on the data, processor, build options and thread count.

See [Blood, Mojo, Goose G3 and three Rust backends](2026-12-23/chr20/README.md)
for the four 32-thread depth comparisons on chromosome 20.

Start with the [Perbase time tables](2026-12-23/scaling/overview.md)
for commands grouped by input, with one column per build. The [wide
CSV](2026-12-23/scaling/wall.csv) has the same rows with times in seconds to nine
decimal places.

## Reports and raw samples

- [Eight builds on chromosome 20 at 1, 8, 16 and 32 CPUs](2026-12-23/scaling/current/README.md)
- [Blood and Zig on the whole HG00157 genome](2026-12-23/scaling/updated/README.md) · [Earlier run with Goose G3](2026-12-23/scaling/genome/README.md)
- [Blood and Zig on the 10 Mb BAM, CRAM and dense window](2026-12-23/scaling/short/README.md)
- [Blood and Zig on chromosome 20 with matched CPU limits](2026-12-23/scaling/matched/README.md) · [Before byte interning and decimal pairs](2026-12-23/scaling/rivals/README.md)
- [Perbase at 1, 8, 16 and 32 threads on HG00157 chromosome 20](2026-12-23/scaling/README.md) · [CSV](2026-12-23/scaling/summary.csv)
- [Whole-process CPU limits of 1, 16 and 32, including helper threads](2026-12-23/scaling/pinned/README.md)
- [Eight builds on the five chromosome 20 workloads at 32 threads](2026-12-23/scaling/full/README.md)
- [The earlier BAM and TSV cases, including the November table](2026-12-23/scaling/ports/README.md)
- [External-reference CRAM compared with Zig, Goose, Rust and C](2026-12-23/scaling/cram/README.md)
- [The chromosome 1 interval that exceeded the original Goose size limit](2026-12-23/scaling/region/README.md)
- [Replaying Goose and Rust workloads on CPUs 0–7](2026-12-23/scaling/goose/README.md)
- [Reference-free CRAM on the same 10 Mb interval as the BAM](2026-12-23/scaling/free/README.md)
- [Writing the chromosome 20 output to NVMe and tmpfs](2026-12-23/scaling/nvme/README.md)
- [String comparison and row copying on the 20.7-million-row TSV](2026-12-23/scaling/copy/README.md)
- [Fresh builds, native CPU selection and link-time optimization](2026-12-23/scaling/compiler/README.md)
- [Counter storage and formatting at 32 threads](2026-12-23/scaling/counters/README.md)
- [Decimal parsing and the 20.7-million-row merge](2026-12-23/scaling/parsing/README.md)
- [BGZF merge time and size at levels 0 through 9](2026-12-23/scaling/levels/README.md)
- [Byte strings, saved Blood builds and TSV merging, 23 December](2026-12-23/bstr/README.md)
- [BAM processing stages and libdeflate comparison](2026-12-23/README.md#bam-processing-stages)
- [CRAM writer throughput, memory and size](2026-12-23/README.md#reference-free-cram-output)
- [Perbase depth and interval coverage, 23 December](2026-12-23/README.md)
- [Bit vectors, intervals and the 22 December baseline](2026-12-22/README.md)
- [Why the November winner changed across Zig builds](2026-11-26/zig/README.md)
- [Archived Goose compiler comparisons for Perbase and byte search](2026-11-26/README.md)
- [Recreating the original chromosome 20 inputs](../fixtures.md)
- [Reproduction commands and workload definitions](../README.md)
- [Comparing a new build with the saved results](../README.md#compare-two-builds)

Run `make docs-site` in the repository root and open
`target/docs/bench/results/index.html` to explore individual cases offline.
From a report use **Explore** to open its interactive tables. Sort by the
ratio to another implementation or select a thread count. Select
**Time ranges overlap** to check close comparisons. **Link to view**
retains these choices and **Save CSV** exports the rows on screen.
