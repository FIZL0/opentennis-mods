# D7 — Guide: play straight onto a court, and a section on moves

MAKE-A-MOD.md now has a one-line command that starts a match with your mod's character on a court, with no menus.
It also has a new "Moves" section that explains switching all moves to another Donor and changing a single move in
Blender.

## What changed

- `MAKE-A-MOD.md`, "What you need": the moves bullet points at the new Moves section.
- `MAKE-A-MOD.md`, Step 3: the long "Change a move" paragraph is now a short "**Moves.**" pointer to `#moves`.
- `MAKE-A-MOD.md`, Step 5: a "Straight onto a court, no menus" part with the `--mod` / `--play` / `--court 4` command
  for Windows (PowerShell), Linux and Mac, and a note on `--windowed`. It also gives the `tools/makemod.py` command for
  people with Python and numpy, and warns that it reads the Donor from `mod.json`.
- `MAKE-A-MOD.md`, new "## Moves" section (between Step 5 and "If something goes wrong"):
  - "Switch all the moves: pick another Donor": the Donor menu, the by-hand `mod.json` route, and a table of the 14
    Donors with hip height and Starter folder.
  - "Change one move": five numbered steps in Blender, a table of move names, and the rules (names, length, looks
    only, takes, extras, Carol and Will, reloading). It ends with a link to the standard, section 6.

## Decisions

- "Donor", not "base character", as GLOSSARY.md says. "Move" for a whole move, "HST skeleton" for the rig.
- The commands use the release name `opentennis`, not the brief's `hst`. `hst` is the developer build; guide readers
  have the release.
- `--mod-test` is left out. opentennis F104 (mod test mode) had not landed on 2026-12-07; it is still open in the
  opentennis plan.
- The change steps say to delete the bone's keys, then pose. Loaded moves have a key on every frame, so a single
  posed frame would change only 1/60 s.
- The table gives hip height as the size, since that is what the Donor menu sets the rig to.

## Found

- `tools/makemod.py` run from a terminal ignores the Donor picked in the .blend. It keeps the donor in `mod.json`,
  while the add-on's export writes the menu's pick. The guide warns about this in the Python note. A follow-up is
  filed.
- A copied action has Fake User off. The guide says to click the shield icon, or Blender drops the copy on save.

## Checks run

- Followed both changes on copies of `examples/starter`, in Blender 5.3 headless, with the add-on zip installed.
- Donor menu set to Lola, then export. Load donor's moves, then deleted the keys of `Bip01LUpperArm` and keyed one
  new pose in `sh_f_t`, `sh_serve_ad00`, `sh_serve_up00` and `mo_ad00`. Copied `sh_f_t` with `racket` = False, then
  exported. `motions.glb` held `mo_ad00`, `sh_f_t`, `sh_f_t.1`, `sh_serve_ad00` and `sh_serve_up00`.
- Each mod folder loaded in the released game v2.2.0 (Linux x86_64) with `--mod DIR --play --court 4`, as 1P.
- The by-hand `mod.json` route (`donor`, `base` and `ai_row` set to 10, Lola) gave the same picture as the Donor menu.
- `makemod.py MODEL.blend --out DIR` wrote the mod folder.

Pictures (in this folder):

- `play_switched_lola.png`: the Starter with Lola as Donor, playing as 1P; the character is taller.

  ![Starter with Lola as Donor, 1P](play_switched_lola.png)

- `play_changed_move.png`: the changed serve stance, with the left arm held out.

  ![Changed serve stance, left arm held out](play_changed_move.png)

## Not verified

- The Blender steps were not done by a person in a Blender window. The key, box-select and delete in the Timeline,
  Ctrl+Tab, the copy and shield buttons, and the Custom Properties panel's place were done or inspected through
  Python only, headless.
- The Windows and Mac commands. Only Linux was run.
- Courts other than 4 and 11 were not run. The changed-move mod also loaded with `--court 11 --windowed`, but the
  screenshot tool sets its own window, so `--windowed`'s own effect was not seen.
- The shots show the serve stance, not the changed forehand or its take.
- The `voice` extra was not tried.

Next: add --mod-test to the guide's play command once opentennis's mod test mode lands.
