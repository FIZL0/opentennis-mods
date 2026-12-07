# D2: README.md brought up to date

Rewrote the stale parts of README.md: mod loading, a new "Make your own mod" section, Layout, Requirements, the Open
Tee 1 leftovers and the Status counts.

How the facts were checked:

- Counts: `out/rerig/*/check.txt` in the main checkout (192 + 30 + 22 + 217 = 461 lines, all `PASS`) and the folders in
  `out/mods/` (80 characters, 16 courts, 12 umpires, Bigger Chief).
- Open Tee 2 has 21 characters; 22 is its model count (Gloria has two).
- scipy: grepped the imports. Only `tools/oob2gltf/` and `export_getagrip_umpire_previews.py` use it.
- Open Tee 1: not built since 2026-10-16 (`notes/opentee.md`), and `build.sh` has no disc ID for it.
- The store index workflow runs every 5 minutes, not hourly as the task said. The scripts' docstrings still say
  hourly: filed as D3.

Failed attempts: none.

**Not verified**

- "HST loads mods from `mods/`, Add mod, `--mod`, and has a mod store" comes from the HST repo's docs and journals;
  the game was not run.
- The `makemod.py` commands were not run on a model here (only `--help`); F1's tests cover them.
- Status bullets: every character mod has stats, `ai_row`, `motions.glb` and a racket, and only Anya and Wendy are
  outside the expert band (read from `out/mods/*/mod.json`); `package.py` still runs the edge clamp. The stat values,
  racket uniqueness and head shrink were not re-measured.
