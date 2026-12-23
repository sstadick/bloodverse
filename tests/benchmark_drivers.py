"""Check benchmark protocol, execution ordering, checkpoints and output validation."""

from collections import Counter
import csv
import gzip
import hashlib
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile

from bam_fixture import record, write

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "bench"))
from fixtures import identities, prefix  # noqa: E402
from scaling import order, summary  # noqa: E402


def klv(key, value):
    return key.encode() + b":" + str(len(value)).encode() + b":" + value + b"\n"


def rebar():
    binary = ROOT / "target/blood-rebar"
    cases = [
        ("count-bytes", "memchr-oneshot", [b":"], 1),
        ("count-bytes", "memrchr", [b"a"], 3),
        ("count-bytes", "memchr2", [b"a", br"\n"], 4),
        ("count-bytes", "memrchr2", [b"a", b"b"], 5),
        ("count-bytes", "memchr3", [b"a", b"b", b":"], 6),
        ("count-bytes", "memrchr3", [b"a", br"\xFF", br"\0"], 5),
        ("count", "memmem-oneshot", [b"aba"], 1),
        ("count", "memmem-prebuilt", [b"ba"], 2),
        ("needles-in-needles", "memmem-prebuilt", [b"a", b"ab", b"ba"], 5),
        ("needles-in-haystack", "memmem-prebuilt", [b"ab", b"x", br"\xFF"], 2),
    ]
    for model, mode, patterns, expected in cases:
        packet = (klv("model", model.encode()) + klv("haystack", b"ababa:\n\xff\0")
                  + b"".join(klv("pattern", p) for p in patterns) + klv("max-iters", b"3")
                  + klv("max-warmup-iters", b"2") + klv("max-time", b"1000000000"))
        assert subprocess.check_output([binary, mode, "--verify"], input=packet) == f"0,{expected}\n".encode()
        lines = subprocess.check_output([binary, mode], input=packet).splitlines()
        assert len(lines) == 3 and all(int(line.split(b",")[1]) == expected for line in lines)
    for data in (b"", b"model:", b"foo:0:\n", b"haystack:999:\n", b"key:3:ABC!"):
        bad = subprocess.run([binary, "memchr-oneshot"], input=data, capture_output=True)
        assert bad.returncode == 1 and bad.stdout == b""
    print("Rebar packets verified across 10 operations, malformed input rejected")


def bedcov():
    binary = ROOT / "target/bedcov"
    with tempfile.TemporaryDirectory() as tmp:
        items, queries = Path(tmp) / "data.bed", Path(tmp) / "query.bed"
        items.write_bytes(b"b\t2\t5\na\t2\t6\t1\na\t0\t4\na\t9\t15\na\t2\t6\n")
        queries.write_bytes(b"a\t3\t10\tmore\nc\t0\t3\nb\t5\t10\na\t6\t9\nb\t2\t4\n")
        expected = (b"a\t3\t10\t4\t4\nc\t0\t3\t0\t0\nb\t5\t10\t0\t0\n"
                    b"a\t6\t9\t0\t0\nb\t2\t4\t1\t2\n")
        for flags in ([], ["--block"], ["--tree"]):
            assert subprocess.check_output([binary, items, queries, *flags]) == expected
        queries.write_bytes(b"a\tbad\t5\n")
        result = subprocess.run([binary, items, queries], capture_output=True)
        assert result.returncode == 1 and b"line 1" in result.stderr
    print("All three BED indexes matched overlap count and union length on duplicates, gaps and nested hits")


def stages():
    binary = ROOT / "target/stages"
    with tempfile.TemporaryDirectory() as tmp:
        reads = write(Path(tmp) / "stages.bam", [
            record("left", 0, 0, "ACGT", "1S1M1I2D1M"),
            record("boundary", 0, 999998, "ACGT", "2M4N2M"),
            record("right", 0, 1000009, "TG"),
            record("unmapped", -1, -1, "A", flags=4),
        ], (("a", 1000010), ("empty", 100)))
        nbytes = len(gzip.decompress(reads.read_bytes()))
        for stage in ("blocks", "records", "indexed", "runs", "pileup"):
            expected = nbytes if stage == "blocks" else 4 + 8 + 1
            actual = int(subprocess.check_output([binary, stage, reads]))
            assert actual == expected, (stage, actual, expected)
        assert subprocess.run([binary, "unknown", reads], capture_output=True).returncode == 1
    print("Five cumulative BAM stages matched raw bytes and clipped spans across a chunk boundary")


