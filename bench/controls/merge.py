#!/usr/bin/env python3
"""Isolate the string comparison, copy and column layout choices in Perbase merge-adjacent."""

from build import build, change

MERGE = "bins/perbase/merge.blood"


def bstr(work):
    change(work, MERGE, "std.bytes.eq(run.name, name)", "bstr.equal(run.name, name)")


def two_writes(work):
    change(work, MERGE, "        run.needs_format = !row.push_plain(mut out)", r"""        if row.plain_bytes() is .Some(data) {
            out.push_bytes(data)
            out.push_byte('\n')
            run.needs_format = false
        }""")


def mapped(work):
    change(work, MERGE, """        if simple {
            add(mut run, row, Columns {}, true, mut out, write)?
        } else {
            add(mut run, row, cols, false, mut out, write)?
        }""", "        add(mut run, row, cols, simple, mut out, write)?")


def main():
    for name, edit in [("control", lambda work: None), ("bstr", bstr),
                       ("writes", two_writes), ("mapped", mapped)]:
        build("perbase.main", "merge-" + name, edit)


if __name__ == "__main__":
    main()
