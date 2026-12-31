#!/usr/bin/env python3
"""Human players' military units start in Defensive stance (SWGB: Expanding Fronts).

Patches battlegrounds_x2.exe in place. A unit's starting stance is set in its
unit-AI constructor by `mov byte [esi+0x169], imm8` (0 Aggressive, 1 Defensive,
2 Stand Ground, 3 No Attack; esi = the AI object). At each military AI class's
Aggressive fallback the 7-byte instruction becomes `call cave; nop; nop`. The cave
sets Defensive when the unit's owner is a human player, and the original
Aggressive otherwise:

    AI+0x4        -> unit
    unit+0x18     -> owner player
    player+0xa0   player number (0 = Gaia)
    player+0xa4   player type byte (3 = computer; the AI is created only for 3)

The decision uses only game state that every machine in a multiplayer game shares.
Stance buttons are untouched, so any unit can still be set to Aggressive by hand.
Every original byte is checked before anything is written.

usage: patch.py EXE (--check | --apply | --revert)
"""
import argparse, shutil, struct, sys
from pathlib import Path
import pefile
from capstone import Cs, CS_ARCH_X86, CS_MODE_32

ORIG = bytes.fromhex("c686690100" "0000")  # mov byte [esi+0x169], 0

# (VA of the instruction, which AI it is)
SITES = [
    (0x5B6E48, "generic combat units (troopers, mechs, aircraft, ships, bounty hunters...)"),
    (0x5B487E, "Jedi / Sith (classes 50, 51)"),
    (0x5B5D4E, "transports and anti-air troopers (classes 17, 59)"),
    (0x5B56BE, "classes 12, 45"),
    (0x5B8151, "heavy-weapon classes 34, 36 (the rest of that AI is already Defensive)"),
    (0x5B1E9F, "campaign heroes (class 46)"),
]

# Free space in the exe's existing executable .patch section (used up to 0x7b31b7,
# virtual size ends at 0x7b3400; efpatch.dll refers to nothing past 0x7b3199).
CAVE_VA = 0x7B3300
CAVE = bytes.fromhex(
    "50"                    # push eax
    "8b4604"                # mov eax, [esi+4]          ; unit
    "85c0" "7422"           # test eax, eax ; jz agg
    "8b4018"                # mov eax, [eax+0x18]       ; owner player
    "85c0" "741b"           # test eax, eax ; jz agg
    "83b8a000000000" "7412" # cmp dword [eax+0xa0], 0 ; je agg   (Gaia)
    "80b8a400000003" "7409" # cmp byte [eax+0xa4], 3  ; je agg   (computer)
    "c68669010000" "01"     # mov byte [esi+0x169], 1   ; Defensive
    "58" "c3"               # pop eax ; ret
    "c68669010000" "00"     # agg: mov byte [esi+0x169], 0 ; original Aggressive
    "58" "c3"               # pop eax ; ret
)

ap = argparse.ArgumentParser()
ap.add_argument("exe", type=Path)
g = ap.add_mutually_exclusive_group(required=True)
g.add_argument("--check", action="store_true")
g.add_argument("--apply", action="store_true")
g.add_argument("--revert", action="store_true")
a = ap.parse_args()

pe = pefile.PE(str(a.exe), fast_load=True)
base = pe.OPTIONAL_HEADER.ImageBase
sec = next(s for s in pe.sections if s.Name.rstrip(b"\0") == b".patch")
if not (sec.VirtualAddress + base <= CAVE_VA and CAVE_VA + len(CAVE) <= base + sec.VirtualAddress + sec.Misc_VirtualSize):
    sys.exit("refusing: cave is not inside the .patch section")
off_of = lambda va: pe.get_offset_from_rva(va - base)
buf = bytearray(a.exe.read_bytes())

def hooked(va):
    rel = CAVE_VA - (va + 5)
    return b"\xe8" + struct.pack("<i", rel) + b"\x90\x90"

cave_off = off_of(CAVE_VA)
cave_now = bytes(buf[cave_off: cave_off + len(CAVE)])
cave_state = "ours" if cave_now == CAVE else "empty" if set(cave_now) <= {0, 0xCC} else "OTHER"
print(f"cave {CAVE_VA:#x} (file {cave_off:#x}): {cave_state}")
bad = cave_state == "OTHER"
states = []
for va, what in SITES:
    off = off_of(va)
    cur = bytes(buf[off: off + 7])
    st = "original" if cur == ORIG else "patched" if cur == hooked(va) else "UNEXPECTED"
    bad |= st == "UNEXPECTED"
    states.append(st)
    print(f"{va:#x} (file {off:#x}) {st:10} {what}")
if "patched" in states and cave_state != "ours":
    bad = True
    print("sites are patched but the cave is missing")
if bad:
    sys.exit("refusing: this is not the expected battlegrounds_x2.exe build or patch state")

if a.check:
    md = Cs(CS_ARCH_X86, CS_MODE_32)
    print("cave code:")
    for ins in md.disasm(CAVE, CAVE_VA):
        print(f"  {ins.address:08x}: {ins.mnemonic} {ins.op_str}")
    sys.exit(0)

if a.apply:
    if all(s == "patched" for s in states):
        print("already patched")
        sys.exit(0)
    backup = a.exe.with_name(a.exe.name + ".before-default-stance")
    if not backup.exists():
        shutil.copy2(a.exe, backup)
        print(f"backup: {backup}")
    buf[cave_off: cave_off + len(CAVE)] = CAVE
    for (va, _), st in zip(SITES, states):
        if st == "original":
            o = off_of(va)
            buf[o: o + 7] = hooked(va)
    a.exe.write_bytes(buf)
    print(f"patched {states.count('original')} site(s)")
else:
    if all(s == "original" for s in states) and cave_state == "empty":
        print("already original")
        sys.exit(0)
    for (va, _), st in zip(SITES, states):
        if st == "patched":
            o = off_of(va)
            buf[o: o + 7] = ORIG
    # restore the cave's original filler (zeros or int3) from the backup when there is one
    backup = a.exe.with_name(a.exe.name + ".before-default-stance")
    if backup.exists():
        orig = backup.read_bytes()[cave_off: cave_off + len(CAVE)]
        if orig == CAVE or not set(orig) <= {0, 0xCC}:
            sys.exit("refusing: backup's cave area is not empty filler")
    else:
        orig = bytes(len(CAVE))
    buf[cave_off: cave_off + len(CAVE)] = orig
    a.exe.write_bytes(buf)
    print(f"reverted {states.count('patched')} site(s)")
