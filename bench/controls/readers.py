#!/usr/bin/env python3
"""Build isolated BAM reader controls for the stage benchmark."""

from build import build, change


def use_bstr(work):
    change(work, "packages/seqair/record.blood",
           """            // Search in the record's coordinate system. End is the miss sentinel.
            let stop = if at < s.len() && s.len() - at <= 32 && s.len() >= 32 {
                let i = s.len() - 32
                let mask = (std.simd.u8x32.load(s, i) == 0).bitmask() & (~0u32 << (at - i).to_u32())
                i + mask.trailing_zeros().to_u64()
            } else { std.bytes.find_byte(s, at, s.len(), 0) }""",
           """            let found = bstr.find_byte(s[at..], 0)
            let stop = if found < 0 { s.len() } else { at + found.to_u64() }""")
    change(work, "packages/seqair/record.blood", "!valid_name(s, cigar)",
           "s[cigar - 1] != 0 || bstr.find_byte(s[32..cigar - 1], 0) >= 0")


def omit_hint(work):
    change(work, "packages/bgzf/block.blood", "expected, mut out, expected)", "expected, mut out)")


def automatic_inlining(work):
    for package, name, funcs in [
        ("bgzf", "reader", ["pub fn Reader.tell", "pub fn Reader.buffer", "pub fn Reader.consume"]),
        ("seqair", "reader", ["pub fn Records.next", "priv fn frame_size"]),
        ("seqair", "record", ["priv fn tags", "priv fn scan_tags", "priv fn parse_body", "pub fn parse_record"]),
    ]:
        for func in funcs:
            change(work, f"packages/{package}/{name}.blood", "@inline(always)\n" + func + "(", func + "(")


def main():
    for name, edit in [("clean", lambda work: None), ("bstr", use_bstr),
                       ("nohint", omit_hint), ("auto", automatic_inlining)]:
        build("stages.main", "stages-" + name, edit)


if __name__ == "__main__":
    main()
