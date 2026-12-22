#!/usr/bin/env python3
"""
XGPU-B transplant patch for PrometheOS (Modxo .uf2/.bin, or OpenXenium / Xenium .bin)

PrometheOS carries its own copy of Cerbios (the "CERPUP" block). This script finds that block
by its layout, not by a fixed file offset, and applies the same transplant fixes as the Cerbios
patch scripts in this folder, moved to where the entries sit inside PrometheOS's Cerbios.
Every entry is checked before anything is written; if one doesn't match, nothing is saved.

Supported:   1.0 / 1.1, 1.2 / 1.3 and 1.4 boards with 64 MB stock or 128 MB OEM RAM,
             and 1.4 boards with 256 MB (8 Prehistoricman 256 Mbit modules).
Checked on:  PrometheOS 1.6.0 Modxo images (all boards) and the OpenXenium V25 image.

Usage:  python patch_prometheos.py <PrometheOS .uf2 or .bin> <board> <ram> [output]
        board: 1.0-1.1 | 1.2-1.3 | 1.4
        ram:   64 | 128 | 256        (256 is 1.4 only)
        (or run it with no arguments and it will ask)
"""
import hashlib, importlib.util, os, struct, sys

HERE = os.path.dirname(os.path.abspath(__file__))
UF2_MAGIC = (0x0A324655, 0x9E5D5157, 0x0AB16F30)
CERPUP_SIZE, CERPUP_TAG_OFF = 0x40000, 0x3FF92
GATE_PATTERN = bytes.fromhex("80fbd35b7212807dff00750c")   # cmp bl,0xD3 ... in the 2BL; byte 2 is the gate

SCRIPTS = {   # (board, ram) -> the Cerbios script whose fixes are used
    ("1.0-1.1", "64"):  "patch_64MB_v1.0-1.1.py",
    ("1.0-1.1", "128"): "patch_128MB_OEM_v1.0-1.1.py",
    ("1.2-1.3", "64"):  "patch_64MB_v1.2-1.3.py",
    ("1.2-1.3", "128"): "patch_128MB_OEM_v1.2-1.3.py",
    ("1.4", "64"):      "patch_64MB_stock.py",
    ("1.4", "128"):     "patch_128MB_OEM.py",
    ("1.4", "256"):     "patch_128MB_OEM.py",      # 256 MB uses the 1.4 128 MB values plus the 256 MB path
}

def fail(msg):
    print("ERROR: " + msg)
    if len(sys.argv) < 2: input("Press Enter to exit...")
    sys.exit(1)

# ---- Cerbios 3.1.0 offset -> PrometheOS Cerbios offset -------------------------------------
# PrometheOS's Cerbios has one entry inserted at 0x9B, three entries removed at 0xC08-0xC22, and its own
# RAM-size code where stock Cerbios's starts (0xDC1). Jumps to 0xDC1 go to PrometheOS's RAM-size dispatch.
def map_off(o):
    if o < 0x9B:  return o
    if o < 0xC08: return o + 9
    if o < 0xC23: raise ValueError("0x%X is in a block PrometheOS removed" % o)
    if o < 0xDC1: return o - 18
    if o == 0xDC1: return 0xDAF
    raise ValueError("0x%X is past the start of the RAM-size code" % o)

def translate(off, hx):
    e = bytearray.fromhex(hx)
    if e[0] in (8, 9):   # jne / jmp: relative target in the last dword, from the next entry
        target = off + 9 + struct.unpack("<i", e[5:9])[0]
        e[5:9] = struct.pack("<i", map_off(target) - (map_off(off) + 9))
    return bytes(e)

def ent(b, o): return b[o], struct.unpack("<II", b[o + 1:o + 9])

def load_patches(board, ram):
    path = os.path.join(HERE, SCRIPTS[(board, ram)])
    spec = importlib.util.spec_from_file_location("cerbios_patch", path)
    m = importlib.util.module_from_spec(spec); spec.loader.exec_module(m)
    return [(map_off(o), translate(o, old), translate(o, new), why) for o, old, new, why in m.PATCHES]

