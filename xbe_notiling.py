#!/usr/bin/env python3
"""
xbe_notiling.py - turn off D3D tile regions in an original Xbox XBE.

Works around the tiled-surface artifacts seen with 256 Mbit RAM modules.
It finds the XDK D3D routine that marks a tile region valid
("or eax,3 / jmp +3 / or eax,1") and clears the valid bit, so surfaces are
stored linearly. It then recalculates every section's SHA-1 digest so the
XBE loads like the original.

Usage:
    python xbe_notiling.py default.xbe              -> writes default_notiling.xbe
    python xbe_notiling.py default.xbe out.xbe

The input file is never modified.
"""
import hashlib
import struct
import sys

SIG = bytes.fromhex("83c803eb0383c801")      # or eax,3 / jmp short +3 / or eax,1


def u32(d, o):
    return struct.unpack_from("<I", d, o)[0]


def sections(d):
    base = u32(d, 0x104)
    out = []
    for i in range(u32(d, 0x11C)):
        h = u32(d, 0x120) - base + i * 56
        flags, va, vs, ra, rs, name_va = struct.unpack_from("<IIIIII", d, h)
        name = bytes(d[name_va - base:name_va - base + 16]).split(b"\0")[0].decode("latin1")
        out.append((name, h, ra, rs))
    return out


def main():
    if len(sys.argv) < 2:
        print(__doc__)
        sys.exit(1)
    src = sys.argv[1]
    dst = sys.argv[2] if len(sys.argv) > 2 else src.rsplit(".", 1)[0] + "_notiling.xbe"
    d = bytearray(open(src, "rb").read())
    if d[:4] != b"XBEH":
        sys.exit("Not an XBE file.")

    secs = sections(d)
    # check the file uses the standard section digest, so our rewrite is valid
    for name, h, ra, rs in secs:
        if hashlib.sha1(struct.pack("<I", rs) + bytes(d[ra:ra + rs])).digest() != bytes(d[h + 0x24:h + 0x38]):
            print(f"Warning: section {name} digest did not match before patching (file already modified?).")

    hits = []
    for name, h, ra, rs in secs:
        i = d.find(SIG, ra, ra + rs)
        while i >= 0:
            hits.append((name, i))
            i = d.find(SIG, i + 1, ra + rs)
    if not hits:
        sys.exit("D3D tile routine not found (game may use an unusual D3D build). Nothing written.")
    if len(hits) > 1:
        print(f"Note: found {len(hits)} matches; patching all: {[(n, hex(o)) for n, o in hits]}")

    for name, o in hits:
        d[o + 2] = 0x02          # or eax,3 -> or eax,2  (keep bit 1, drop valid bit 0)
        d[o + 7] = 0x00          # or eax,1 -> or eax,0
        print(f"Patched tile-valid bits in section {name} at file offset {hex(o)}")

    for name, h, ra, rs in secs:
        d[h + 0x24:h + 0x38] = hashlib.sha1(struct.pack("<I", rs) + bytes(d[ra:ra + rs])).digest()

    open(dst, "wb").write(d)
    print(f"Wrote {dst}")


if __name__ == "__main__":
    main()
