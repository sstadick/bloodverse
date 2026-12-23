# Merge controls

Six builds processed the [20,675,663-row TSV](../README.md) from
chromosome 20 on the same Ryzen 9 3950X. Each entry is the median of
five interleaved measurements, with the whole process restricted to the
displayed number of logical CPUs. Plain output uses one CPU. BGZF uses
`-Z -L 2 -T N` and CPUs 0 through N−1. Times include opening and closing
a regular file on tmpfs. Every result decoded to the same 551,442,433
bytes. Decoding and verification were outside the timer.

| Build | Difference |
| --- | --- |
| Blood | Current optimized executable |
| Clean | Same source built in a fresh workspace |
| Bstr | Only the reference-name comparison in the merge loop changes from `std.bytes.eq` to `bstr.equal` |
| TwoWrites | Copy each unchanged row with a variable-length append and a second append for LF |
| Mapped | Use the column mapping from the header on every row |
| Earlier | [Readers build](../readers/README.md) before the TSV and equality changes |

The [control builder](../../../../controls/merge.py) changes just one
choice from Clean at a time. The compiler may also change inlining and
code layout. Earlier is a whole-build comparison.

Of the 20,675,663 input rows, 20,670,376 have a five-byte reference
name and 17,520,201 have an eight-digit position. For 20,673,545 rows,
the entire line including LF fits in 32 bytes. Only 3,105 rows combine
with the previous run. On this input, parsing and copying ordinary
records account for most of the iterations. See the
[generated merge cases](../../bstr/README.md) for longer equal-depth runs.

Each compressed file was exactly 126,570,418 bytes. The clean and
working builds used identical sources, compiler version and `--opt 3`
but produced different executables. They are listed separately to
expose the size of this effect.

The two short-name comparisons were within 1% at each budget. In
particular, the plain-TSV medians were 0.916 s for Clean and 0.918 s
for Bstr. The measured ranges overlap. TwoWrites took 0.896 s here,
while Mapped took 0.947 s. One compression worker exposed a larger
difference between the two builds of the original source, 1.829 s for
Blood and 2.017 s for Clean. These results do not establish a general
winner for short strings. Direct equality tests also cover longer
buffers and different mismatch locations.

## Elapsed seconds

| Command | Threads | Blood | Clean | Bstr | TwoWrites | Mapped | Earlier | Blood speedup vs 1 |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| [merge-adjacent (plain)](serial.json) | 1 | 0.909 | 0.916 | 0.918 | **0.896** | 0.947 | 1.035 | 1.00× |
| [merge-adjacent (BGZF)](merge.json) | 1 | **1.829** | 2.017 | 2.019 | 2.010 | 2.036 | 1.942 | 1.00× |
| [merge-adjacent (BGZF)](merge.json) | 16 | **1.007** | 1.028 | 1.035 | 1.015 | 1.062 | 1.127 | 1.82× |
| [merge-adjacent (BGZF)](merge.json) | 32 | **0.953** | 0.983 | 0.982 | 0.963 | 1.002 | 1.086 | 1.92× |

## Peak memory in MiB

Median peak RSS of the process. The output file is separate.

| Command | Threads | Blood | Clean | Bstr | TwoWrites | Mapped | Earlier |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| [merge-adjacent (plain)](serial.json) | 1 | 3.0 | 3.0 | 3.0 | 3.0 | **2.8** | **2.8** |
| [merge-adjacent (BGZF)](merge.json) | 1 | 3.5 | 3.5 | 3.5 | 3.5 | **3.2** | **3.2** |
| [merge-adjacent (BGZF)](merge.json) | 16 | 8.2 | 8.2 | 8.5 | **8.0** | **8.0** | **8.0** |
| [merge-adjacent (BGZF)](merge.json) | 32 | **13.0** | 13.2 | **13.0** | 13.2 | 13.2 | 13.2 |

## CPU seconds

Median user plus system time summed across all threads.

| Command | Threads | Blood | Clean | Bstr | TwoWrites | Mapped | Earlier |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| [merge-adjacent (plain)](serial.json) | 1 | 0.90 | 0.90 | 0.91 | **0.89** | 0.93 | 1.02 |
| [merge-adjacent (BGZF)](merge.json) | 1 | **1.82** | 2.01 | 2.01 | 2.00 | 2.03 | 1.94 |
| [merge-adjacent (BGZF)](merge.json) | 16 | **3.36** | 3.72 | 3.72 | 3.71 | 3.74 | 3.49 |
| [merge-adjacent (BGZF)](merge.json) | 32 | **4.36** | 4.69 | 4.67 | 4.68 | 4.68 | 4.51 |

## Repeat the experiment

Build the standard binary and the four isolated controls as described in
the [benchmark guide](../../../../perbase.md#merge-controls). Replaying the
files below preserves the CPU limits and expected output. The Earlier
binary is optional.

```sh
dir=bench/results/2026-12-23/scaling/copy
python3 bench/replay.py "$dir"/*.json --data depth.tsv --scratch /dev/shm \
  --program Clean=target/merge-control --program Bstr=target/merge-bstr \
  --program TwoWrites=target/merge-writes --program Mapped=target/merge-mapped \
  --out target/repeat-merge
```

To count the input shapes on this unquoted, LF-terminated TSV, run the
following command. It counts data rows, five-byte names, eight-digit
positions, short lines and merges, in that order.

```sh
LC_ALL=C awk -F '\t' '
  NR == 1 { next }
  {
    rows++
    names += (length($1) == 5)
    positions += (length($2) == 8)
    short_lines += (length($0) + 1 <= 32)
    if ($1 == prev && $4 == depth && $2 <= end) merged++
    prev = $1
    end = $3
    depth = $4
  }
  END { print rows, names, positions, short_lines, merged }
' depth.tsv
```
