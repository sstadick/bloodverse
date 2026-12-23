# Goose compiler measurements from 26 November

See also [Zigverse build history](zig/README.md) for the 10 Mb BAM,
CRAM, dense mate workloads and TSV comparisons on the same date.

The Gooseverse compiler study ran on a Ryzen 9 3950X. The
[environment record](environment.json) identifies the two Goose compiler
builds, packages, executables and chromosome 20 input. These are the
original Goose measurements. For a current comparison including Blood,
see [thread scaling](../2026-12-23/scaling/README.md) and [Rebar](../2026-12-23/bstr/README.md#real-text-and-repeated-searches).

## Perbase

The [raw runs](perbase.csv) use HG00157 chromosome 20, 32 threads,
one-million-base chunks and regular TSV files on NVMe. Each compiler ran
one warmup and six timed rounds per workload. The [summary](perbase-summary.csv)
reports median seconds excluding warmup. The last column shows the change
in time relative to the earlier build.

| Command | Goose 4602c98 | Goose 1838de4 | Change |
| --- | ---: | ---: | ---: |
| `only-depth` | 1.068 | 1.073 | +0.44% |
| `only-depth -x` | 1.033 | 1.040 | +0.68% |
| `only-depth -m` | 1.085 | 1.090 | +0.43% |
| `base-depth` | 4.792 | 4.938 | +3.03% |
| `base-depth -m` | 5.303 | 5.520 | +4.08% |

All 70 outputs, including warmups, match the lengths and SHA-256 values
of the corresponding Bloodverse workloads. The pairs vary from run to
run. For example, individual `base-depth -m` changes range from −4.08%
to +13.79%.

## Byte strings

The four rounds used Rebar on CPU 4. The [case summary](bstr-case-summary.csv)
contains the median for each of 189 operations on 96 fixtures. The
geometric mean time for 1838de4 was 1.0081× that for 4602c98.
The runs below use the same operation names, fixture names, model and
haystack lengths as the new comparison. Each study has its own set of
executable hashes, compiler options and CPU affinity.

| Compiler | First | Second | Third | Fourth |
| --- | --- | --- | --- | --- |
| 4602c98 | [1](bstr-1-previous.csv) | [2](bstr-2-previous.csv) | [3](bstr-3-previous.csv) | [4](bstr-4-previous.csv) |
| 1838de4 | [1](bstr-1-latest.csv) | [2](bstr-2-latest.csv) | [3](bstr-3-latest.csv) | [4](bstr-4-latest.csv) |

Run `python3 bench/goose_archive.py` at the repository root to verify the
archived medians and the matching workloads. The [checker](../../goose_archive.py)
compares the BAM digest and all TSV outputs. For Rebar it checks the
fixture metadata and both sets of compiler results.
