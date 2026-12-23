# File output on NVMe

The [November comparison](../../../2026-11-26/README.md) timed regular
TSV files on NVMe. These new runs use the same storage type, five commands,
input digest and expected output lengths and hashes. Each executable ran
three times per command on an ext4 file system on local NVMe. The [eight
builds on tmpfs](../full/README.md) include the same Blood and Goose
executables. The archived Goose compiler builds differ from this nightly
Goose Perbase.

All runs use `-t 32 -c 1000000` with all 32 logical CPUs available.
The [driver](../../../../scaling.py) times a whole process through closing
its output file. The kernel can buffer writes. No run forces a sync or
drops caches. Checking the TSV file is outside the timer.

## Effect of the output file system

Median seconds for the same binaries in two separate experiments.

| Command | Blood tmpfs | Blood NVMe | Goose tmpfs | Goose NVMe |
| --- | ---: | ---: | ---: | ---: |
| `only-depth` | 0.676 | 0.743 | 1.064 | 1.080 |
| `only-depth -x` | 0.660 | 0.716 | 1.046 | 1.050 |
| `only-depth -m` | 0.705 | 0.769 | 1.088 | 1.085 |
| `base-depth` | 2.256 | 3.043 | 4.470 | 4.896 |
| `base-depth -m` | 2.725 | 3.237 | 4.951 | 5.425 |

## Elapsed seconds

| Command | Threads | Blood | Goose |
| --- | ---: | ---: | ---: |
| [only-depth](only.json) | 32 | **0.743** | 1.080 |
| [only-depth -x](fast.json) | 32 | **0.716** | 1.050 |
| [only-depth -m](pairs.json) | 32 | **0.769** | 1.085 |
| [base-depth](base.json) | 32 | **3.043** | 4.896 |
| [base-depth -m](mates.json) | 32 | **3.237** | 5.425 |

## Peak memory in MiB

Median peak RSS of the process. The output file is separate.

| Command | Threads | Blood | Goose |
| --- | ---: | ---: | ---: |
| [only-depth](only.json) | 32 | **204.2** | 327.0 |
| [only-depth -x](fast.json) | 32 | **204.8** | 326.8 |
| [only-depth -m](pairs.json) | 32 | **270.8** | 379.5 |
| [base-depth](base.json) | 32 | **442.2** | 5041.5 |
| [base-depth -m](mates.json) | 32 | **693.2** | 5391.2 |

## CPU seconds

Median user plus system time summed across all threads.

| Command | Threads | Blood | Goose |
| --- | ---: | ---: | ---: |
| [only-depth](only.json) | 32 | **7.43** | 8.70 |
| [only-depth -x](fast.json) | 32 | **7.07** | 8.52 |
| [only-depth -m](pairs.json) | 32 | **7.88** | 9.13 |
| [base-depth](base.json) | 32 | **14.34** | 53.76 |
| [base-depth -m](mates.json) | 32 | **20.95** | 60.77 |

## Reproduction

Pick a directory on local NVMe with room for a full uncompressed output
file. Set `NVME_TMP` to that directory and provide the indexed chromosome
20 BAM from the [scaling comparison](../README.md).

```sh
python3 bench/replay.py bench/results/2026-12-23/scaling/nvme/*.json \
  --data chr20.bam --program Goose=/path/to/goose-perbase \
  --scratch "$NVME_TMP" --out target/repeated-nvme
```