def fixtures():
    files = identities()
    assert len(files) == 7
    assert all(v["bytes"] > 0 and len(v["sha256"]) == 64 for v in files.values())
    with tempfile.TemporaryDirectory() as tmp:
        rows, sample = Path(tmp) / "all.tsv", Path(tmp) / "sample.tsv"
        rows.write_bytes(b"header\nrow1\nrow2\n")
        prefix(rows, sample, 1)
        assert sample.read_bytes() == b"header\nrow1\n"
        try:
            prefix(rows, Path(tmp) / "long.tsv", 3)
        except ValueError:
            pass
        else:
            raise AssertionError("incomplete prefix accepted")


def comparisons(source):
    dest = source.parent / "changed.json"
    info = json.loads(source.read_text())
    info["config"]["executables"]["Blood"] = "a" * 64
    for row in info["runs"]:
        row["wall_ns"] *= 2
        row["max_rss_kib"] *= 3
    dest.write_text(json.dumps(info))
    compare = [sys.executable, ROOT / "bench/compare.py", source, dest]
    table = subprocess.check_output(compare, text=True)
    assert "+100.0%" in table and "+200.0%" in table
    for flag, limit in (("--fail-above", "99"), ("--rss-above", "199")):
        assert subprocess.run([*compare, flag, limit], capture_output=True).returncode == 1
    assert subprocess.run([*compare, "--rss-above", "nan"], capture_output=True).returncode == 2
    for field in ("affinity", "input", "index", "extra", "filesystem", "rounds", "output"):
        trial = json.loads(source.read_text())
        if field == "output":
            trial["config"]["expected_sha256"] = None
            for row in trial["runs"]:
                row["output_sha256"] = "9" * 64
        elif field == "extra":
            trial["config"][field]["Blood"] = ["-C", "1"]
        elif field == "rounds":
            trial["config"][field] += 1
        else:
            trial["config"][field] = "changed"
        dest.write_text(json.dumps(trial))
        assert subprocess.run(compare, capture_output=True).returncode == 2, field


def replay_threshold(replay, reports, measured, target):
    """Resume deterministic samples. Avoid testing actual wall times on the CI host."""
    first, second = reports
    saved = target / first.name
    target.mkdir()
    info = json.loads((measured / first.name).read_text())
    args = [*replay[:2], first, second, "--out", target, *replay[replay.index("--data"):],
            "--resume", "--require-faster-than"]
    for label in ("Blood", "Missing"):
        assert subprocess.run([*args, label], capture_output=True).returncode == 2
    mixed = subprocess.run([*replay, "--resume", "--require-faster-than", "Small"], capture_output=True)
    assert mixed.returncode == 2 and b"different options" in mixed.stderr
    for cost in (3000, 2000, 1000):
        for row in info["runs"]:
            current = cost if row["threads"] == 4 else 1000
            row["wall_ns"] = 2000 if row["engine"] == "Small" else current
        saved.write_text(json.dumps(info))
        if cost < 2000:
            # A completed second report lets us test success without relying on scheduling.
            next_info = json.loads((measured / second.name).read_text())
            for row in next_info["runs"]:
                row["wall_ns"] = 2000 if row["engine"] == "Small" else 1000
            (target / second.name).write_text(json.dumps(next_info))
        result = subprocess.run([*args, "Small"], capture_output=True)
        assert json.loads(saved.read_text()) == info
        if cost >= 2000:
            assert result.returncode == 1 and b"at 4" in result.stderr and b"must be faster" in result.stderr
            assert not (target / second.name).exists()
        else:
            assert result.returncode == 0 and second.name.encode() in result.stdout


