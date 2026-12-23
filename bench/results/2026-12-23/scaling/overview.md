# Perbase elapsed time by input, command, threads and implementation

[Download the comparison CSV](wall.csv) · [CPU time, memory and ranges](summary.csv)
· [November comparison](ports/README.md#earlier-measurements-from-26-november)
· [How Zig caught up with Mojo and Goose](../../2026-11-26/zig/README.md)

Each number is the median wall time in seconds over three runs on a Ryzen
9 3950X. Bold indicates the lowest median in a row. Close differences
can be smaller than run-to-run variation. Open a command link for raw
samples or the method for the full experiment. Compare within a row.
The [16-CPU repeat](current/README.md#repeating-base-depth-at-16-cpus)
reports 12 further rounds for the one setting on the current
chromosome 20 build where Blood and Zig’s time ranges overlapped.
Empty CSV cells mean the build did not run in that comparison.
The CSV distinguishes requested threads from the number of logical
CPUs available to the entire process, including helper threads.

Depth uses `-t` and one-million-base chunks. Compressed merge uses
`-T` with level 2 BGZF. Plain merge is serial. The dense BAM uses a
single counting job and two compression workers. Whole-genome timings
include formatting, with stdout discarded after separate verification
runs. All other timings include writing regular files on tmpfs.

Zig is ReleaseFast. Zig Safe is ReleaseSafe. Goose and Rust are the
[November comparison builds](ports/README.md#executables). Goose G3
and Rust R7 are [tuned builds](README.md). Only R7 enables `--seqair`
for base counts. The Blood hash identifies the exact executable in
each series. The [compiler study](compiler/README.md) explains why
rebuilding can change timings even when the algorithm stays the same.

## Chromosome 20 and its TSV, current build

[Method and samples](current/README.md) · Blood `4d3d895897fa` · tmpfs output

| Command | Threads | Blood | Zig | Mojo | C | Goose | Rust | Goose G3 | Rust R7 |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| [only-depth](current/only.json) | 1 | **4.264** | 4.567 | 5.484 | 5.953 | 5.821 | 11.743 | 5.494 | 12.121 |
| [only-depth](current/only.json) | 8 | **0.674** | 0.981 | 1.236 | 1.385 | 1.356 | 5.201 | 1.307 | 7.253 |
| [only-depth](current/only.json) | 16 | **0.420** | 0.758 | 0.933 | 1.308 | 1.033 | 8.972 | 1.022 | 9.190 |
| [only-depth](current/only.json) | 32 | **0.457** | 0.730 | 0.868 | 1.251 | 1.077 | 10.075 | 1.054 | 10.252 |
| [only-depth -x](current/fast.json) | 1 | **4.326** | 4.568 | 5.457 | 5.949 | 5.633 | 10.443 | 5.451 | 10.818 |
| [only-depth -x](current/fast.json) | 8 | **0.670** | 0.991 | 1.223 | 1.356 | 1.299 | 8.118 | 1.277 | 8.729 |
| [only-depth -x](current/fast.json) | 16 | **0.415** | 0.736 | 0.926 | 1.311 | 1.016 | 9.125 | 1.010 | 9.216 |
| [only-depth -x](current/fast.json) | 32 | **0.455** | 0.726 | 0.865 | 1.248 | 1.025 | 10.455 | 1.044 | 10.223 |
| [only-depth -m](current/pairs.json) | 1 | **4.354** | 4.715 | 5.608 | 6.045 | 6.015 | 11.979 | 5.697 | 12.244 |
| [only-depth -m](current/pairs.json) | 8 | **0.894** | 1.047 | 1.282 | 1.384 | 1.407 | 7.495 | 1.359 | 8.094 |
| [only-depth -m](current/pairs.json) | 16 | **0.664** | 0.790 | 0.950 | 1.325 | 1.047 | 8.992 | 1.038 | 9.091 |
| [only-depth -m](current/pairs.json) | 32 | **0.628** | 0.735 | 0.913 | 1.244 | 1.085 | 10.275 | 1.073 | 10.106 |
| [only-depth -n](current/individual.json) | 1 | **5.402** | 5.823 | 7.021 | 8.655 | 7.385 | 19.354 | 7.043 | 19.874 |
| [only-depth -n](current/individual.json) | 8 | **1.002** | 1.499 | 1.830 | 3.268 | 1.887 | 24.712 | 1.894 | 24.733 |
| [only-depth -n](current/individual.json) | 16 | **1.002** | 1.446 | 1.722 | 3.271 | 1.803 | 25.224 | 1.840 | 25.455 |
| [only-depth -n](current/individual.json) | 32 | **1.101** | 1.327 | 1.705 | 3.321 | 1.902 | 27.426 | 1.936 | 26.822 |
| [base-depth](current/base.json) | 1 | **9.380** | 11.937 | 24.060 | 32.412 | 34.945 | 69.881 | 32.807 | 32.439 |
| [base-depth](current/base.json) | 8 | **2.301** | 2.477 | 5.090 | 6.482 | 6.937 | 31.473 | 6.645 | 6.754 |
| [base-depth](current/base.json) | 16 | **2.112** | 2.365 | 3.682 | 4.031 | 4.384 | 31.741 | 4.263 | 4.260 |
| [base-depth](current/base.json) | 32 | **2.200** | 2.652 | 3.889 | 4.077 | 4.472 | 28.166 | 4.381 | 4.394 |
| [base-depth -m](current/mates.json) | 1 | **10.596** | 16.735 | 28.963 | 36.134 | 38.441 | 401.216 | 37.002 | 36.455 |
| [base-depth -m](current/mates.json) | 8 | **2.417** | 3.404 | 6.255 | 7.522 | 7.723 | 85.034 | 7.542 | 7.618 |
| [base-depth -m](current/mates.json) | 16 | **2.214** | 3.080 | 4.247 | 4.707 | 4.876 | 51.092 | 4.799 | 4.807 |
| [base-depth -m](current/mates.json) | 32 | **2.195** | 3.145 | 4.410 | 4.571 | 4.817 | 48.604 | 4.841 | 4.909 |
| [merge-adjacent (BGZF)](current/merge.json) | 1 | **1.783** | 4.027 | 16.872 | 6.528 | 6.093 | 6.329 | 6.068 | 6.379 |
| [merge-adjacent (BGZF)](current/merge.json) | 8 | **1.073** | 2.897 | 15.009 | 4.629 | 4.165 | 4.362 | 4.081 | 4.427 |
| [merge-adjacent (BGZF)](current/merge.json) | 16 | **0.951** | 2.907 | 15.341 | 4.799 | 4.085 | 4.465 | 4.140 | 4.582 |
| [merge-adjacent (BGZF)](current/merge.json) | 32 | **0.920** | 2.718 | 15.283 | 5.225 | 4.093 | 4.476 | 4.073 | 4.517 |
| [merge-adjacent (plain)](current/serial.json) | 1 | **0.846** | 2.005 | 14.906 | 4.499 | 4.006 | 4.361 | 4.010 | 4.441 |

## Whole genome, Blood and Zig, null output

[Method and samples](updated/README.md) · Blood `4d3d895897fa` · null output

| Command | Threads | Blood | Zig |
| --- | ---: | ---: | ---: |
| [only-depth](updated/only.json) | 1 | **198.659** | 201.867 |
| [only-depth](updated/only.json) | 16 | **22.112** | 27.222 |
| [only-depth](updated/only.json) | 32 | **17.867** | 25.769 |
| [base-depth](updated/base.json) | 1 | **375.071** | 568.141 |
| [base-depth](updated/base.json) | 16 | **61.350** | 195.451 |
| [base-depth](updated/base.json) | 32 | **66.112** | 188.969 |

## 10 Mb BAM, Blood and Zig

[Method and samples](short/README.md) · Blood `4d3d895897fa` · tmpfs output

| Command | Threads | Blood | Zig |
| --- | ---: | ---: | ---: |
| [only-depth](short/bam-only.json) | 1 | **0.601** | 0.633 |
| [only-depth](short/bam-only.json) | 8 | **0.104** | 0.138 |
| [only-depth](short/bam-only.json) | 16 | **0.081** | 0.151 |
| [only-depth](short/bam-only.json) | 32 | **0.101** | 0.130 |
| [base-depth](short/bam-base.json) | 1 | **1.191** | 1.633 |
| [base-depth](short/bam-base.json) | 8 | **0.481** | 0.547 |
| [base-depth](short/bam-base.json) | 16 | **0.485** | 0.537 |
| [base-depth](short/bam-base.json) | 32 | **0.472** | 0.574 |

## 10 Mb CRAM with FASTA, Blood and Zig

[Method and samples](short/README.md) · Blood `4d3d895897fa` · tmpfs output

| Command | Threads | Blood | Zig |
| --- | ---: | ---: | ---: |
| [only-depth](short/cram-only.json) | 1 | **0.637** | 0.665 |
| [only-depth](short/cram-only.json) | 8 | **0.174** | 0.276 |
| [only-depth](short/cram-only.json) | 16 | **0.147** | 0.288 |
| [only-depth](short/cram-only.json) | 32 | **0.144** | 0.369 |
| [base-depth](short/cram-base.json) | 1 | **1.752** | 1.960 |
| [base-depth](short/cram-base.json) | 8 | **0.541** | 0.719 |
| [base-depth](short/cram-base.json) | 16 | **0.561** | 0.782 |
| [base-depth](short/cram-base.json) | 32 | **0.548** | 0.877 |

## Dense 100 kb BAM, Blood and Zig

[Method and samples](short/README.md) · Blood `4d3d895897fa` · tmpfs output

| Command | Threads | Blood | Zig |
| --- | ---: | ---: | ---: |
| [only-depth -m (BGZF)](short/spike-only.json) | 1 | **0.036** | 0.048 |
| [only-depth -m (BGZF)](short/spike-only.json) | 8 | **0.033** | 0.048 |
| [only-depth -m (BGZF)](short/spike-only.json) | 16 | **0.033** | 0.048 |
| [only-depth -m (BGZF)](short/spike-only.json) | 32 | **0.033** | 0.049 |
| [base-depth -m (BGZF)](short/spike-base.json) | 1 | **0.057** | 0.076 |
| [base-depth -m (BGZF)](short/spike-base.json) | 8 | **0.057** | 0.073 |
| [base-depth -m (BGZF)](short/spike-base.json) | 16 | **0.058** | 0.072 |
| [base-depth -m (BGZF)](short/spike-base.json) | 32 | **0.057** | 0.074 |

## Chromosome 20 and its TSV, matched CPU limits

[Method and samples](matched/README.md) · Blood `8c3619df1111` · tmpfs output

| Command | Threads | Blood | Zig |
| --- | ---: | ---: | ---: |
| [only-depth](matched/only.json) | 1 | **4.276** | 4.575 |
| [only-depth](matched/only.json) | 8 | **0.676** | 0.973 |
| [only-depth](matched/only.json) | 16 | **0.415** | 0.752 |
| [only-depth](matched/only.json) | 32 | **0.463** | 0.727 |
| [only-depth -x](matched/fast.json) | 1 | **4.276** | 4.536 |
| [only-depth -x](matched/fast.json) | 8 | **0.675** | 0.955 |
| [only-depth -x](matched/fast.json) | 16 | **0.406** | 0.737 |
| [only-depth -x](matched/fast.json) | 32 | **0.459** | 0.731 |
| [only-depth -m](matched/pairs.json) | 1 | **4.425** | 4.707 |
| [only-depth -m](matched/pairs.json) | 8 | **0.910** | 1.036 |
| [only-depth -m](matched/pairs.json) | 16 | **0.644** | 0.790 |
| [only-depth -m](matched/pairs.json) | 32 | **0.632** | 0.738 |
| [only-depth -n](matched/individual.json) | 1 | **5.478** | 5.796 |
| [only-depth -n](matched/individual.json) | 8 | **1.000** | 1.475 |
| [only-depth -n](matched/individual.json) | 16 | **1.006** | 1.456 |
| [only-depth -n](matched/individual.json) | 32 | **1.104** | 1.326 |
| [base-depth](matched/base.json) | 1 | **9.475** | 11.936 |
| [base-depth](matched/base.json) | 8 | **2.273** | 2.503 |
| [base-depth](matched/base.json) | 16 | **2.099** | 2.205 |
| [base-depth](matched/base.json) | 32 | **2.118** | 2.578 |
| [base-depth -m](matched/mates.json) | 1 | **10.902** | 16.861 |
| [base-depth -m](matched/mates.json) | 8 | **2.416** | 3.373 |
| [base-depth -m](matched/mates.json) | 16 | **2.209** | 3.082 |
| [base-depth -m](matched/mates.json) | 32 | **2.165** | 3.195 |
| [merge-adjacent (BGZF)](matched/merge.json) | 1 | **1.789** | 4.067 |
| [merge-adjacent (BGZF)](matched/merge.json) | 8 | **1.088** | 2.916 |
| [merge-adjacent (BGZF)](matched/merge.json) | 16 | **0.977** | 2.888 |
| [merge-adjacent (BGZF)](matched/merge.json) | 32 | **0.928** | 2.699 |
| [merge-adjacent (plain)](matched/serial.json) | 1 | **0.859** | 2.048 |

## Matched CPUs before byte interning and decimal pairs

[Method and samples](rivals/README.md) · Blood `304a2dbfaf31` · tmpfs output

| Command | Threads | Blood | Zig |
| --- | ---: | ---: | ---: |
| [only-depth](rivals/only.json) | 1 | **4.369** | 4.599 |
| [only-depth](rivals/only.json) | 8 | **0.709** | 0.967 |
| [only-depth](rivals/only.json) | 16 | **0.420** | 0.747 |
| [only-depth](rivals/only.json) | 32 | **0.459** | 0.744 |
| [only-depth -x](rivals/fast.json) | 1 | **4.382** | 4.581 |
| [only-depth -x](rivals/fast.json) | 8 | **0.701** | 0.968 |
| [only-depth -x](rivals/fast.json) | 16 | **0.410** | 0.725 |
| [only-depth -x](rivals/fast.json) | 32 | **0.448** | 0.744 |
| [only-depth -m](rivals/pairs.json) | 1 | 4.737 | **4.718** |
| [only-depth -m](rivals/pairs.json) | 8 | **0.957** | 1.033 |
| [only-depth -m](rivals/pairs.json) | 16 | **0.689** | 0.803 |
| [only-depth -m](rivals/pairs.json) | 32 | **0.640** | 0.730 |
| [only-depth -n](rivals/individual.json) | 1 | 5.951 | **5.808** |
| [only-depth -n](rivals/individual.json) | 8 | **0.999** | 1.438 |
| [only-depth -n](rivals/individual.json) | 16 | **1.008** | 1.432 |
| [only-depth -n](rivals/individual.json) | 32 | **1.120** | 1.347 |
| [base-depth](rivals/base.json) | 1 | **9.424** | 11.917 |
| [base-depth](rivals/base.json) | 8 | **2.254** | 2.435 |
| [base-depth](rivals/base.json) | 16 | **2.086** | 2.200 |
| [base-depth](rivals/base.json) | 32 | **2.123** | 2.468 |
| [base-depth -m](rivals/mates.json) | 1 | **10.677** | 16.946 |
| [base-depth -m](rivals/mates.json) | 8 | **2.418** | 3.438 |
| [base-depth -m](rivals/mates.json) | 16 | **2.217** | 3.111 |
| [base-depth -m](rivals/mates.json) | 32 | **2.178** | 3.185 |
| [merge-adjacent (BGZF)](rivals/merge.json) | 1 | **1.814** | 4.051 |
| [merge-adjacent (BGZF)](rivals/merge.json) | 8 | **1.094** | 2.908 |
| [merge-adjacent (BGZF)](rivals/merge.json) | 16 | **0.981** | 2.861 |
| [merge-adjacent (BGZF)](rivals/merge.json) | 32 | **0.932** | 2.707 |
| [merge-adjacent (plain)](rivals/serial.json) | 1 | **0.859** | 2.020 |

## Whole genome, earlier build, null output

[Method and samples](genome/README.md) · Blood `40688fff02d6` · null output

| Command | Threads | Blood | Zig | Goose G3 |
| --- | ---: | ---: | ---: | ---: |
| [only-depth](genome/only.json) | 1 | 218.674 | **206.476** | 236.254 |
| [only-depth](genome/only.json) | 16 | 28.022 | **27.010** | 36.531 |
| [only-depth](genome/only.json) | 32 | **23.415** | 25.614 | 35.271 |

## Chromosome 20 BAM, eight builds at 32 threads

[Method and samples](full/README.md) · Blood `ec2ef485ed3f` · tmpfs output

| Command | Threads | Blood | Zig | Mojo | C | Goose | Rust | Goose G3 | Rust R7 |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| [only-depth](full/only.json) | 32 | **0.676** | 0.736 | 0.871 | 1.235 | 1.064 | 10.196 | 1.044 | 10.319 |
| [only-depth -x](full/fast.json) | 32 | **0.660** | 0.710 | 0.864 | 1.250 | 1.046 | 10.332 | 1.052 | 10.197 |
| [only-depth -m](full/pairs.json) | 32 | **0.705** | 0.732 | 0.887 | 1.225 | 1.088 | 9.942 | 1.082 | 10.086 |
| [base-depth](full/base.json) | 32 | **2.256** | 2.547 | 3.847 | 4.080 | 4.470 | 28.320 | 4.464 | 4.439 |
| [base-depth -m](full/mates.json) | 32 | **2.725** | 3.201 | 4.430 | 4.689 | 4.951 | 49.397 | 4.992 | 4.938 |

## Chromosome 20 and its TSV, original scaling run

[Method and samples](README.md) · Blood `ec2ef485ed3f` · tmpfs output

| Command | Threads | Blood | Goose G3 | Rust R7 |
| --- | ---: | ---: | ---: | ---: |
| [only-depth](only.json) | 1 | **5.094** | 5.384 | 17.180 |
| [only-depth](only.json) | 8 | **1.112** | 1.290 | 9.048 |
| [only-depth](only.json) | 16 | **0.723** | 1.055 | 9.188 |
| [only-depth](only.json) | 32 | **0.672** | 1.052 | 10.341 |
| [only-depth -x](fast.json) | 1 | **5.028** | 5.347 | 15.831 |
| [only-depth -x](fast.json) | 8 | **1.088** | 1.283 | 8.939 |
| [only-depth -x](fast.json) | 16 | **0.707** | 1.012 | 9.278 |
| [only-depth -x](fast.json) | 32 | **0.657** | 1.033 | 10.142 |
| [only-depth -m](pairs.json) | 1 | **5.340** | 5.538 | 17.280 |
| [only-depth -m](pairs.json) | 8 | **1.172** | 1.341 | 8.451 |
| [only-depth -m](pairs.json) | 16 | **0.786** | 1.031 | 9.407 |
| [only-depth -m](pairs.json) | 32 | **0.688** | 1.086 | 9.776 |
| [only-depth -n](individual.json) | 1 | **6.249** | 6.411 | 36.700 |
| [only-depth -n](individual.json) | 8 | **1.312** | 1.906 | 25.015 |
| [only-depth -n](individual.json) | 16 | **1.182** | 1.830 | 25.685 |
| [only-depth -n](individual.json) | 32 | **1.077** | 1.928 | 26.756 |
| [base-depth](base.json) | 1 | **10.943** | 30.399 | 31.703 |
| [base-depth](base.json) | 8 | **2.437** | 6.727 | 6.793 |
| [base-depth](base.json) | 16 | **2.184** | 4.243 | 4.336 |
| [base-depth](base.json) | 32 | **2.218** | 4.384 | 4.490 |
| [base-depth -m](mates.json) | 1 | **17.725** | 35.402 | 36.169 |
| [base-depth -m](mates.json) | 8 | **3.802** | 7.628 | 7.703 |
| [base-depth -m](mates.json) | 16 | **2.835** | 4.859 | 4.842 |
| [base-depth -m](mates.json) | 32 | **2.730** | 4.880 | 4.864 |
| [merge-adjacent (BGZF)](merge.json) | 1 | **1.887** | 4.606 | 6.578 |
| [merge-adjacent (BGZF)](merge.json) | 8 | **1.166** | 4.179 | 4.600 |
| [merge-adjacent (BGZF)](merge.json) | 16 | **1.049** | 4.128 | 4.472 |
| [merge-adjacent (BGZF)](merge.json) | 32 | **0.952** | 4.137 | 4.525 |
| [merge-adjacent (plain)](serial.json) | 1 | **0.911** | 4.125 | 4.621 |

## 10 Mb BAM

[Method and samples](ports/README.md) · Blood `ec2ef485ed3f` · tmpfs output

| Command | Threads | Blood | Zig | Zig Safe | Mojo | C | Goose | Rust |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| [only-depth](ports/bam-only.json) | 1 | 0.715 | **0.628** | 0.664 | 0.825 | 0.881 | 0.932 | 5.342 |
| [only-depth](ports/bam-only.json) | 8 | 0.189 | **0.146** | 0.150 | 0.222 | 0.249 | 0.258 | 2.323 |
| [only-depth](ports/bam-only.json) | 16 | 0.154 | **0.133** | 0.151 | 0.201 | 0.261 | 0.287 | 2.625 |
| [only-depth](ports/bam-only.json) | 32 | 0.168 | **0.121** | 0.147 | 0.226 | 0.287 | 0.393 | 3.392 |
| [base-depth](ports/bam-base.json) | 1 | **1.589** | 1.639 | 1.919 | 3.330 | 4.650 | 4.991 | 8.357 |
| [base-depth](ports/bam-base.json) | 8 | **0.488** | 0.519 | 0.757 | 0.997 | 1.251 | 1.298 | 5.079 |
| [base-depth](ports/bam-base.json) | 16 | **0.491** | 0.568 | 0.830 | 0.915 | 1.020 | 1.121 | 5.561 |
| [base-depth](ports/bam-base.json) | 32 | **0.537** | 0.599 | 0.859 | 0.923 | 1.041 | 1.185 | 7.433 |

## 10 Mb CRAM with FASTA

[Method and samples](cram/README.md) · Blood `ec2ef485ed3f` · tmpfs output

| Command | Threads | Blood | Zig | Zig Safe | C | Goose | Rust |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| [only-depth](cram/cram-only.json) | 1 | 0.850 | **0.692** | 0.813 | 1.971 | 3.069 | 6.229 |
| [only-depth](cram/cram-only.json) | 8 | **0.225** | 0.281 | 0.289 | 0.558 | 0.761 | 2.559 |
| [only-depth](cram/cram-only.json) | 16 | **0.177** | 0.279 | 0.312 | 0.462 | 0.628 | 2.776 |
| [only-depth](cram/cram-only.json) | 32 | **0.189** | 0.362 | 0.386 | 0.511 | 0.746 | 3.582 |
| [base-depth](cram/cram-base.json) | 1 | 2.953 | **1.935** | 2.738 | 5.967 | 7.205 | 9.623 |
| [base-depth](cram/cram-base.json) | 8 | 0.770 | **0.723** | 1.051 | 1.630 | 1.839 | 5.449 |
| [base-depth](cram/cram-base.json) | 16 | **0.745** | 0.769 | 1.059 | 1.246 | 1.461 | 5.788 |
| [base-depth](cram/cram-base.json) | 32 | **0.752** | 0.880 | 1.184 | 1.317 | 1.550 | 7.700 |

## 10 Mb CRAM without FASTA

[Method and samples](free/README.md) · Blood `ec2ef485ed3f` · tmpfs output

| Command | Threads | Blood | Goose | Rust |
| --- | ---: | ---: | ---: | ---: |
| [only-depth](free/only.json) | 1 | **0.986** | 2.627 | 6.398 |
| [only-depth](free/only.json) | 8 | **0.257** | 0.682 | 2.702 |
| [only-depth](free/only.json) | 16 | **0.201** | 0.579 | 2.975 |
| [only-depth](free/only.json) | 32 | **0.231** | 0.700 | 3.740 |
| [base-depth](free/base.json) | 1 | **2.977** | 6.630 | 9.642 |
| [base-depth](free/base.json) | 8 | **0.781** | 1.779 | 5.424 |
| [base-depth](free/base.json) | 16 | **0.747** | 1.418 | 5.706 |
| [base-depth](free/base.json) | 32 | **0.757** | 1.508 | 7.664 |

## Dense 100 kb BAM, mates and BGZF

[Method and samples](ports/README.md) · Blood `ec2ef485ed3f` · tmpfs output

| Command | Threads | Blood | Zig | Zig Safe | Mojo | C | Goose | Rust |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| [only-depth -m (BGZF)](ports/spike-only.json) | 1 | **0.045** | 0.049 | 0.046 | 0.111 | 0.090 | 0.309 | 2.464 |
| [only-depth -m (BGZF)](ports/spike-only.json) | 8 | **0.044** | 0.050 | 0.049 | 0.083 | 0.067 | 0.111 | 0.591 |
| [only-depth -m (BGZF)](ports/spike-only.json) | 16 | **0.048** | 0.051 | 0.052 | 0.092 | 0.075 | 0.143 | 0.617 |
| [only-depth -m (BGZF)](ports/spike-only.json) | 32 | 0.054 | **0.051** | 0.058 | 0.116 | 0.103 | 0.244 | 1.491 |
| [base-depth -m (BGZF)](ports/spike-base.json) | 1 | **0.075** | 0.078 | 0.086 | 0.404 | 0.383 | 0.391 | 3.974 |
| [base-depth -m (BGZF)](ports/spike-base.json) | 8 | 0.072 | **0.071** | 0.082 | 0.361 | 0.344 | 0.368 | 4.581 |
| [base-depth -m (BGZF)](ports/spike-base.json) | 16 | **0.072** | 0.075 | 0.088 | 0.370 | 0.333 | 0.398 | 5.102 |
| [base-depth -m (BGZF)](ports/spike-base.json) | 32 | 0.080 | **0.073** | 0.094 | 0.361 | 0.338 | 0.455 | 6.454 |

## First million TSV rows, BGZF

[Method and samples](ports/README.md) · Blood `ec2ef485ed3f` · tmpfs output

| Command | Threads | Blood | Zig | Zig Safe | Mojo | C | Goose | Rust |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| [merge-adjacent (BGZF)](ports/merge.json) | 1 | **0.096** | 0.200 | 0.198 | 0.797 | 0.214 | 0.214 | 0.314 |
| [merge-adjacent (BGZF)](ports/merge.json) | 4 | **0.071** | 0.172 | 0.173 | 0.710 | 0.214 | 0.207 | 0.216 |
| [merge-adjacent (BGZF)](ports/merge.json) | 8 | **0.061** | 0.156 | 0.160 | 0.710 | 0.226 | 0.197 | 0.217 |
| [merge-adjacent (BGZF)](ports/merge.json) | 16 | **0.060** | 0.148 | 0.144 | 0.705 | 0.234 | 0.196 | 0.218 |
| [merge-adjacent (BGZF)](ports/merge.json) | 32 | **0.060** | 0.138 | 0.138 | 0.719 | 0.248 | 0.201 | 0.222 |

## All 20.7 million TSV rows, plain

[Method and samples](ports/README.md) · Blood `ec2ef485ed3f` · tmpfs output

| Command | Threads | Blood | Zig | Zig Safe | Mojo | C | Goose | Rust |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| [merge-adjacent (plain)](ports/serial.json) | 1 | **0.942** | 1.825 | 1.856 | 14.958 | 4.606 | 4.120 | 4.468 |

## Single 1 Mb BED interval on chromosome 1

[Method and samples](region/README.md) · Blood `1c637329dab0` · tmpfs output

| Command | Threads | Blood | Zig | Goose | Rust | Goose G3 | Rust R7 |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| [base-depth](region/base.json) | 32 | **0.348** | 9.469 | 3.582 | 11.939 | 3.389 | 2.783 |
| [base-depth -m](region/mates.json) | 32 | **0.539** | 19.420 | 3.550 | 53.586 | 3.440 | 3.315 |
