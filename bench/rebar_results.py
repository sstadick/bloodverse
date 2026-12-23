"""Validate the three sets of Rebar identifiers and combine round medians."""

import csv
from collections import defaultdict
import hashlib
import json
import re
from statistics import median

NANOS = {"ns": 1, "us": 1000, "µs": 1000, "ms": 1_000_000, "s": 1_000_000_000}


def nanos(text):
    match = re.fullmatch(r"(\d+(?:\.\d+)?)(ns|us|µs|ms|s)", text)
    if not match or float(match[1]) <= 0:
        raise ValueError(f"invalid time {text}")
    return float(match[1]) * NANOS[match[2]]


def results(folder, meta=None):
    meta = meta or json.loads((folder / "environment.json").read_text())
    engines = set(meta["engines"])
    if len(engines) != len(meta["engines"]) or "blood/bstr" not in engines or meta["rounds"] < 1:
        raise ValueError("expected positive round count and distinct engines including Blood")
    rows = defaultdict(lambda: defaultdict(list))
    identities = {}
    for i in range(1, meta["rounds"] + 1):
        filename = f"round-{i}.csv"
        path = folder / filename
        if hashlib.sha256(path.read_bytes()).hexdigest() != meta["results"][filename]:
            raise ValueError(f"checksum mismatch for {path}")
        seen = set()
        with path.open(newline="") as inp:
            for row in csv.DictReader(inp):
                lang, lib, mode = row["engine"].split("/", 2)
                key, engine = (mode, row["name"]), f"{lang}/{lib}"
                identity = row["model"], row["haystack_len"]
                if (engine not in engines or (key, engine) in seen or row["err"] or int(row["iters"]) < 1
                        or identities.setdefault(key, identity) != identity):
                    raise ValueError(f"{path} has an inconsistent operation for {engine} on {key}")
                seen.add((key, engine))
                rows[key][engine].append(nanos(row["median"]))
        if len(seen) != 189 * len(engines):
            raise ValueError(f"incomplete set of operations in {path}")
    if len(rows) != 189 or len({name for mode, name in rows}) != 96:
        raise ValueError("expected 189 operations from 96 fixtures")
    for key, values in rows.items():
        if set(values) != engines or any(len(series) != meta["rounds"] for series in values.values()):
            raise ValueError(f"missing results for {key}")
        yield (*key, *identities[key], {e: median(samples) for e, samples in values.items()})
