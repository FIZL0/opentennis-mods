# F8 — Donor's moves in Blender

With a Donor picked in the add-on, you can now load that HST character's own moves into Blender from your Hot Shots Tennis (USA) disc image. You can change any of them and export the changed ones into the mod. Moves you don't change stay as the donor plays them.

Nothing from the disc is committed, and nothing from it goes into a mod except the moves you change.

![The viewer playing sh_f_t: the plain Starter on the left, the changed one on the right](viewer_sh_f_t_before_after.png)

![Cody's Starter in a match, serving, with the plain moves](play_plain.png)

![Cody's Starter in a match, serving, with the changed moves: arm out, head tilted](play_moves.png)

## What changed

- The add-on (`tools/blender/hst_mod_addon.py`) has a new button, "Load donor's moves", in the 3D View sidebar, tab "HST mod". It asks once for your disc image and keeps the path in the add-on's preferences. It then puts each of the donor's 48 moves on `Starter_Rig` as a Blender action, named as the standard names them (`re_gu`, `sh_f_t`, `mo_run_f`, ...). The face from the `.MOR` file goes on the Starter's shape keys, in the same action, in a second slot.
- A "Move" menu in the same tab plays one move, rig and face.
- The scene is set to 60 fps. Game frame f is Blender frame f, counted from 0.
- On export (File > Export > HST mod, and `tools/makemod.py` on a saved .blend), every action that differs from what was loaded goes into the mod's `motions.glb`. Unchanged moves are left out.
- `motions.glb` is at 60 Hz and is never shorter than the donor's clip. The last pose is held to fill it.
- A take is named `NAME.1`. Blender's copy `NAME.001` is exported as `NAME.1`. A take whose motion is unchanged brings that motion along, because the game refuses a take without it.
- The action's custom properties `racket=False` and `voice=K` become the clip's extras. The face goes on a mesh-less node called `face`.
- `mod.json` gets `"motions": "motions.glb"` and a `motions_why` that names the changed moves.
- The costume `.glb` is now exported in rest pose and without actions (glTF `export_animations` off). A move left playing is no longer taken for the rest pose. 48 actions also don't bloat or slow the export.
- New files:
  - `tools/hst_disc.py`: plain Python and numpy. It reads the ISO 9660 file system, the `xe` archives (LZ and Huffman, as `tools/unxb` does), the MDL node tree, ANI2 and MOR. It samples them the way the game draws them, following `hst-sim` `pose.rs` `sample_drawn` and `face.rs`. Run `python3 tools/hst_disc.py ISO N` to list character N's moves.
  - `tools/blender/hst_motions.py`: load, fingerprint, changed, bake, play.
  - `tools/mod_motions.py`: writes `motions.glb` in the costume's own terms from the bake, the way `tools/rerig/motions.py` does. It also has `check()`, which checks names, takes, length and face weights (-2 to 2).
  - `tests/test_motions.py`.
- `tools/makemod.py`: `export_open_blend` exports the costume in rest pose without actions. It writes the changed moves beside the `.glb`. `make()` turns them into `motions.glb` and checks it. The three new files are in the add-on zip.
- `hst_mod_addon.zip` was rebuilt.
- `GLOSSARY.md`: added "Motion".

## Decisions

- The button says "Load donor's moves", not "Load base character's moves" as the brief said. GLOSSARY.md lists "base character" under Avoid for Donor.
- The disc is read in plain Python, not with `fore2gltf` or `unxb` (Rust). The add-on runs inside Blender, and a modder there has no Rust toolchain. The reader follows the same opentennis code. Its export matches `fore2gltf` to 2e-6 for rotations and positions, and to 5e-8 for face weights, on characters 3, 6 and 7.
- Rotations are normalised quaternions, as `fore2gltf` bakes them. The game's own raw squad between far-apart keys gives a shorter quaternion. That is no rotation a Blender rig can hold.
- A move counts as changed when a fingerprint of its keys differs from the one stored when it was loaded. The fingerprint covers the values, handles, interpolation, modifiers, and the racket and voice properties.
- Loading again replaces only the moves that are still as on the disc. Changed ones are kept, and the add-on says which. To get the disc's version back, delete the action.
- The face goes in the same action as the body (Blender 4.4+ action slots), so one action is one move. The loader therefore needs Blender 4.4 or newer, and says so on older versions.
- `motions.glb` is checked by `tools/mod_motions.py check`, and `tools/rerig/check.py` now takes a `motions.glb` too (a file with clips and no skin) and runs that check. `makemod` refuses the mod on a FAIL.
- Moves from another Donor than the mod's (the Donor was changed after loading): `makemod` gives a WARN and says what to do.
- The four reactions (`re_gu`, `re_di` and their `_set` forms) may be shorter than the donor's, as standard §6 allows, so the check lets them be. The export still pads every changed move, reactions too, to at least the donor's length.
- "The racket/face/voice extras kept": HST's own clips on the disc carry no racket or voice extras, so there are none to copy. The ones a modder sets on an action (custom properties `racket` = False, `voice` = K) go into the clip, and the face goes along.
- A copy of a move left as it is (an unedited `sh_f_t.001`) is left out: it would play exactly as the move.
- Two actions that are both take 1 (`sh_f_t.001` and `sh_f_t.1`) are exported as take 1 and take 2, so no two clips share a name; the check refuses two clips with one name.
- The costume is now exported in its rest pose and without actions for every mod, not only for mods with changed moves: a move left playing would otherwise be taken for the rest pose.

## What failed on the way

- The first comparison with `fore2gltf` was 0.14 off on a few frames of the serve's right upper arm. The cause was unnormalised quaternions (see the decision above). After normalising, the difference is 2e-6.
- A test asked Ashley's won-point face for `blink_eye`, but Ashley's `re_gu` has none. The test now asks for `joy_eye` and `joy_mouth`.
- A test run once saw a 60-frame clip and it looked short. It was right: Cody's `sh_f_t` is 60 frames. The 82 frames compared were Kaito's.

## Checks run

- `tests/test_motions.py`: 12 passed in 47 s. It finds the disc as `$HST_ISO`, or else an `.iso` under `iso/` of the checkout or of the repo's main checkout. It skips if there is none.
  - It loads the moves for Ashley (`examples/starter`) and Cody (`examples/starter_cody`) through the installed add-on zip.
  - On Cody it turns the head in `re_gu` and exports. `motions.glb` holds just `re_gu`, and `mod_motions.check` is OK. `check.py` on the costume gives no WARN or FAIL. The feet, hands, hips and racket are where the disc's `re_gu` puts them, within 1 mm, while the head is turned. The face goes along. `makemod` on the saved .blend gives the same `motions.glb`.
  - On Ashley, unchanged: no `motions.glb` and no "motions" in `mod.json`.
  - On Ashley, with `sh_f_t` changed, a Blender copy `sh_f_t.001` without the racket and another copy named `sh_f_t.1`: `motions.glb` holds `sh_f_t`, `sh_f_t.1` and `sh_f_t.2`, the take from `sh_f_t.001` has the extra `racket` false, and `check.py` passes the `motions.glb`.
  - The disc's skeletons match `hst_bodies.json` within 1 mm.
  - A file that is not the disc is refused, with a plain message.
  - The check's FAIL cases: shorter than the donor's clip, a take without its motion, a bad take number, an unknown name, and a face weight past 2.
- Round trip by hand: an unchanged `re_gu`, forced through the export, lands within 0.01 mm of the disc's joint positions. Loading puts the rig's joints within 0.01 mm of the disc's. 48 moves load in about 3 s.
- In the game, with `tools/shot.sh` from opentennis and the HST disc: a demo of Cody's Starter with 9 moves changed. The left arm is out, and the head is tilted in `sh_f_t` and in the ready and serve stances.
  - `--mod DIR --motion 16 --shot-at 3` (the character viewer playing `sh_f_t`): left is the plain Starter, right is the changed one. This is the first picture above.
  - `--mod DIR --play --shot-at 8` with `HST_WEATHER=0`: the plain and the changed Starter. The changed one shows 1P at the bottom right, in the serve stance, with the arm out and the head tilted. These are the second and third pictures above.
- `python3 -m pytest -q tests`: 83 passed in 2 min 15 s, before the review fixes; after them `tests/test_motions.py` 13 passed, and `agent-runner done` ran the whole gate again.

## Not verified

- The sidebar button, the Move menu and the file picker in a Blender window, used by a person. These were checked headless only: the tests call the operator with the disc path.
- Whether Blender keeps the disc path across restarts. The path is in the add-on's preferences, which Blender saves on quit when Auto-Save Preferences is on (the default). Not tried.
- Blender older than 5.3. The loader needs 4.4 or newer, and was run on 5.3 only.
- A changed reaction (`re_gu`) on screen in a match. The tests check its numbers. The game shots show the forehand and the serve stance.
- Mods through the game's Add mod menu (zip). There is no command-line way, as in F2 and F6. Folders load with `--mod`.
- Left-handers (Carol, Will). Their moves load and export unmirrored, as the disc has them. The game mirrors the whole character. Not looked at in the game.

Next: point MAKE-A-MOD.md's readers at a short video of changing a move, if a person wants one.
