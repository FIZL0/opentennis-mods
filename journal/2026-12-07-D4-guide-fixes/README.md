# D4 journal: MAKE-A-MOD.md guide fixes

Date: 2026-12-07. Task D4. Released game checked: OpenTennis v2.2.0.

## Did (in MAKE-A-MOD.md)

1. Added a line saying Hot Shots Tennis Rust and OpenTennis are the same game, and that the Mac download is Apple Silicon only (M1 and later).
2. The optional `--inspect` command no longer runs `hst`. It now has one line each:
   - Windows: opentennis.exe
   - Linux: opentennis
   - Mac: OpenTennis.app/Contents/MacOS/opentennis
3. Step 3 (Shape) now says to click Head, Ctrl+click Hair, and change them together.

Step 4 delete warning: no change needed. B1 had already replaced it with the safe behavior.

## Checks

- `gh release view -R FIZL0/opentennis` shows v2.2.0.
- Listed the Linux tar.gz, Windows zip and Mac dmg contents to confirm the program names.
- Blender 5.3.0 headless: Head alone scaled 1.3, versus Head and Hair together, in multi-object Edit Mode. Exported with tools/makemod.py and rendered with the released Linux v2.2.0 `--inspect --shot`. Head alone: bald. Together: hair kept.
- Menu names (Mods, Installed, Add mod, Reload, Remove, Character Selection) found in the game source at tag v2.2.0.
- Finding: the released game, run from a new folder, copies the player's settings and mod store token from ~/.local/share/hst next to itself, even with HOME set to a scratch folder. So R2's advice to set HOME is not enough. The token copy in scratch was deleted; originals untouched.

**Not verified**

- The Windows and Mac commands were not run. Names confirmed from the downloads only; no run on those machines this session.
- Clicking Head, then Ctrl+click Hair, in Blender's window by hand. The same selection was set by script.
- The in-game menus were not clicked. Names read from source.

Next: T1 publish check.
