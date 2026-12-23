# Blood and Zig on chromosome 20 with matched CPU limits

[Earlier build](../rivals/README.md) · [Commands and implementations](../overview.md)

Blood and Zig ReleaseFast read the same [HG00157 chromosome 20 BAM](../../../../fixtures.md)
and the 20,675,663-row TSV from its `only-depth` output. Each cell
reports the median of three interleaved runs. The [driver](../../../../scaling.py)
timed startup, reading, computation and writing a complete regular file
to tmpfs. It then decompressed BGZF where applicable, checked the decoded
TSV length and SHA-256, and removed the file. All 174 outputs matched the
checksums used for the [original comparison](../README.md).

Both programs ran on the first N logical CPUs of a Ryzen 9 3950X with
16 cores and 32 hardware threads. The affinity mask covered the entire
process, including any helper threads. Both programs received `-t N`
for depth and `-T N` for BGZF compression during merge. Depth used
one-million-base chunks and merge used level 2 compression. Plain
merge is serial.

Blood used `make build-fresh` with Blood 0.0.19 and the default CPU
target. It has no profile data. Zig is the
[November ReleaseFast build](../../../2026-11-26/zig/README.md).
Each JSON file records both executable hashes, input hashes, CPU masks
and all raw timings. The [benchmark guide](../../../../README.md) explains
how to run these cases.

Ordinary `only-depth` wrote 551,523,443 bytes. The `-x` mode counts
reference skips differently and wrote 551,919,637 bytes. Outputs
match within each mode.

Blood had the lower median elapsed time in 29 of 29 settings. The observed
ranges were disjoint in all 29. Blood used less peak memory in 26 settings and
less total CPU time in 24. Three observations per program describe this
run on this machine. Differences may vary with the inputs or CPU.

On one CPU the median for `only-depth -n` fell from 5.951 s in the
[previous comparison](../rivals/README.md) to 5.478 s. The median for
`only-depth -m` fell from 4.737 s to 4.425 s. In the new measurements
Zig took 5.796 s and 4.707 s respectively.

The fastest `only-depth` run by median used 16 CPUs, taking 0.415 s
in Blood. The 32-CPU setting took 0.463 s on the same 16 physical
cores. At 32 CPUs `base-depth` used 450 MiB of peak memory in Blood
and 2,413 MiB in Zig.

## Elapsed seconds

| Command | Threads | Blood | Zig | Blood speedup vs 1 |
| --- | ---: | ---: | ---: | ---: |
| [only-depth](only.json) | 1 | **4.276** | 4.575 | 1.00× |
| [only-depth](only.json) | 8 | **0.676** | 0.973 | 6.32× |
| [only-depth](only.json) | 16 | **0.415** | 0.752 | 10.29× |
| [only-depth](only.json) | 32 | **0.463** | 0.727 | 9.24× |
| [only-depth -x](fast.json) | 1 | **4.276** | 4.536 | 1.00× |
| [only-depth -x](fast.json) | 8 | **0.675** | 0.955 | 6.33× |
| [only-depth -x](fast.json) | 16 | **0.406** | 0.737 | 10.54× |
| [only-depth -x](fast.json) | 32 | **0.459** | 0.731 | 9.31× |
| [only-depth -m](pairs.json) | 1 | **4.425** | 4.707 | 1.00× |
| [only-depth -m](pairs.json) | 8 | **0.910** | 1.036 | 4.86× |
| [only-depth -m](pairs.json) | 16 | **0.644** | 0.790 | 6.87× |
| [only-depth -m](pairs.json) | 32 | **0.632** | 0.738 | 7.01× |
| [only-depth -n](individual.json) | 1 | **5.478** | 5.796 | 1.00× |
| [only-depth -n](individual.json) | 8 | **1.000** | 1.475 | 5.48× |
| [only-depth -n](individual.json) | 16 | **1.006** | 1.456 | 5.44× |
| [only-depth -n](individual.json) | 32 | **1.104** | 1.326 | 4.96× |
| [base-depth](base.json) | 1 | **9.475** | 11.936 | 1.00× |
| [base-depth](base.json) | 8 | **2.273** | 2.503 | 4.17× |
| [base-depth](base.json) | 16 | **2.099** | 2.205 | 4.51× |
| [base-depth](base.json) | 32 | **2.118** | 2.578 | 4.47× |
| [base-depth -m](mates.json) | 1 | **10.902** | 16.861 | 1.00× |
| [base-depth -m](mates.json) | 8 | **2.416** | 3.373 | 4.51× |
| [base-depth -m](mates.json) | 16 | **2.209** | 3.082 | 4.94× |
| [base-depth -m](mates.json) | 32 | **2.165** | 3.195 | 5.04× |
| [merge-adjacent (BGZF)](merge.json) | 1 | **1.789** | 4.067 | 1.00× |
| [merge-adjacent (BGZF)](merge.json) | 8 | **1.088** | 2.916 | 1.64× |
| [merge-adjacent (BGZF)](merge.json) | 16 | **0.977** | 2.888 | 1.83× |
| [merge-adjacent (BGZF)](merge.json) | 32 | **0.928** | 2.699 | 1.93× |
| [merge-adjacent (plain)](serial.json) | 1 | **0.859** | 2.048 | 1.00× |

