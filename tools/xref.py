#!/usr/bin/env python3
"""Find code referencing an ASCII string (or a raw VA) in a 32-bit PE and disassemble around it.

usage: xref.py FILE (--str TEXT | --va HEX) [--before N] [--after N]
       xref.py FILE --dis HEXVA [--count N]
"""
import argparse, struct, sys
import pefile
from capstone import Cs, CS_ARCH_X86, CS_MODE_32

ap = argparse.ArgumentParser()
ap.add_argument("file")
ap.add_argument("--str")
ap.add_argument("--va")
ap.add_argument("--dis")
ap.add_argument("--count", type=int, default=40)
ap.add_argument("--before", type=lambda s: int(s, 0), default=0x40)
ap.add_argument("--after", type=lambda s: int(s, 0), default=0x60)
a = ap.parse_args()

pe = pefile.PE(a.file, fast_load=True)
base = pe.OPTIONAL_HEADER.ImageBase
data = pe.get_memory_mapped_image()
md = Cs(CS_ARCH_X86, CS_MODE_32)

def dis(va, n=None, size=None):
    off = va - base
    code = data[off: off + (size or 0x400)]
    for i, ins in enumerate(md.disasm(code, va)):
        if n is not None and i >= n:
            break
        print(f"  {ins.address:08x}: {ins.mnemonic} {ins.op_str}")

if a.dis:
    dis(int(a.dis, 16), a.count)
    sys.exit()

if a.str:
    needle = a.str.encode() + b"\0"
    targets = []
    i = data.find(needle)
    while i != -1:
        if i == 0 or data[i - 1] == 0:
            targets.append(base + i)
        i = data.find(needle, i + 1)
else:
    targets = [int(a.va, 16)]

text = [s for s in pe.sections if s.Characteristics & 0x20000000]
for t in targets:
    print(f"target {t:08x}")
    pat = struct.pack("<I", t)
    for s in text:
        lo, hi = s.VirtualAddress, s.VirtualAddress + s.Misc_VirtualSize
        j = data.find(pat, lo, hi)
        while j != -1:
            ref = base + j
            print(f"-- ref at {ref:08x}")
            # disassemble from a bit before; capstone may desync for a few insns
            dis(ref - a.before, size=a.before + a.after)
            j = data.find(pat, j + 1, hi)
