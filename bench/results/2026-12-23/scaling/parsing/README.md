# Decimal parsing in merge-adjacent

Nine builds of Blood Perbase read the complete [chromosome 20 depth
file](../README.md). Each processed 20,675,663 data rows and one header.
The benchmark ran on CPU 7 with plain TSV output to a regular file on
tmpfs. Wall time includes opening and closing the files. The
[driver](../../../../scaling.py) rotated the order across five rounds
and verified all 45 outputs outside the timer. Each output was 551,442,433
bytes with the expected SHA-256.

| Build | Change | Wall s | Range s | CPU s | Peak MiB |
| --- | --- | ---: | ---: | ---: | ---: |
| `Blood` | Four digits per step | 1.070 | 1.067–1.081 | 1.06 | 2.8 |
| `quad-short` | Also handle one and two digits directly | 1.057 | 1.055–1.059 | 1.04 | 2.8 |
| `word` | Eight digits per step, then groups of four | 1.124 | 1.121–1.125 | 1.11 | 2.8 |
| `single` | Read one eight-digit prefix when available | 1.296 | 1.294–1.301 | 1.28 | 2.8 |
| `exact` | Read exactly eight digits as one word | 0.979 | 0.972–0.985 | 0.97 | 2.8 |
| `exact-short` | Exact eight with direct one- and two-digit cases | **0.963** | 0.960–0.967 | 0.95 | 2.8 |
| `word-short` | Eight per step and direct one- and two-digit cases | 1.097 | 1.094–1.109 | 1.08 | 2.8 |
| `word-tiny` | Eight per step and a two-byte word for two digits | 1.276 | 1.274–1.282 | 1.26 | 2.8 |
| `word-inline` | Eight per step, forced inlining | 1.102 | 1.094–1.110 | 1.09 | 2.8 |

The [selected parser](../../../../../packages/bstr/decimal.blood)
handles fields of exactly eight bytes in one word, plus direct cases
for one or two digits. That combination saved 10% of the wall time here.
Applying the same word calculation to prefixes of longer fields cost
time on this mix of lengths. See the [individual samples](serial.json)
for the times and build hashes. The builds share the same formatter.

The calculation validates all eight ASCII bytes before grouping pairs.
The pairs have place values of one million, ten thousand, one hundred
and one. The general parser handles leading plus signs, reports the
first invalid byte and checks overflow for long numbers.
[Tests](../../../../../packages/bstr/decimal_tests.blood) substitute every
possible byte into every position at lengths 1 through 24.
The [direct benchmark](../../../../README.md#blood-versus-the-standard-library)
also measures parsing and writing separately.