## Peak memory in MiB

Median peak RSS of the process. The output file is separate.

| Command | Threads | Blood | Zig |
| --- | ---: | ---: | ---: |
| [only-depth](only.json) | 1 | **7.5** | 10.5 |
| [only-depth](only.json) | 8 | **19.5** | 29.9 |
| [only-depth](only.json) | 16 | **37.0** | 57.9 |
| [only-depth](only.json) | 32 | **72.0** | 113.7 |
| [only-depth -x](fast.json) | 1 | **7.5** | 10.5 |
| [only-depth -x](fast.json) | 8 | **20.0** | 30.0 |
| [only-depth -x](fast.json) | 16 | **36.8** | 58.1 |
| [only-depth -x](fast.json) | 32 | **71.8** | 113.5 |
| [only-depth -m](pairs.json) | 1 | **10.2** | 18.1 |
| [only-depth -m](pairs.json) | 8 | **59.0** | 66.8 |
| [only-depth -m](pairs.json) | 16 | **120.8** | 132.8 |
| [only-depth -m](pairs.json) | 32 | **245.0** | 247.2 |
| [only-depth -n](individual.json) | 1 | **7.5** | 10.5 |
| [only-depth -n](individual.json) | 8 | 31.8 | **29.9** |
| [only-depth -n](individual.json) | 16 | 64.0 | **57.7** |
| [only-depth -n](individual.json) | 32 | 130.2 | **113.6** |
| [base-depth](base.json) | 1 | **5.8** | 44.8 |
| [base-depth](base.json) | 8 | **338.8** | 558.1 |
| [base-depth](base.json) | 16 | **405.5** | 1144.7 |
| [base-depth](base.json) | 32 | **450.0** | 2412.9 |
| [base-depth -m](mates.json) | 1 | **14.0** | 219.0 |
| [base-depth -m](mates.json) | 8 | **356.5** | 1048.0 |
| [base-depth -m](mates.json) | 16 | **630.2** | 2002.1 |
| [base-depth -m](mates.json) | 32 | **657.8** | 3931.3 |
| [merge-adjacent (BGZF)](merge.json) | 1 | **3.5** | 5.2 |
| [merge-adjacent (BGZF)](merge.json) | 8 | **6.0** | 9.2 |
| [merge-adjacent (BGZF)](merge.json) | 16 | **8.8** | 14.2 |
| [merge-adjacent (BGZF)](merge.json) | 32 | **13.2** | 23.5 |
| [merge-adjacent (plain)](serial.json) | 1 | **3.0** | 4.8 |

## CPU seconds

Median user plus system time summed across all threads.

