# Perbase on HG00157 chromosome 20 at 32 threads

| Workload | Blood | Mojo | Goose G3 | Rust + HTSlib† | Rust + Pasta† | Rust + Seqair† |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| `base-depth` | **2.94 s** | 4.40 s | 4.76 s | 5.55 s | 4.87 s | 5.24 s |
| `base-depth --mate-fix` | **2.99 s** | 4.82 s | 5.22 s | 17.98 s | 8.48 s | 5.81 s |
| `only-depth` | **0.59 s** | 0.94 s | 1.06 s | 1.04 s | 1.21 s | 1.02 s |
| `only-depth --mate-fix` | **0.69 s** | 0.98 s | 1.09 s | 1.08 s | 1.25 s | 1.04 s |

Times are median elapsed seconds after one warmup and five measured
runs on a Ryzen 9 3950X, CPUs 0–31. All commands used `-t 32 -c 1000000`
on the same indexed 852,385,270-byte chromosome 20 BAM with the original
whole-genome header. Each run wrote a complete uncompressed TSV to a
regular file. File close was timed. No run requested `fsync`.

Blood is a new measurement using the
[Mojo project’s benchmark driver](https://github.com/sstadick/mojoverse/blob/099b3927dfe32bb4d652ad0520476269f980c20c/bins/mojo-perbase/bench/run.py)
and the fresh Blood 0.0.19 build. All 24 Blood files matched the
corresponding historical TSV length and SHA-256. The
[Mojo and Goose G3 results](https://github.com/sstadick/mojoverse/blob/099b3927dfe32bb4d652ad0520476269f980c20c/bins/mojo-perbase/results/selected-benchmarks.json)
are the original five-run medians.

† The three Rust columns are from the separate November 16 sparse
traversal comparison, `sparse-four-backend-depth-benchmarks.json`.
All three used the same optimized Rust binary with different backends.
Blood ran separately from both November comparisons.

[Table as PNG](table.png) · [CSV](table.csv) · [Blood timings and output checksums](blood.json)
· [Input guide](../../../fixtures.md)

## Repeat just the Blood column

Use the [original input](../../../fixtures.md) and the Mojo checkout
with the driver linked above. Choose a new output directory on ext4.

```sh
make build-fresh
taskset -c 0-31 python3 ../mojo-projects/mojoverse/bins/mojo-perbase/bench/run.py \
    target/hg00157/chr20.bam --program blood=target/blood-perbase-fresh \
    --runs 5 --warmups 1 --workloads base base-mates depth depth-mates \
    --output target/chr20-blood
```