# ---- containers -----------------------------------------------------------------------------
def read_image(raw):
    if len(raw) >= 512 and len(raw) % 512 == 0 and struct.unpack("<I", raw[:4])[0] == UF2_MAGIC[0]:
        blocks = []
        for i in range(0, len(raw), 512):
            m0, m1, flags, addr, size = struct.unpack("<5I", raw[i:i + 20])
            if (m0, m1) != UF2_MAGIC[:2] or struct.unpack("<I", raw[i + 508:i + 512])[0] != UF2_MAGIC[2]:
                fail("damaged UF2 block %d" % (i // 512))
            blocks.append((i, addr, size))
        lo = min(a for _, a, _ in blocks); hi = max(a + s for _, a, s in blocks)
        flat = bytearray(hi - lo)
        for i, a, s in blocks: flat[a - lo:a - lo + s] = raw[i + 32:i + 32 + s]
        return "uf2", flat, (lo, blocks)
    return "bin", bytearray(raw), None

def write_image(kind, raw, flat, info):
    if kind == "bin": return bytes(flat)
    lo, blocks = info; out = bytearray(raw)
    for i, a, s in blocks: out[i + 32:i + 32 + s] = flat[a - lo:a - lo + s]
    return bytes(out)

def find_cerpup(flat):
    bases = []
    i = flat.find(b"CERPUP")
    while i >= 0:
        base = i - CERPUP_TAG_OFF
        if base >= 0 and base + CERPUP_SIZE <= len(flat): bases.append(base)
        i = flat.find(b"CERPUP", i + 1)
    if len(bases) != 1: fail("expected one PrometheOS Cerbios block, found %d" % len(bases))
    b = flat[bases[0]:bases[0] + CERPUP_SIZE]
    if ent(b, 0xDAF)[0] != 9 or ent(b, 0xDB8) != (3, (0x0F1002C0, 0x232)) or ent(b, 0xDC1) != (3, (0x0F1002C8, 0x232)):
        fail("PrometheOS's Cerbios block doesn't have the expected layout (not a supported PrometheOS build)")
    return bases[0]

# ---- patch ----------------------------------------------------------------------------------
def patch(b, board, ram):
    pl = load_patches(board, ram)
    if ram == "256":   # 1.4 Focus path goes straight to the 256 MB code; 256 MB pad values
        regs = {0x5CF: (0x0F00122C, 0xAAAAAAAA), 0x5F3: (0x0F001214, 0x68686868), 0x590: (0x0F0010B8, 0xDDDD0000)}
        out = []
        for o, old, new, why in pl:
            if o in (0x9BF, 0xA07):
                new = new[:5] + struct.pack("<i", 0xDB8 - (o + 9)); why += " (256 MB code)"
            if o in regs:
                new = b"\x03" + struct.pack("<II", *regs[o]); why = "0x%04X = %08X" % (regs[o][0] & 0xFFFF, regs[o][1])
            out.append((o, old, new, why))
        pl = out
        disp = ent(b, 0xDAF)[1][1]
        if disp != 0:   # Modxo builds skip the 256 MB code: run it
            pl.append((0xDAF, b[0xDAF:0xDB8], bytes([9]) + struct.pack("<Ii", 0, 0), "RAM-size dispatch runs the 256 MB code"))
    for o, old, new, why in pl:
        if b[o:o + 9] == new and old != new: fail("0x%04X is already patched - start from the original PrometheOS image" % o)
        if b[o:o + 9] != old: fail("unexpected bytes at 0x%04X - not a supported, unmodified PrometheOS image" % o)
    log = []
    for o, old, new, why in pl:
        b[o:o + 9] = new; log.append("  0x%04X  %s" % (o, why))
    clocks = [o for o in range(0xDAF, 0xF32, 9) if ent(b, o)[0] == 4 and ent(b, o)[1][0] == 0x8000036C]
    if len(clocks) != 4 or any(ent(b, o)[1][1] & 0xFFFFFF not in (0x330801, 0x230801) for o in clocks):
        fail("couldn't find PrometheOS's four RAM clock entries")
    for o in clocks:
        v = ent(b, o)[1][1]; b[o + 5:o + 9] = struct.pack("<I", (v & 0xFF000000) | 0x330801)
    log.append("  " + "/".join("0x%04X" % o for o in clocks) + "  RAM clock 133 MHz (0x330801), CPU 1400 MHz")
    if ram == "256":
        g = b.find(GATE_PATTERN)
        if g < 0 or b.find(GATE_PATTERN, g + 1) >= 0: fail("couldn't find the 256 MB calibration gate")
        b[g + 2] = 0xFF; log.append("  0x%05X  256 MB calibration table always used (gate D3 -> FF)" % (g + 2))
    return log

def main():
    a = sys.argv[1:]
    src = a[0] if a else input("Path to the PrometheOS .uf2 or .bin: ").strip().strip('"')
    board = a[1] if len(a) > 1 else input("Board (1.0-1.1, 1.2-1.3, 1.4): ").strip()
    ram = (a[2] if len(a) > 2 else input("RAM (64, 128, 256): ").strip()).upper().replace("MB", "")
    if (board, ram) not in SCRIPTS: fail("unsupported board/RAM: %s %s (256 MB is 1.4 only)" % (board, ram))
    if not os.path.isfile(src): fail("file not found: " + src)
    raw = open(src, "rb").read()
    kind, flat, info = read_image(raw)
    base = find_cerpup(flat)
    b = flat[base:base + CERPUP_SIZE]
    print("Found PrometheOS's Cerbios at 0x%X (%s)" % (base, kind))
    for line in patch(b, board, ram): print(line)
    flat[base:base + CERPUP_SIZE] = b
    out = write_image(kind, raw, flat, info)
    stem, ext = os.path.splitext(os.path.basename(src))
    dst = a[3] if len(a) > 3 else os.path.join(os.path.dirname(os.path.abspath(src)),
        "%s_XGPUB_v%s_%sMB%s" % (stem.replace(" ", "_"), board, ram, ext))
    open(dst, "wb").write(out)
    print("\nSaved: " + dst)
    print("MD5:   " + hashlib.md5(out).hexdigest())
    if len(sys.argv) < 2: input("Press Enter to exit...")

if __name__ == "__main__":
    main()
