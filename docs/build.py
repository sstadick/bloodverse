#!/usr/bin/env python3
"""Build a portable documentation tree with no HTTP server or network requirement."""

import html
import json
import posixpath
import re
import shutil
import subprocess
from html.parser import HTMLParser
from pathlib import Path
from urllib.parse import unquote, urlsplit

from markdown_it import MarkdownIt

from results import build_tables

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "target/docs"
SITE = "https://sstadick.github.io/bloodverse/"
LIBS = ["bstr", "io", "tsv", "fastx", "deflate", "bgzf", "bitvec", "radix", "intervals", "coverage", "opts", "regions", "faidx", "seqair", "cramcodecs", "cramextras", "cram", "alignments", "pileup"]
PAGES = {
    "README.md": "Overview",
    "bench/results/README.md": "Bench results",
    **{f"packages/{lib}/README.md": lib for lib in LIBS},
    "bins/perbase/README.md": "blood-perbase",
    "docs/development.md": "Development",
    "bench/README.md": "Benchmarks",
    "docs/roadmap.md": "Roadmap",
}
PUBLIC = re.compile(r"pub (?:(?:linear|shareable|extern) )*(fn|struct|enum|const|trait|service|layer) ([\w.]+)")
MD = MarkdownIt("commonmark", {"html": False}).enable("table")
esc = html.escape


def api_entries():
    listing = subprocess.check_output(
        ["blood", "map", "--sig", "--docs", "packages"], cwd=ROOT, text=True
    )
    docs = {}
    for line in listing.splitlines():
        if line.startswith("packages/"):
            path = line.removesuffix(":")
            package = path.split("/")[1]
            comment = []
            for number, raw in enumerate((ROOT / path).read_text().splitlines(), 1):
                if raw.startswith("///"):
                    comment.append(raw[3:].strip())
                elif not raw.startswith("@"):
                    if match := PUBLIC.match(raw):
                        docs[(path, match[2])] = (" ".join(comment), number)
                    comment = []
        if not line.startswith("  pub "):
            continue
        signature, _, brief = line.strip().partition("  // ")
        match = PUBLIC.match(signature)
        if not match or not brief:
            raise ValueError(f"undocumented or unrecognized declaration in {path}: {line}")
        kind, name = match.groups()
        text, number = docs[(path, name)]
        yield dict(package=package, name=name, key=f"{package}.{name}", kind=kind,
                   signature=signature, doc=text, source=path, line=number)


def output_name(path):
    # GitHub Pages excludes .github even when uploading hidden files.
    if path.startswith(".github/"):
        path = path[1:]
    if path.endswith("README.md"):
        return path.removesuffix("README.md") + "index.html"
    if path.endswith(".md"):
        return path[:-3] + ".html"
    if path.endswith((".csv", ".json", ".tsv", ".gz", ".png")):
        return path
    return path + ".html"


def slug(value):
    return re.sub(r"[^\w-]", "", re.sub(r"\s+", "-", value.lower()))


def markdown(path, linked):
    tokens = MD.parse((ROOT / path).read_text())
    report = path.startswith("bench/results/")
    title = PAGES.get(path)
    columns = labels = None
    for i, token in enumerate(tokens):
        if report:
            if token.type == "table_open":
                table = token
                columns, labels = [], None
            elif token.type == "inline" and columns is not None:
                columns.append(token.content)
            elif token.type == "thead_close":
                if columns[:2] == ["Command", "Threads"]:
                    table.attrSet("class", "timings")
                elif columns[:2] == ["Workload", "Blood"]:
                    table.attrSet("class", "comparison")
                    labels = columns
                columns = None
            elif token.type == "tr_open" and labels:
                column = 0
            elif token.type == "td_open" and labels:
                if column:
                    token.attrSet("data-engine", labels[column])
                column += 1
        if token.type == "heading_open":
            heading = tokens[i + 1].content
            token.attrSet("id", slug(heading))
            if not title and token.tag == "h1":
                title = heading.replace("`", "")
        for child in token.children or ():
            if child.type != "link_open":
                continue
            href = child.attrGet("href")
            if href.startswith(SITE):
                # Keep links from the GitHub README usable in the offline copy.
                dest = href.removeprefix(SITE) or "index.html"
                child.attrSet("href", "../" * path.count("/") + dest)
                continue
            parsed = urlsplit(href)
            if parsed.scheme or not parsed.path:
                continue
            dest = posixpath.normpath(posixpath.join(posixpath.dirname(path), unquote(parsed.path)))
            if dest.startswith(("../", "/")) or not (ROOT / dest).is_file():
                raise ValueError(f"broken link in {path}: {href}")
            linked.add(dest)
            target = posixpath.relpath(output_name(dest), posixpath.dirname(output_name(path)) or ".")
            child.attrSet("href", target + ("#" + parsed.fragment if parsed.fragment else ""))
    html = MD.renderer.render(tokens, MD.options, {})
    if report:
        # Keep headers visible while scrolling across the larger comparison tables.
        html = html.replace("<table", '<div class="report-table"><table').replace("</table>", "</table></div>")
    return title or path, html


