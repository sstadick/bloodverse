# Benchmarks

Choose a workload to compare time, memory or output size on the same
inputs. The reports include hardware, build settings and raw samples.

## Packages

| Package | Measurements |
| --- | --- |
| [`bstr`](../../packages/bstr/README.md) | [Substring search, byte sets, real text and standard library comparisons](2026-12-23/bstr/README.md) |
| [`bitvec`](../../packages/bitvec/README.md) and [`intervals`](../../packages/intervals/README.md) | [Population counts, traversal, sorting and overlap queries](2026-12-22/README.md) |
| [`coverage`](../../packages/coverage/README.md) | [Counting interval endpoints](2026-12-23/README.md#counting-endpoints) |
| [`cram`](../../packages/cram/README.md) | [Writer speed, memory and size](2026-12-23/README.md#reference-free-cram-output) |
| [`seqair`](../../packages/seqair/README.md) | [BAM parsing and traversal](2026-12-23/README.md#bam-processing-stages) |

[Run the benchmarks](../README.md) to measure other inputs or compare a code change.

## Binaries

[`blood-perbase`](../../bins/perbase/README.md) ·
[Four depth workloads at 32 threads](2026-12-23/chr20/README.md) ·
[Times by command and thread count](2026-12-23/scaling/overview.md) ·
[CSV](2026-12-23/scaling/wall.csv) ·
[Reproduction guide](../perbase.md)

## Reports and raw samples

The [measurement archive](archive.md) includes the full tables and data.
Open the [interactive viewer](https://sstadick.github.io/bloodverse/bench/results/index.html#bstr)
or run `make docs-site` and open `target/docs/bench/results/index.html`
offline. **Link to view** preserves the selected filters. **Save CSV** exports
the rows on screen.