| Command | Threads | Blood | Zig |
| --- | ---: | ---: | ---: |
| [only-depth](only.json) | 1 | **4.26** | 4.56 |
| [only-depth](only.json) | 8 | **4.75** | 5.13 |
| [only-depth](only.json) | 16 | **4.96** | 5.36 |
| [only-depth](only.json) | 32 | 6.51 | **6.20** |
| [only-depth -x](fast.json) | 1 | **4.26** | 4.52 |
| [only-depth -x](fast.json) | 8 | **4.75** | 5.06 |
| [only-depth -x](fast.json) | 16 | **4.95** | 5.35 |
| [only-depth -x](fast.json) | 32 | 6.55 | **6.12** |
| [only-depth -m](pairs.json) | 1 | **4.41** | 4.70 |
| [only-depth -m](pairs.json) | 8 | **4.94** | 5.28 |
| [only-depth -m](pairs.json) | 16 | **5.11** | 5.69 |
| [only-depth -m](pairs.json) | 32 | 6.80 | **6.71** |
| [only-depth -n](individual.json) | 1 | **5.47** | 5.78 |
| [only-depth -n](individual.json) | 8 | **6.12** | 6.29 |
| [only-depth -n](individual.json) | 16 | 7.15 | **7.00** |
| [only-depth -n](individual.json) | 32 | 9.83 | **7.30** |
| [base-depth](base.json) | 1 | **9.46** | 11.92 |
| [base-depth](base.json) | 8 | **10.69** | 13.58 |
| [base-depth](base.json) | 16 | **12.03** | 14.68 |
| [base-depth](base.json) | 32 | **12.09** | 20.74 |
| [base-depth -m](mates.json) | 1 | **10.89** | 16.85 |
| [base-depth -m](mates.json) | 8 | **12.22** | 19.53 |
| [base-depth -m](mates.json) | 16 | **13.05** | 23.11 |
| [base-depth -m](mates.json) | 32 | **13.59** | 33.14 |
| [merge-adjacent (BGZF)](merge.json) | 1 | **1.77** | 4.05 |
| [merge-adjacent (BGZF)](merge.json) | 8 | **3.00** | 6.77 |
| [merge-adjacent (BGZF)](merge.json) | 16 | **3.30** | 7.48 |
| [merge-adjacent (BGZF)](merge.json) | 32 | **4.35** | 10.04 |
| [merge-adjacent (plain)](serial.json) | 1 | **0.85** | 2.04 |

## Changes after the [earlier comparison](../rivals/README.md)

The two remaining slow cases were `only-depth -n` and `only-depth -m`
on a single CPU. They spend time in different parts of the command.

- For `-n`, [decimal formatting](../../../../../packages/bstr/README.md#write-coordinate-pairs)
  reuses the last endpoint as the next start when adjacent positions
  allow it. Reusing the reference name and tab avoids copying them
  separately for each row. Arbitrary intervals can also share a decimal
  prefix when both endpoints have the same leading digits.
- For `-m`, the [byte interner](../../../../../packages/bstr/README.md#intern-byte-strings)
  assigns consecutive IDs, copies a read name only on first insertion
  and compares the full byte string on hash collisions. Coverage can
  accumulate the first overlapping spans directly. A tie or a gap sends
  the spans through the existing sorted union. Single contiguous matches
  that need no mate correction go directly into the coverage counter.
- The [BAM and pileup optimizations](../rivals/README.md#what-changed)
  from the previous build are also present.

The [comparison tool](../../../../compare.py) can check the medians from
these samples or compare two Blood builds. A zero threshold is useful
during tuning. Recheck close cases across runs on the target machine.

```sh
d=bench/results/2026-12-23/scaling
python3 bench/compare.py "$d/matched" --against Zig --fail-above 0
python3 bench/compare.py "$d/rivals" "$d/matched"
```

## Repeating the comparison

Rebuild and prepare the [benchmark inputs](../../../../fixtures.md).
The [replay command](../../../../perbase.md#replay-a-saved-table)
validates the BAM, BAI, merge input, command options and output hashes.
Replace the executable paths with your local comparison builds, or
omit `--program` to measure only Blood.

```sh
make build-fresh
data=target/hg00157
python3 bench/replay.py bench/results/2026-12-23/scaling/matched/*.json \
  --data "$data/chr20.bam" --data "$data/depth.tsv" --scratch /dev/shm \
  --blood target/blood-perbase-fresh --program Zig=/path/to/zig-perbase \
  --out target/repeat-matched
python3 bench/thread_tables.py target/repeat-matched/*.json
```
