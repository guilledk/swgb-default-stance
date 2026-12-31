# swgb-default-stance

Your military units start in **Defensive** stance instead of Aggressive, in **Star
Wars Galactic Battlegrounds: Expanding Fronts**. New troops hold their area instead
of chasing the first enemy they see across the map.

- Applies to every human player's military units.
- Computer players and Gaia keep the game's defaults.
- Workers, animals and buildings are unchanged.
- The stance buttons work as before, so you can still set any unit to Aggressive.

This is a small Python script that patches your own copy of the game. It makes a
backup first and can undo the change. No game files are included here.

> [!WARNING]
> **Multiplayer:** everyone in the game needs the same patched exe. A patched game
> goes out of sync with unpatched players.

## Requirements

- Expanding Fronts, with a `battlegrounds_x2.exe` that has this sha256:
  `d64e7f0ecc546c3bd833c5c6a7bc97b75ee74940d89b1cb22349b0ace0f3fc58`
- Python 3

If your exe is a different build, the script stops without changing anything.

Developed on Linux with the Steam version under Proton. **Not tested on Windows
yet**, though the script has nothing Linux-specific in it.

## Install

Close the game, then download this repository (*Code > Download ZIP*) and open a
terminal in its folder.

### Windows

In PowerShell, changing the path if your Steam library is elsewhere:

```powershell
py -m pip install pefile capstone
$exe = "C:\Program Files (x86)\Steam\steamapps\common\STAR WARS - Galactic Battlegrounds Saga\Game\battlegrounds_x2.exe"
py tools\patch.py $exe --check
py tools\patch.py $exe --apply
```

### Linux

```sh
python3 -m venv .venv && .venv/bin/pip install pefile capstone
exe="$HOME/.local/share/Steam/steamapps/common/STAR WARS - Galactic Battlegrounds Saga/Game/battlegrounds_x2.exe"
.venv/bin/python tools/patch.py "$exe" --check
.venv/bin/python tools/patch.py "$exe" --apply
```

With Nix, skip the first line and use
`nix-shell --run "python3 tools/patch.py '$exe' --check"`, then the same with `--apply`.

`--check` changes nothing. On an unpatched game it should list six places marked
`original`; after `--apply` they are marked `patched`. The backup is saved next to the
exe as `battlegrounds_x2.exe.before-default-stance`.

## Uninstall

Run the same command with `--revert`. It restores the exact original file.

Revert before you update Expanding Fronts. If an update replaces the exe, the patch is
gone, and the old backup no longer matches the new version.

## How it works

The script changes six instructions, one for each kind of military unit AI that
defaults to Aggressive, so that they call a small routine that checks who owns the
unit. The full notes are in [docs/how-it-works.md](docs/how-it-works.md), along with
the analysis scripts in `tools/`.

## License

[MIT](LICENSE)

This is an unofficial fan project, not affiliated with Lucasfilm, Disney or the
Expanding Fronts team.