def page(name, title, body, current, count):
    prefix = "../" * name.count("/")
    nav = []
    for path, label in PAGES.items():
        if label in ("bstr", "blood-perbase", "Development"):
            group = {"bstr": "Libraries", "blood-perbase": "Commands", "Development": "Project"}[label]
            nav.append(f'<h2>{group}</h2>')
        active = ' aria-current="page"' if current == path else ""
        nav.append(f'<a href="{prefix}{output_name(path)}"{active}>{esc(label)}</a>')
        if label == "Bench results":
            nav.append('<a href="https://github.com/sstadick/bloodverse">GitHub ↗</a>')
        if label == "Overview":
            active = ' aria-current="page"' if current == "api" else ""
            nav.append(f'<a href="{prefix}api.html"{active}>API reference <small>{count}</small></a>')
    out = OUT / name
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(f"""<!doctype html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>{esc(title)} · Bloodverse</title>
<link rel="icon" type="image/svg+xml" href="{prefix}icon.svg">
<link rel="stylesheet" href="{prefix}site.css">
<script defer src="{prefix}index.js"></script>
<script defer src="{prefix}site.js"></script>
</head>
<body data-root="{prefix}" data-page="{esc(current)}">
<a class="skip" href="#content">Skip to content</a>
<aside>
<a class="brand" href="{prefix}index.html"><img src="{prefix}icon.svg" width="28" height="30" alt="">Bloodverse</a>
<button id="menu" aria-expanded="false" aria-controls="nav">Menu</button>
<nav id="nav">{''.join(nav)}</nav>
<footer>Blood 0.0.19 · MIT</footer>
</aside>
<div class="pane">
<header>
<div class="search">
<svg width="19" height="19" viewBox="0 0 24 24" aria-hidden="true" fill="none" stroke="currentColor" stroke-width="2"><circle cx="10" cy="10" r="7"/><path d="m16 16 6 6"/></svg>
<input id="query" type="search" aria-label="Search API" placeholder="Search the API" autocomplete="off" aria-controls="results">
<kbd>/</kbd><div id="results" hidden></div>
</div>
</header>
<main id="content">{body}</main>
</div>
</body>
</html>
""")


def api_page(entries, linked):
    parts = ['<h1>API reference</h1>', '<div class="links">']
    for lib in LIBS:
        parts.append(f'<a href="#{lib}">{lib}</a>')
    parts.append("</div>")
    for lib in LIBS:
        rows = sorted((row for row in entries if row["package"] == lib), key=lambda row: row["name"].lower())
        parts.append(f'<h2 id="{lib}">{lib} <a class="guide" href="packages/{lib}/index.html">Guide ↗</a></h2>')
        for row in rows:
            linked.add(row["source"])
            key = row["key"]
            parts.append(f"""<section id="{key}">
<h3><a href="#{key}">{key}</a></h3>
<pre><code>{esc(row['signature'])}</code></pre>
<p>{esc(row["doc"])}</p>
<a class="src" href="{output_name(row['source'])}#L{row['line']}">{row['source']} · line {row['line']}</a>
</section>""")
    return "".join(parts)


