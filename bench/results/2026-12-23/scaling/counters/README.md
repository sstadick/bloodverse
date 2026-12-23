# Counting interval endpoints

This experiment isolates the effect of the number writer and coverage
layout on `only-depth`. Each of six builds processed the same
[chromosome 20](../README.md) BAM with `-t 32 -c 1000000` and wrote a
regular file on tmpfs. All 30 outputs matched the expected SHA-256.
The table gives medians of five interleaved runs on a Ryzen 9 3950X.
Most jobs here cover one million positions.

| Build | Output formatting | Endpoint differences and tracking |
| --- | --- | --- |
| Blood | Earlier writer | 64-bit with one `std.BitSet` flag per position |
| format | New writer | Same as Blood |
| mask16 | New writer | 16-bit with one `std.BitSet` flag per 16 positions |
| bit16 | New writer | 16-bit with one `bitvec` flag per 16 positions |
| direct16 | New writer | 16-bit with a full vector scan |
| compact16 | New writer | 16-bit with one `std.BitSet` flag per position |

The new writer uses [decimal digit pairs](../../../../../packages/bstr/decimal.blood)
and [short final fields](../../../../../packages/tsv/writer.blood). The 16-bit
versions store signed changes at the start and end of each interval. A
separate table holds values outside the compact range. The running depth
stays 64-bit.

Output formatting alone took the median from 0.763 to 0.739 s.
The `bit16` build used 204 MiB at 0.678 s. The time differences
among the grouped and full-scan counters were small compared to the spread
of the five runs. A full scan was slower on sparse regions in the
library benchmark. The grouped index can skip untouched positions.

## Elapsed seconds

| Command | Threads | Blood | format | mask16 | direct16 | compact16 | bit16 |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| [only-depth](only.json) | 32 | 0.763 | 0.739 | 0.680 | 0.679 | 0.695 | **0.678** |

## Peak memory in MiB

Median peak RSS of the process. The output file is separate.

| Command | Threads | Blood | format | mask16 | direct16 | compact16 | bit16 |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| [only-depth](only.json) | 32 | 378.5 | 378.0 | **203.2** | 203.8 | 207.0 | 204.2 |

## CPU seconds

Median user plus system time summed across all threads.

| Command | Threads | Blood | format | mask16 | direct16 | compact16 | bit16 |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| [only-depth](only.json) | 32 | 8.78 | 8.56 | 7.62 | 7.72 | 7.70 | **7.60** |

The [coverage benchmark](../../README.md#counting-endpoints) includes sparse and dense inputs. These variants are development builds. The [JSON](only.json) identifies each executable by digest.

## Choosing a group size

A [second experiment](flags.json) compared the grouped bitmap with byte
flags. Setting a flag stores a byte directly. A SIMD comparison finds
up to 32 active groups at once. The four candidates use the new writer
and 16-bit differences. The machine, data, thread budget, temporary files
and verification method are the same as above. Each row uses five fresh runs.

| Build | Change | Wall s | Range s | CPU s | Peak MiB |
| --- | --- | ---: | ---: | ---: | ---: |
| `Blood` | Earlier writer and 64-bit differences | 0.745 | 0.727–0.775 | 8.75 | 379.0 |
| `flags16` | Byte flag per 16 positions | 0.679 | 0.671–0.691 | 7.56 | 204.0 |
| `flags32` | Byte flag per 32 positions | 0.681 | 0.647–0.688 | 7.53 | 203.5 |
| `flags64` | Byte flag per 64 positions | **0.677** | 0.643–0.689 | 7.57 | 203.3 |
| `bitmap` | One bit per 16 positions | 0.693 | 0.681–0.701 | 7.55 | 204.5 |

The ranges overlap. The [current counter](../../../../../packages/coverage/counter.blood)
uses a byte per 64 positions. This keeps the memory savings of the grouped
bitmap and reduces the cost of updating many nearby endpoints in the
[clustered workload](../../README.md#counting-endpoints). The strongest
bitmap result was on very sparse data.
