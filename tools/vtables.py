#!/usr/bin/env python3
"""List vtables in a 32-bit PE and show the function in one slot of each.

A vtable start is taken to be any data address that a constructor stores into an
object: `mov dword [reg], imm32` (encoded c7 0x /c7 4x), whose first entries point
into the code section.

usage: vtables.py FILE [--slot N] [--insns K]
Prints: vtable VA, the slot's target and its first instructions.
"""
import argparse, re, struct
import pefile
from capstone import Cs, CS_ARCH_X86, CS_MODE_32

ap = argparse.ArgumentParser()
ap.add_argument("file")
ap.add_argument("--slot", type=lambda s: int(s, 0), default=7)
ap.add_argument("--insns", type=int, default=6)
a = ap.parse_args()

pe = pefile.PE(a.file, fast_load=True)
base = pe.OPTIONAL_HEADER.ImageBase
img = pe.get_memory_mapped_image()
md = Cs(CS_ARCH_X86, CS_MODE_32)
text = next(s for s in pe.sections if s.Characteristics & 0x20000000)
tlo, thi = text.VirtualAddress, text.VirtualAddress + text.Misc_VirtualSize

def is_code(va):
    return tlo <= va - base < thi

starts = set()
# c7 00..07 imm32 : mov dword [reg], imm32  (no displacement; esp/ebp forms excluded)
for m in re.finditer(rb"\xc7[\x00-\x03\x06\x07](....)", img[tlo:thi], re.S):
    v = struct.unpack("<I", m.group(1))[0]
    off = v - base
    if 0 <= off < len(img) - 4 * (a.slot + 1) and not is_code(v):
        if all(is_code(struct.unpack_from("<I", img, off + 4 * k)[0]) for k in range(a.slot + 1)):
            starts.add(v)

for v in sorted(starts):
    tgt = struct.unpack_from("<I", img, v - base + 4 * a.slot)[0]
    code = img[tgt - base: tgt - base + 64]
    ins = "; ".join(f"{x.mnemonic} {x.op_str}" for _, x in zip(range(a.insns), md.disasm(code, tgt)))
    print(f"{v:08x} slot{a.slot}={tgt:08x}: {ins}")
