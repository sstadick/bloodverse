# Each Blood command shares the workspace store. Serialize even with make -j.
.NOTPARALLEL:
HTS_PYTHON ?= python3
.PHONY: bench-pileup bench-pileup-build
.PHONY: bench-rebar-build bench-stages-build bench-bedcov-build bench-check
.PHONY: cram-example codec-example transcode-example asan-perbase san-cli san-hts faidx-example bam-example hts bench-coverage bench-coverage-build
.PHONY: all build build-fresh check test examples demo integration verify differential san docs docs-site
.PHONY: bench bench-merge bench-build bench-bitvec bench-bitvec-build bench-intervals bench-intervals-build

all: verify

target:
	mkdir -p target

build: | target
	blood build perbase.main --opt 3 -o target/blood-perbase

build-fresh: | target
	python3 tools/fresh.py perbase.main -o target/blood-perbase-fresh

check:
	blood check
	blood lint

test:
	blood test --release

bam-example: | target
	blood build bam_example.main --opt 3 -o target/bam

faidx-example: | target
	blood build faidx_example.main --opt 3 -o target/faidx

transcode-example: | target
	blood build transcode.main --opt 3 -o target/transcode

cram-example: | target
	blood build cram_example.main --opt 3 -o target/cram

codec-example: | target
	blood build codec_example.main --opt 3 -o target/codec

hts: bam-example faidx-example transcode-example cram-example codec-example build
	$(HTS_PYTHON) tests/system_codecs.py
	$(HTS_PYTHON) tests/hts.py
	$(HTS_PYTHON) tests/cram.py
	$(HTS_PYTHON) tests/cram_output.py

demo: build bam-example transcode-example cram-example
	sh tools/demo.sh

examples: build bam-example faidx-example transcode-example cram-example codec-example | target
	blood build bytes_example.main -o target/bytes
	blood build lines_example.main -o target/lines
	python3 tests/examples.py
	python3 tests/bam.py
	python3 tests/transcode.py
	python3 tests/cram_writer.py
	python3 tests/faidx.py
	python3 tests/consumer.py

integration: build
	python3 tests/merge.py
	python3 tests/bgzf.py
	python3 tests/only.py
	python3 tests/base.py

verify: check test examples integration
	python3 tests/api.py

differential:
	python3 tests/differential.py

san:
	blood test --release --guard
	LSAN_OPTIONS="suppressions=$(CURDIR)/tests/lsan.supp" BLOOD_NO_VERDICT_CACHE=1 blood test --release --asan
	blood test --release --ubsan

asan-perbase: | target
	blood build perbase.main --opt 2 --asan --symbols -o target/perbase-asan

san-cli san-hts: export BLOODVERSE_PERBASE := $(CURDIR)/target/perbase-asan
san-cli san-hts: export LSAN_OPTIONS := suppressions=$(CURDIR)/tests/lsan.supp:exitcode=98:print_suppressions=0
san-cli san-hts: export ASAN_OPTIONS := exitcode=99

san-cli: asan-perbase
	blood build transcode.main --opt 2 --asan --symbols -o target/transcode-asan
	BLOODVERSE_TRANSCODE="$(CURDIR)/target/transcode-asan" python3 tests/transcode.py
	python3 tests/merge.py
	python3 tests/bgzf.py
	python3 tests/only.py
	python3 tests/base.py

san-hts: export BLOODVERSE_BAM := $(CURDIR)/target/bam-asan
san-hts: export BLOODVERSE_FAIDX := $(CURDIR)/target/faidx-asan
san-hts: export BLOODVERSE_CRAM := $(CURDIR)/target/cram-asan
san-hts: asan-perbase transcode-example
	blood build bam_example.main --opt 2 --asan --symbols -o target/bam-asan
	blood build faidx_example.main --opt 2 --asan --symbols -o target/faidx-asan
	blood build cram_example.main --opt 2 --asan --symbols -o target/cram-asan
	blood build codec_example.main --opt 2 --asan --symbols -o target/codec-asan
	$(HTS_PYTHON) tests/system_codecs.py --program target/codec-asan
	python3 tests/bam.py
	python3 tests/cram_writer.py
	python3 tests/faidx.py
	$(HTS_PYTHON) tests/hts.py
	$(HTS_PYTHON) tests/cram.py
	$(HTS_PYTHON) tests/cram_output.py

bench-build: | target
	blood build benchmarks.main --opt 3 -o target/bench

bench-rebar-build: | target
	blood build rebar_bench.main --opt 3 -o target/blood-rebar

bench-stages-build: | target
	blood build stages.main --opt 3 -o target/stages

bench-bedcov-build: | target
	blood build bedcov.main --opt 3 -o target/bedcov

bench-check: bench-rebar-build bench-bedcov-build bench-stages-build build
	python3 tests/benchmark_drivers.py
	python3 bench/overview.py --check
	python3 bench/goose_archive.py
	python3 bench/zig_archive.py
	python3 bench/zig_archive.py --csv | cmp - bench/results/2026-11-26/zig/summary.csv

bench: bench-build
	python3 bench/report.py

bench-bitvec-build: | target
	blood build bitvec_bench.main --opt 3 -o target/bench-bitvec

bench-bitvec: bench-bitvec-build
	python3 bench/report.py --library bitvec

bench-intervals-build: | target
	blood build intervals_bench.main --opt 3 -o target/bench-intervals

bench-intervals: bench-intervals-build
	python3 bench/report.py --library intervals

bench-coverage-build: | target
	blood build coverage_bench.main --opt 3 -o target/bench-coverage

bench-coverage: bench-coverage-build
	target/bench-coverage

bench-pileup-build: | target
	blood build admission_bench.main --opt 3 -o target/bench-pileup

bench-pileup: bench-pileup-build
	python3 bench/report.py --library pileup

bench-merge: build
	python3 bench/merge.py

docs:
	blood map --sig --docs packages

docs-site: | target
	python3 docs/build.py
