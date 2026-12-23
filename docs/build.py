#!/usr/bin/env python3
"""Build a portable documentation tree with no HTTP server or network requirement."""

import html
import json
import posixpath
import re
import shutil
import subprocess
import sys
from html.parser import HTMLParser
from pathlib import Path
from urllib.parse import unquote, urlsplit

from markdown_it import MarkdownIt

from results import build_tables

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "target/docs"
SITE = "https://sstadick.github.io/bloodverse/"
sys.path.insert(0, str(ROOT / "tools"))
from standalone import LIBRARIES as LIBS, archive

PACKAGES = {f"packages/{lib}/README.md": lib for lib in LIBS}
BINARIES = {}
for manifest in sorted((ROOT / "bins").glob("*/package.blood")):
    guide = manifest.with_name("README.md")
    heading = guide.read_text().splitlines()[0]
    if not heading.startswith("# "):
        raise ValueError(f"missing program name in {guide}")
    BINARIES[guide.relative_to(ROOT).as_posix()] = heading[2:]
GUIDES = {
    "docs/packages.md": "Use a package",
    "examples/README.md": "Examples",
    "docs/development.md": "Development",
    "bench/README.md": "Measurement methods",
}
PAGES = {
    "README.md": "Bloodverse",
    "bins/README.md": "Binaries",
    "bench/results/README.md": "Benchmarks",
    **PACKAGES, **BINARIES, **GUIDES,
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
            if href.startswith(SITE + "downloads/"):
                lib = Path(href).stem
                child.attrSet("download", f"{lib}.zip")
                child.attrSet("aria-label", f"Download {lib} workspace (ZIP)")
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
    if path in PACKAGES:
        html = html.replace('<p><a href="../../api.html#', '<p class="package-links"><a href="../../api.html#', 1)
    if report:
        # Keep headers visible while scrolling across the larger comparison tables.
        html = html.replace("<table", '<div class="report-table"><table').replace("</table>", "</table></div>")
    return title or path, html


def catalog(body):
    """Keep the GitHub introduction and catalog in sync with the landing page."""
    intro, example = body.split('<h2 id="try-a-package">', 1)
    example, packages = example.split('<h2 id="packages">', 1)
    intro = intro.replace('<a href="index.html">Documentation</a>', '<a href="#packages">Browse packages ↓</a>')
    intro = intro.replace("</a> ·", "</a>")
    return f"""<div class="hero">
<div>{intro}</div>
<div class="quick"><h2 id="try-a-package">{example}</div>
</div>
<div class="catalog-head">
<h2 id="packages">Packages <small id="package-count" aria-live="polite">{len(LIBS)}</small></h2>
<input hidden id="package-filter" type="search" aria-label="Filter packages" placeholder="Filter packages">
</div>
{packages.split('</h2>', 1)[1].replace('<table>', '<table class="catalog">', 1)}"""


def navigation(current, prefix):
    section = current.split("/")[0]
    if section in {"README.md", "packages"}:
        section = "packages"
    elif section in {"docs", "examples"}:
        section = "docs"
    tabs = [
        ("packages", "Packages", "index.html#packages"),
        ("api", "API", "api.html"),
        ("bins", "Binaries", "bins/index.html"),
        ("bench", "Benchmarks", "bench/results/index.html"),
        ("docs", "Guides", "docs/packages.html"),
    ]
    links = []
    for key, label, url in tabs:
        active = ' aria-current="location"' if section == key else ""
        links.append(f'<a href="{prefix}{url}"{active}>{label}</a>')
    links.append('<a href="https://github.com/sstadick/bloodverse">GitHub ↗</a>')
    sidebar = ""
    if current != "README.md" and section in {"packages", "bins", "docs"}:
        label, pages = {
            "packages": ("Packages", PACKAGES),
            "bins": ("Binaries", BINARIES),
            "docs": ("Guides", GUIDES),
        }[section]
        items = []
        for path, name in pages.items():
            active = ' aria-current="page"' if current == path else ""
            items.append(f'<a href="{prefix}{output_name(path)}"{active}>{esc(name)}</a>')
        sidebar = f'<aside><nav aria-label="{label}"><h2>{label}</h2>{"".join(items)}</nav></aside>'
    return "".join(links), sidebar


def page(name, title, body, current, count):
    prefix = "../" * name.count("/")
    nav, sidebar = navigation(current, prefix)
    if current == "README.md":
        body = catalog(body)
        page_title = "Bloodverse · Standalone packages for Blood"
    else:
        page_title = title + " · Bloodverse"
    out = OUT / name
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(f"""<!doctype html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>{esc(page_title)}</title>
<meta name="description" content="{esc(title)} · Blood libraries, examples, API documentation and benchmarks.">
<link rel="icon" type="image/svg+xml" href="{prefix}icon.svg">
<link rel="stylesheet" href="{prefix}site.css">
<script>try {{ if (localStorage.getItem("bloodverse-theme") === "light") document.documentElement.dataset.theme = "light" }} catch {{}}</script>
<script defer src="{prefix}index.js"></script>
<script defer src="{prefix}site.js"></script>
</head>
<body data-root="{prefix}" data-page="{esc(current)}">
<a class="skip" href="#content">Skip to content</a>
<header>
<div class="bar">
<a class="brand" href="{prefix}index.html"><img src="{prefix}icon.svg" width="20" height="24" alt="">Bloodverse</a>
<button id="menu" aria-expanded="false" aria-controls="nav">Menu</button>
<nav id="nav" aria-label="Main">{nav}</nav>
<div class="search">
<svg width="17" height="17" viewBox="0 0 24 24" aria-hidden="true" fill="none" stroke="currentColor" stroke-width="2"><circle cx="10" cy="10" r="7"/><path d="m16 16 6 6"/></svg>
<input id="query" type="search" aria-label="Search API" placeholder="Search API" autocomplete="off" aria-controls="results">
<kbd>/</kbd><div id="results" hidden></div>
</div>
<button id="theme" aria-label="Toggle light mode" aria-pressed="false" title="Toggle light mode">
<svg width="18" height="18" viewBox="0 0 24 24" aria-hidden="true" fill="none" stroke="currentColor" stroke-width="1.7">
<circle cx="12" cy="12" r="8.5"/><path d="M12 3.5a8.5 8.5 0 0 1 0 17z" fill="currentColor"/></svg>
</button>
</div>
</header>
<div class="layout">
{sidebar}
<main id="content">{body}</main>
</div>
<footer>
<a href="{prefix}docs/packages.html">Use a package</a>
<a href="{prefix}examples/index.html">Examples</a>
<a href="{prefix}docs/development.html">Development</a>
<a href="{prefix}api.html">{count} API entries</a>
<span>Blood 0.0.19 · <a href="{prefix}LICENSE.html">MIT</a></span>
</footer>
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
    for directory, entries in (("index.html", PACKAGES), ("bins/index.html", BINARIES)):
        base = posixpath.dirname(directory) or "."
        for path in entries:
            link = posixpath.relpath(output_name(path), base)
            if link not in pages[directory].links:
                raise ValueError(f"missing catalog entry for {path} in {directory}")
    for lib in LIBS:
        page_info = pages[f"packages/{lib}/index.html"]
        if f"../../downloads/{lib}.zip" not in page_info.links:
            raise ValueError(f"missing workspace link in the {lib} guide")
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
        group = table["category"]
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
        raise ValueError("each package needs a manifest and documented public API")
    keys = {r["key"] for r in entries}
    if len(keys) != len(entries):
        raise ValueError("duplicate public API name")
    assets = {"site.js", "site.css", "results.js", "icon.svg",
              "fonts/anton.woff2", "fonts/openmono.woff2",
              "fonts/anton-OFL.txt", "fonts/openmono-OFL.txt"}
    (OUT / "fonts").mkdir(exist_ok=True)
    for asset in assets:
        shutil.copyfile(ROOT / "docs" / asset, OUT / asset)
    (OUT / "downloads").mkdir(exist_ok=True)
    for lib in LIBS:
        dest = f"downloads/{lib}.zip"
        archive(lib, OUT / dest)
        assets.add(dest)
    (OUT / "index.js").write_text("window.entries = " + json.dumps(entries) + ";\n")
    linked = set(PAGES) | {"LICENSE", "NOTICE"}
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
        else:
            title = src
            lines = (ROOT / src).read_text().splitlines()
            code = "\n".join(f'<span id="L{i}">{esc(line)}</span>' for i, line in enumerate(lines, 1))
            body = f'<h1 class="filename">{esc(src)}</h1><pre class="source"><code>{code}</code></pre>'
        page(dest, title, body, src, len(entries))
    verify_links({output_name(src) for src in done} | assets | {"api.html", "index.js"})
    programs = "binary" if len(BINARIES) == 1 else "binaries"
    print(f"{len(LIBS)} packages, {len(BINARIES)} {programs}, {len(entries)} declarations, "
          f"{len(done)} linked guides and files in {OUT / 'index.html'}")


if __name__ == "__main__":
    main()
