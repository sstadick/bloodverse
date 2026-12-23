#!/bin/sh
# Run from the repository root after building the example programs.
set -eu

if [ "$#" -eq 0 ]; then
    demo=$(mktemp -d target/perbase-demo.XXXXXXXX)
elif [ "$#" -eq 1 ]; then
    demo=$1
    mkdir -- "$demo"
else
    echo 'usage: sh tools/demo.sh [NEW_DIRECTORY]' >&2
    exit 1
fi
printf 'Example files are in %s\n' "$demo" >&2

# Two reads overlap on an eight-base reference.
printf '%b\n' \
    '@HD\tVN:1.6\tSO:coordinate' \
    '@SQ\tSN:toy\tLN:8' \
    'left\t0\ttoy\t2\t60\t4M\t*\t0\t0\tACGT\tIIII' \
    'right\t0\ttoy\t4\t60\t4M\t*\t0\t0\tGTTA\tIIII' > "$demo/reads.sam"

target/transcode sam bam "$demo/reads.sam" > "$demo/reads.bam"
target/bam --bai "$demo/reads.bam"
target/cram --from-bam "$demo/reads.bam" > "$demo/reads.cram"
target/cram --crai "$demo/reads.cram"

# The same per-position counts must come back from either format.
for kind in bam cram; do
    target/blood-perbase base-depth "$demo/reads.$kind" -z -k -t 1 -o "$demo/$kind.tsv"
done
cmp "$demo/bam.tsv" "$demo/cram.tsv"

# Emit individual positions, then combine neighboring rows of equal depth.
target/blood-perbase only-depth "$demo/reads.bam" -z -n -k -t 1 -o "$demo/depth.tsv"
target/blood-perbase merge-adjacent "$demo/depth.tsv" -o "$demo/runs.tsv"
cat "$demo/runs.tsv"
