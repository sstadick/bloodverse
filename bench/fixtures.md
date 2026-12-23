# Recreating the Perbase inputs

The [thread tables](results/2026-12-23/scaling/README.md) use the same
HG00157 alignment as the [Goose benchmarks](https://github.com/sstadick/goose-perbase/blob/e84cc768234f3332237c609fe934178eaf46ebb6/bench/README.md).
The [paper's data script](https://github.com/sstadick/perbase/blob/c761eb9b4ce53eb6e7110dcb882ee5627b97b0c6/paper/fetch_data.sh)
identifies the CRAM, GRCh38 reference and conversion to BAM. This
repository contains benchmark results and synthetic tests. Use your local
indexed BAM to regenerate the inputs. The tools here read local files only.

## Start with HG00157.final.bam

Use the 36,861,040,449-byte BAM and its adjacent BAI. See the
[region report](results/2026-12-23/scaling/region/base.json) for their
hashes. The original BAM header records samtools 1.22.1. Both samtools
version and conversion arguments can change the binary result.

The [preparation script](fixtures.py) needs [pysam 0.24.1](../tests/requirements.txt)
and the optimized Blood executable. Run the following commands at the
repository root. Use a new destination with at least 2 GiB free.

```sh
make build
python3 -m venv target/fixtures-env
target/fixtures-env/bin/python -m pip install -r tests/requirements.txt
target/fixtures-env/bin/python bench/fixtures.py HG00157.final.bam target/hg00157
```

Both subsets use indexed fetch, keeping records that overlap the specified
half-open range, including reads that extend beyond its boundaries. All
3,366 entries in the original sequence dictionary remain in the header.
This follows [the Goose extraction script](https://github.com/sstadick/goose-perbase/blob/e84cc768234f3332237c609fe934178eaf46ebb6/bench/subset.py).

| File | Construction | Expected size in bytes |
| --- | --- | ---: |
| `chr20.bam` and its BAI | `chr20:[0,64444167)`, 15,914,230 alignments | 852,385,270 |
| `window.bam` and its BAI | `chr20:[10000000,20000000)`, 2,241,960 alignments | 109,209,558 |
| `depth.tsv` | `only-depth chr20.bam -t 8 -c 1000000`, 20,675,663 data rows | 551,523,443 |
| `first-1m.tsv` | Header and the first million data rows of `depth.tsv` | 24,350,837 |
| `region.bed` | One interval for the [large region check](results/2026-12-23/scaling/region/README.md) on the whole BAM | 25 |

BAM sizes exclude the indexes. The script prints byte lengths and SHA-256
digests for all seven files and checks them against the saved reports.
If the full chromosome BAM matches, a different depth TSV fails preparation.

## Repeat the comparison

The [replay driver](replay.py) uses the saved flag sets and output hashes.
The following example repeats the main chromosome 20 runs with the current
Blood build. Add `--program Name=PATH` for each other executable.

```sh
runs=bench/results/2026-12-23/scaling
data=target/hg00157
python3 bench/replay.py "$runs"/*.json \
  --data "$data/chr20.bam" --data "$data/depth.tsv" \
  --out target/chr20-repeat --scratch /dev/shm
python3 bench/thread_tables.py target/chr20-repeat/*.json
```

For the [full genome](results/2026-12-23/scaling/updated/README.md) use
the original BAM and BAI directly. The benchmark first verifies each
program's full output with SHA-256. It then times separate passes with
standard output sent to the null device.

For a shorter trial, pass only `"$runs/only.json"` and `--samples 1` to
the replay driver. To measure the single chromosome 1 interval, use
`"$runs/region/base.json"` with `--data HG00157.final.bam` and
`--data "$data/region.bed"`.

If re-encoding or header changes produce different file hashes, start a
[new measurement](perbase.md#perbase-thread-scaling). To test the same
logical records, ask the driver to require the original output digest,
for example the `only-depth` checksum for the full chromosome.

```sh
python3 bench/scaling.py --command only-depth --input target/hg00157/chr20.bam \
  --expected 825dd615bcba2d4e841e46e775a7b4a9ab75d146ddfb15f8b10a1956e5d20012 \
  --threads 1 16 32 --scratch /dev/shm --save target/chr20-local.json
```

## Other inputs

- The [CRAM workloads](results/2026-12-23/scaling/cram/README.md) use
  the 10 Mb window encoded as CRAM 3.1 and a plain indexed FASTA
  containing chromosome 20. A [second set](results/2026-12-23/scaling/free/README.md)
  stores bases within each file. CRAM file identifiers and reference paths
  can vary across machines. Use the original files for exact replay.
- The [high-depth window](results/2026-12-23/scaling/ports/README.md)
  covers `chr1:[155850000,155950000)` from a separate local alignment
  with 195 reference sequences. That source is outside this repository.
  Subsetting HG00157 at these coordinates would produce a different workload.
- For fully generated inputs, use the [depth](perbase.md#perbase-depth)
  or [merge](perbase.md#perbase-merge-adjacent) benchmarks. They also
  check that the programs produce identical results.
