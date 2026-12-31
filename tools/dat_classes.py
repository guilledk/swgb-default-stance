#!/usr/bin/env python3
"""Heuristically list (class, unit id, internal name) from a Genie .dat (SWGB).

The .dat is raw-deflate compressed. Each unit record starts with
  u8 type, u16 name_len, i16 id, u16 lang_name, u16 lang_creation, i16 class, ...
and its internal name string appears a fixed distance later. Find that distance
statistically, then dump every unit header found with it.

usage: dat_classes.py GENIE.DAT [--offset N]
"""
import struct, sys, zlib, re, collections

path = sys.argv[1]
raw = open(path, "rb").read()
data = zlib.decompress(raw, -15)

TYPES = {10, 20, 25, 30, 40, 50, 60, 70, 80}
names = [(m.start(), m.group()) for m in re.finditer(rb"[A-Za-z0-9_\-\. ]{4,40}\x00?", data)]

def header_ok(h, n):
    if h < 0 or data[h] not in TYPES:
        return False
    nl, uid = struct.unpack_from("<Hh", data, h + 1)
    return nl in (n, n + 1) and 0 <= uid < 3000

if len(sys.argv) > 3 and sys.argv[2] == "--offset":
    off = int(sys.argv[3])
else:
    votes = collections.Counter()
    for pos, s in names[:200000]:
        n = len(s.rstrip(b"\0"))
        for d in range(20, 400):
            if header_ok(pos - d, n):
                votes[d] += 1
    off = votes.most_common(1)[0][0]
    print("# offset votes:", votes.most_common(5), file=sys.stderr)

rows = {}
for pos, s in names:
    name = s.rstrip(b"\0")
    h = pos - off
    if header_ok(h, len(name)):
        uid = struct.unpack_from("<h", data, h + 3)[0]
        cls = struct.unpack_from("<h", data, h + 9)[0]
        rows.setdefault(uid, (cls, name.decode()))  # first civ wins
for uid in sorted(rows):
    cls, name = rows[uid]
    print(f"{cls}\t{uid}\t{name}")
