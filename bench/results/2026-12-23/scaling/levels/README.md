# BGZF merge output by compression level

The [same chromosome 20 TSV](../README.md) supplied all 20,675,663 data
rows. Blood merged them into 551,442,433 bytes of plain TSV. Each of
these 90 timed outputs decoded to that size and the same SHA-256. The
file sizes below are decimal MB. The worker columns give median elapsed
seconds for `merge-adjacent -Z -L LEVEL -T N` writing a regular file on
tmpfs. CPU time is summed across all threads. Each cell uses three runs.

| Level | Output MB | 1 worker | 16 workers | 32 workers | CPU s at 32 | Peak MiB at 32 |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| [0](level-0.json) | 551.70 | 1.170 | 1.202 | 1.190 | 1.75 | 9.3 |
| [1](level-1.json) | 128.61 | 1.919 | 1.187 | 1.090 | 4.13 | 13.5 |
| [2](level-2.json) | 126.57 | 2.041 | 1.201 | 1.112 | 4.52 | 13.0 |
| [3](level-3.json) | 122.68 | 2.705 | 1.368 | 1.235 | 7.09 | 17.3 |
| [4](level-4.json) | 111.50 | 3.853 | 1.570 | 1.370 | 11.11 | 25.0 |
| [5](level-5.json) | 110.82 | 4.033 | 1.606 | 1.380 | 11.34 | 24.8 |
| [6](level-6.json) | 91.83 | 6.374 | 2.074 | 1.626 | 18.04 | 23.8 |
| [7](level-7.json) | 91.83 | 7.318 | 2.170 | 1.752 | 21.29 | 23.5 |
| [8](level-8.json) | 90.98 | 10.168 | 2.544 | 2.089 | 29.49 | 32.0 |
| [9](level-9.json) | 91.00 | 11.125 | 2.762 | 2.189 | 31.81 | 32.0 |

The default level 2 is close to the fastest case. Level 4 produced
111,498,243 bytes at 1.370 s with 32 workers. That fits under the
116.65 MB file size of both [comparison builds at level 2](../README.md).
For smaller output on this TSV, level 6 cut about 27% from the default
size and took 1.626 s at 32 workers. Level 7 saved just 61 more bytes.
Level 8 produced the smallest file, 90,976,443 bytes. Level 9 took
longer and produced 20,735 more bytes. Compression level selects a
strategy, so size need not decrease at every step.

Always compare time alongside CPU cost. In the 32-worker column level 6
consumed four times the CPU seconds of level 2. With only one compression
worker it also took over three times as long to finish.

## Reproduction

Build the command and use the input matching the JSON file hashes.
The [replay driver](../../../../replay.py) reads the level, worker counts
and digest for each configuration.

```sh
make build
python3 bench/replay.py bench/results/2026-12-23/scaling/levels/level-*.json \
  --data depth.tsv --out target/levels --scratch /dev/shm
python3 bench/thread_tables.py --csv target/levels/*.json > target/levels.csv
```

Use `--level` with the [measurement driver](../../../../scaling.py) to
try individual settings on other data. The best tradeoff depends on
redundancy, processor, available workers and output bandwidth.