def scaling():
    threads, programs = [1, 8, 16, 32], ["a", "b", "c"]
    schedule = list(order(threads, programs, 3))
    assert len(schedule) == len(set(schedule)) == 36
    for n in threads:
        series = [p for _, t, p in schedule if t == n]
        for k in range(3):
            assert Counter(series[k::3]) == Counter(programs)
    wider = list(order([1], list("abcdefg"), 3))
    assert [e for i, n, e in wider[::7]] == ["a", "c", "e"]
    with tempfile.TemporaryDirectory() as tmp:
        path = Path(tmp) / "input.tsv"
        save = Path(tmp) / "report.json"
        path.write_bytes(b"REF\tPOS\tEND\tDEPTH\na\t1\t2\t3\na\t2\t5\t3\n")
        expected = hashlib.sha256(b"REF\tPOS\tEND\tDEPTH\na\t1\t5\t3\n").hexdigest()
        args = [sys.executable, ROOT / "bench/scaling.py", "--command", "merge-adjacent",
                "--input", path, "--scratch", tmp, "--threads", "1", "3", "--samples", "1",
                "--save", save, "--expected", expected]
        subprocess.run(args, check=True, stdout=subprocess.DEVNULL)
        report = json.loads(save.read_text())
        assert len(list(summary(report))) == 2
        merge_pipe = Path(tmp) / "merge-pipe.json"
        subprocess.run([*args[:-3], merge_pipe, "--expected", expected, "--discard"],
                       check=True, stdout=subprocess.DEVNULL)
        piped = json.loads(merge_pipe.read_text())
        assert len(list(summary(piped))) == 2
        assert all(row["output_sha256"] == expected for row in piped["checks"])
        assert all("file_bytes" not in row for row in piped["runs"])
        report["runs"].pop()
        save.write_text(json.dumps(report))
        subprocess.run([*args, "--resume"], check=True, stdout=subprocess.DEVNULL)
        report = json.loads(save.read_text())
        assert len(list(summary(report))) == 2
        report["runs"][0]["output_sha256"] = "0" * 64
        try:
            list(summary(report))
        except ValueError:
            pass
        else:
            raise AssertionError("incorrect checksum accepted")
        path.write_bytes(b"changed")
        assert subprocess.run([*args, "--resume"], capture_output=True).returncode != 0
        reads = write(Path(tmp) / "short.bam", [record("r", 0, 3, "ACG")], (("a", 12),))
        only = [ROOT / "target/blood-perbase", "only-depth", reads, "-t", "1", "-m"]
        raw = subprocess.check_output(only)
        compressed = Path(tmp) / "compressed.json"
        n = min(4, len(os.sched_getaffinity(0)))
        args = [sys.executable, ROOT / "bench/scaling.py", "--command", "only-depth", "--mates",
                "--input", reads, "--scratch", tmp, "--threads", "1", "4", "--bgzf-workers", "2",
                "--samples", "1", "--expected", hashlib.sha256(raw).hexdigest(), "--save", compressed]
        subprocess.run(args, check=True, stdout=subprocess.DEVNULL)
        report = json.loads(compressed.read_text())
        assert len(list(summary(report))) == 2 and report["config"]["index"]["type"] == ".bai"
        comparisons(compressed)
        tables = [sys.executable, ROOT / "bench/thread_tables.py"]
        exported = subprocess.check_output([*tables, "--csv", compressed], text=True).splitlines()
        rows = list(csv.DictReader(exported))
        assert [(r["budget"], r["threads"]) for r in rows] == [("-t", "1"), ("-t", "4")]
        assert rows[0]["speedup_vs_one"] == "1.00000"
        assert all(row["output_sha256"] == hashlib.sha256(raw).hexdigest() for row in rows)
        md = subprocess.check_output([*tables, compressed], text=True)
        assert "Peak memory in MiB" in md and "[only-depth -m (BGZF)](compressed.json)" in md
        assert all(r["output_bytes"] == len(raw) != r["file_bytes"] for r in report["runs"])
        assert report["config"]["flags"]["4"][-5:] == ["-Z", "-T", "2", "-L", "2"]
        depth_pipe = Path(tmp) / "depth-pipe.json"
        subprocess.run([*args[:-1], depth_pipe, "--discard"], check=True, stdout=subprocess.DEVNULL)
        piped = json.loads(depth_pipe.read_text())
        assert len(list(summary(piped))) == 2
        assert all(row["output_bytes"] == len(raw) for row in piped["checks"])
        pin_file = Path(tmp) / "pin.json"
        pin = [sys.executable, ROOT / "bench/scaling.py", "--command", "only-depth", "--pin",
               "--input", reads, "--scratch", tmp, "--threads", str(n), "--samples", "1", "--save", pin_file]
        subprocess.run(pin, check=True, stdout=subprocess.DEVNULL)
        pinned = json.loads(pin_file.read_text())["config"]
        assert pinned["affinity_by_budget"][str(n)] == sorted(os.sched_getaffinity(0))[:n]
        queues = Path(tmp) / "queues.json"
        trial = [*pin[:-1], queues, "--program", f"Small={only[0]}", "--channel", "Small=0.000001"]
        subprocess.run(trial, check=True, stdout=subprocess.DEVNULL)
        measurements = json.loads(queues.read_text())
        assert measurements["config"]["extra"] == {"Blood": [], "Small": ["-C", "0.000001"]}
        assert len(list(summary(measurements))) == 2
        peer = [sys.executable, ROOT / "bench/compare.py", queues, "--against", "Small"]
        assert subprocess.run(peer, capture_output=True).returncode == 2  # differing -C
        equal = Path(tmp) / "equal.json"
        measurements["config"]["extra"]["Small"] = []
        for row in measurements["runs"]:
            row["wall_ns"] = 1000 if row["engine"] == "Small" else 2000
            row["max_rss_kib"] = 100
        equal.write_text(json.dumps(measurements))
        peer[2] = equal
        table = subprocess.check_output(peer, text=True)
        assert "| Small s | Blood s |" in table and "| +100.0% | no |" in table
        assert subprocess.run([*peer, "--fail-above", "0"], capture_output=True).returncode == 1
        assert subprocess.run([*peer, "--against", "Blood"], capture_output=True).returncode == 2
        assert subprocess.run([*peer, queues], capture_output=True).returncode == 2
        assert subprocess.run(peer[:3], capture_output=True).returncode == 2
        replayed = Path(tmp) / "replayed"
        replay = [sys.executable, ROOT / "bench/replay.py", queues, compressed, depth_pipe,
                  "--out", replayed, "--data", reads, "--program", f"Small={only[0]}"]
        subprocess.run(replay, check=True, stdout=subprocess.DEVNULL)
        for src in (queues, compressed):
            before = json.loads(src.read_text())
            after = json.loads((replayed / src.name).read_text())
            for key in ("flags", "rounds", "command", "input", "index", "affinity_by_budget"):
                assert before["config"].get(key) == after["config"].get(key)
            assert after["config"]["expected_sha256"] == before["runs"][0]["output_sha256"]
        assert json.loads((replayed / queues.name).read_text())["config"]["extra"]["Small"] == ["-C", "0.000001"]
        checks = json.loads((replayed / depth_pipe.name).read_text())["checks"]
        assert [row for row in checks if row["engine"] == "Blood"] == piped["checks"]
        assert len(checks) == 4 and all(row["output_bytes"] == len(raw) for row in checks)
        subprocess.run([*replay, "--resume"], check=True, stdout=subprocess.DEVNULL)
        assert subprocess.run(replay, capture_output=True).returncode != 0
        replay_threshold(replay, (compressed, depth_pipe), replayed, Path(tmp) / "threshold")
        bad_input = [str(path) if arg == reads else arg for arg in replay]
        assert subprocess.run([*bad_input, "--resume"], capture_output=True).returncode != 0
        bed = Path(tmp) / "window.bed"
        bed.write_bytes(b"a\t3\t6\n")
        sink = Path(tmp) / "sink.json"
        args = [sys.executable, ROOT / "bench/scaling.py", "--command", "base-depth", "--mates",
                "--input", reads, "--bed", bed, "--threads", "1", "4", "--discard", "--save", sink,
                "--samples", "2", "--program", f"Again={only[0]}"]
        subprocess.run(args, check=True, stdout=subprocess.DEVNULL)
        stream = json.loads(sink.read_text())
        assert len(list(summary(stream))) == 4 and len(stream["runs"]) == 8
        assert len(stream["checks"]) == 4 and "output_bytes" not in stream["runs"][0]
        assert stream["config"]["bed"]["sha256"] == hashlib.sha256(bed.read_bytes()).hexdigest()
        replay_sink = [sys.executable, ROOT / "bench/replay.py", sink,
                       "--out", replayed, "--data", reads, "--data", bed]
        subprocess.run(replay_sink, check=True, stdout=subprocess.DEVNULL)
        assert json.loads((replayed / sink.name).read_text())["checks"][0] == stream["checks"][0]
        for changed in (stream["checks"][:-1], stream["checks"][::-1],
                        [dict(stream["checks"][0], output_bytes=0), *stream["checks"][1:]]):
            try:
                list(summary(dict(stream, checks=changed)))
            except ValueError:
                continue
            raise AssertionError("invalid verification record accepted")
        for bad_channel in ("Small", "Small=nan", "Missing=1", "Small=0"):
            assert subprocess.run([*trial[:-1], bad_channel, "--resume"], capture_output=True).returncode != 0
        for field, value in (("max_rss_kib", -1), ("wall_ns", 0), ("user_s", float("nan"))):
            bad = json.loads(compressed.read_text())
            bad["runs"][0][field] = value
            try:
                list(summary(bad))
            except ValueError:
                continue
            raise AssertionError(f"invalid {field} accepted")
    print("Scaling schedule, BGZF output, replay, interruption, stale input and bad measurements verified")


if __name__ == "__main__":
    rebar()
    bedcov()
    stages()
    fixtures()
    scaling()
