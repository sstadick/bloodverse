# Examples

Run from the [workspace root](../README.md#get-started). Each package
guide also offers a [standalone workspace](../docs/packages.md) containing
its first example.

## Bytes and streams

The [byte search](bytes/main.blood) finds records with a fixed prefix
and escapes their values. The [line filter](lines/main.blood) writes
only the lines that contain `ERROR`.

```sh
blood run --release bytes_example.main
printf 'ok\nERROR 42\n' | blood run --release lines_example.main
```

## Indexed sequences

The [indexer](faidx/index.blood) builds a `.fai` for FASTA or FASTQ.
For a BGZF file it also creates a `.gzi`. The [range reader](faidx/main.blood)
accepts a reference name followed by zero-based, half-open coordinates.

```sh
make faidx-example
target/faidx --index reference.fa
target/faidx reference.fa chr1 0 8 chr1 59 64
```

## SAM and BAM

Use a coordinate-sorted SAM to try the [transcoder](transcode/main.blood)
and the [BAM reader](bam/main.blood). Index creation requires sorted input.
The reader also supports a sequential scan without an index.

```sh
make bam-example transcode-example
target/transcode sam bam sorted.sam 4 > reads.bam
target/bam --csi reads.bam
target/bam reads.bam chr1 0 150 chr2 400 630
target/transcode bam sam reads.bam > copy.sam
```

## CRAM

The [CRAM example](cram/main.blood) can write a reference-free file, build
a CRAI index and read it back as SAM. A dash in the second argument skips
the external reference. For a file that needs one, pass an indexed FASTA.

```sh
make cram-example
target/cram --from-bam reads.bam > reads.cram
target/cram --crai reads.cram
target/cram reads.cram - > copy.sam
target/cram reads.cram - chr1 200 450
```