class LocalLinks(HTMLParser):
    """Collect generated anchors and links, including links to source lines."""

    def __init__(self, page_name):
        super().__init__()
        self.name = page_name
        self.ids = set()
        self.links = []

    def handle_starttag(self, tag, attrs):
        for key, value in attrs:
            if key == "id":
                if value in self.ids:
                    raise ValueError(f"duplicate id in {self.name}: {value}")
                self.ids.add(value)
            if key in ("href", "src") and not urlsplit(value).scheme:
                self.links.append(value)


def verify_links(files):
    pages = {}
    for name in files:
        if name.endswith(".html"):
            parser = LocalLinks(name)
            parser.feed((OUT / name).read_text())
            parser.close()
            pages[name] = parser
    for name, page_info in pages.items():
        for href in page_info.links:
            parsed = urlsplit(href)
            dest = name
            if parsed.path:
                dest = posixpath.normpath(posixpath.join(posixpath.dirname(name), unquote(parsed.path)))
            if dest not in files or (parsed.fragment and
                    (dest not in pages or unquote(parsed.fragment) not in pages[dest].ids)):
                raise ValueError(f"broken output link in {name}: {href}")


def benchmark_view(linked):
    """Link each written report back to its own interactive tables."""
    tables = build_tables(linked)
    groups, reports = {}, {}
    for table in tables:
        label, key = esc(table["label"]), esc(table["key"])
        group = ("Byte strings" if label.startswith("bstr") else
                 "Perbase" if label.startswith("Perbase") else "Other libraries")
        groups.setdefault(group, []).append(f'<option id="{key}" value="{key}">{label}</option>')
        path = "bench/results/" + table["report"]
        target = posixpath.relpath("bench/results/index.html", posixpath.dirname(path))
        reports.setdefault(path, []).append(f'<a href="{target}#{key}">{label}</a>')
    options = "".join(f'<optgroup label="{g}">{"".join(rows)}</optgroup>' for g, rows in groups.items())
    template = (ROOT / "docs/results.html").read_text()
    view = template.replace('<select id="suite">', '<select id="suite">' + options)
    data = json.dumps(tables, ensure_ascii=False, separators=(",", ":"), allow_nan=False)
    view += '<script id="bench-data" type="application/json">' + data.replace("<", "\\u003c") + '</script>'
    view += '<script defer src="../../results.js"></script>'
    return view, reports


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    entries = list(api_entries())
    if {r["package"] for r in entries} != set(LIBS):
        raise ValueError("update the documentation navigation for the library set")
    keys = {r["key"] for r in entries}
    if len(keys) != len(entries):
        raise ValueError("duplicate public API name")
    assets = {"site.js", "site.css", "results.js", "icon.svg"}
    for asset in assets:
        shutil.copyfile(ROOT / "docs" / asset, OUT / asset)
    (OUT / "index.js").write_text("window.entries = " + json.dumps(entries) + ";\n")
    linked = set(PAGES)
    interactive, reports = benchmark_view(linked)
    page("api.html", "API reference", api_page(entries, linked), "api", len(entries))
    done = set()
    while linked - done:
        src = sorted(linked - done)[0]
        done.add(src)
        dest = output_name(src)
        if dest == src:
            (OUT / dest).parent.mkdir(parents=True, exist_ok=True)
            shutil.copyfile(ROOT / src, OUT / dest)
            continue
        if src.endswith(".md"):
            title, body = markdown(src, linked)
            if src == "bench/results/README.md":
                body = body.replace("<h2 ", interactive + "<h2 ", 1)
            if dest in reports:
                links = '<div class="explore"><strong>Explore</strong>' + "".join(reports[dest]) + "</div>"
                body = body.replace("</h1>", "</h1>" + links, 1)
            if PAGES.get(src) in LIBS:
                body = f'<a class="guide" href="../../api.html#{PAGES[src]}">API reference ↗</a>' + body
        else:
            title = src
            lines = (ROOT / src).read_text().splitlines()
            code = "\n".join(f'<span id="L{i}">{esc(line)}</span>' for i, line in enumerate(lines, 1))
            body = f'<h1 class="filename">{esc(src)}</h1><pre class="source"><code>{code}</code></pre>'
        page(dest, title, body, src, len(entries))
    verify_links({output_name(src) for src in done} | assets | {"api.html", "index.js"})
    print(f"{len(entries)} declarations, {len(done)} linked guides and files in {OUT / 'index.html'}")


if __name__ == "__main__":
    main()
