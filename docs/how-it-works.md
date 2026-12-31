# How it works

Addresses are for the `battlegrounds_x2.exe` with sha256
`d64e7f0ecc546c3bd833c5c6a7bc97b75ee74940d89b1cb22349b0ace0f3fc58`.

## Where the stance comes from

- A unit's stance is a byte at `+0x169` in its unit-AI object:
  0 Aggressive, 1 Defensive, 2 Stand Ground, 3 No Attack.
  The setter is `0x41eab0` (used by the stance buttons; not patched). The stance →
  name function is `0x41eb20`.
- The base AI constructor `0x418320` stores the unit at `AI+0x4` and sets stance 3.
  Each AI subclass constructor then sets its own default.
- `0x55d45e` creates the AI object with a switch on unit class (`master+0x1e`):
  index table `0x55d894` (`class - 1`), jump table `0x55d858`. The default case
  calls `0x5b6af0`, the generic combat AI that most military classes use.
- `0x5b6af0` picks the stance: Stand Ground for some class-47 units, No Attack
  for unit 0x4d7 (EF hooks this check at `0x5b6df2` to use its own list), No Attack
  for classes 57 and 2, Defensive if the unit's master flag `+0x1c1` is set.
  Otherwise it falls back to Aggressive at `0x5b6e48`.
- The other patched Aggressive fallbacks: Jedi `0x5b487e`, classes 17/59
  `0x5b5d4e`, 12/45 `0x5b56be`, heavy-weapon classes 34/36 `0x5b8151`, heroes
  `0x5b1e9f`. Workers, animals, buildings and power-ups are left alone.
- Players: `unit+0x18` is the owner. `player+0xa0` is the player number (0 = Gaia,
  see the "Player %d:" debug print at `0x5d33a0`). `player+0xa4` is the player type
  byte. The player constructor creates the computer AI (`player+0x1dd0`) only when
  it is 3. That same debug print shows "Computer Player" or "Human Player" based on
  that AI pointer.

## The patch

Each fallback `mov byte [esi+0x169], 0` (7 bytes) becomes `call 0x7b3300; nop; nop`.
The code at `0x7b3300` sits in unused space in the exe's existing executable
`.patch` section (that section is used up to `0x7b31b7` and its virtual size ends at
`0x7b3400`; `efpatch.dll` refers to nothing past `0x7b3199`):

```asm
push eax
mov  eax, [esi+4]          ; unit
test eax, eax / jz agg
mov  eax, [eax+0x18]       ; owner player
test eax, eax / jz agg
cmp  dword [eax+0xa0], 0   ; Gaia
je   agg
cmp  byte  [eax+0xa4], 3   ; computer
je   agg
mov  byte [esi+0x169], 1   ; human: Defensive
pop eax / ret
agg: mov byte [esi+0x169], 0   ; original Aggressive
pop eax / ret
```

EF's `efpatch.dll` detours near two of the constructors (`0x5b6df2`, `0x5b6230`).
Both detours return before the stance write, and none overlaps a patched site.

## Tools

- `tools/patch.py`: the patcher.
- `tools/xref.py`: find code that references a string or address, or disassemble at an address.
- `tools/vtables.py`: list vtables (from constructor stores) and the function in one slot.
- `tools/dat_classes.py`: list (class, unit id, internal name) from `genie_x2.dat`.
- `shell.nix`: radare2, plus Python with capstone and pefile.
