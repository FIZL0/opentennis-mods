# F6 — Starter for every HST body

Starter used to fit only Ashley's proportions (pc00), with Ashley as the Donor. Now Starter can take the shape of any of the 14 HST characters (0-13). There are 11 Bodies, because Jun and Momoko share Ashley's, and Kent shares Cody's.

Each body has its own Starter folder, and the Blender add-on has a Donor menu that reshapes the rig.

![Starter for each body, from the front](blender_front.png)

## What changed

- `tools/blender/hst_bodies.py` and `tools/blender/hst_bodies.json`: read the 54 core joint positions for each HST character from `out/models/hst/pcNN_c00.glb`, the same way `tools/rerig/make_skeleton.py` reads pc00. Run `python3 tools/blender/hst_bodies.py [DIR]` to rewrite the JSON. The script also holds the reshape. It moves Starter's bones to a character's joints, and moves every skinned vertex and shape key by its bone weights.
- `examples/starter/make_blend.py`: new `--character N` option (a number 0-13, or a name such as `cody` or `"Big Chief"`). It builds Starter, then reshapes it. It writes the .blend and a mod.json with the donor, `params.base`, `ai_row` and `hand`. `--all` writes one per body. The scene gets the custom property `hst_donor`.
- Ten new folders, each with a .blend (about 230 KB) and a mod.json: `examples/starter_cody`, `_kaito`, `_jj`, `_carol`, `_big_chief`, `_miranda`, `_lola`, `_will`, `_gloria`, `_suzuki`. The ids are `starter_<name>` and the names are `Starter (<Name>)`.
- `examples/starter` is unchanged.
- `tools/blender/hst_mod_addon.py`: a Donor menu in the 3D View sidebar (tab "HST mod") and in File > Export > HST mod options. Picking a character reshapes the rig named Starter_Rig. Other rigs are left alone. The export writes that character's donor, `params.base`, `ai_row` and `hand` into mod.json, both in the zip and in the folder.
- `hst_bodies.py` and `hst_bodies.json` were added to the add-on zip (`ADDON_FILES` in makemod.py). `hst_mod_addon.zip` was rebuilt with `makemod.py --addon-zip`.
- `tests/test_example.py`: new checks for every variant, described below.
- `GLOSSARY.md`: added "Body".

## Decisions

- The menu is named "Donor", not "Base character" as the brief said. GLOSSARY.md lists "base character" under Avoid for Donor.
- One .blend per Body, not per character. For Jun, Momoko or Kent, use the file of their Body and change the donor in mod.json, or use the Donor menu.
- Every Body is the same Starter reshaped, not geometry rebuilt for each Body. So make_blend.py and the add-on give the same result.
- The head keeps its size. It is rigid with the head bone.
- Carol (6) and Will (11) are left-handed. The game mirrors them, so their hand is set to left, as in standard §6.

## What failed on the way

- A variable clash. The build loop in make_blend.py reused `n` for both the joint names and the character number, which gave a TypeError. It is now `who`.
- The first add-on menu used an add-on scene property with an update callback. On Blender 5.3, `scene.get(...)` does not see add-on properties, because Blender 5 keeps them apart from custom properties. So the export did not see the pick, and mod.json kept donor 0. The menu now gets and sets the scene's own custom property `hst_donor`, which make_blend.py also sets.

## Checks run

- `python3 -m pytest -q tests/test_example.py tests/test_blender_addon.py tests/test_makemod.py`: 71 passed, in about 2 minutes.
- What the tests check:
  - Every variant is rebuilt by make_blend.py and compared with the committed .blend.
  - makemod runs on both, with no WARN or FAIL, and every check.py line is OK.
  - mod.json has the right donor, base, ai_row and hand.
  - The mod's Bip01 height is the character's, within 2 mm.
  - The committed .blend has 54 bones at the character's joints, within 0.2 mm. The feet are at Z 0, and the head is above its joint.
  - There is one Starter per body, and all 14 characters are covered.
  - The add-on test installs the zip, picks Cody on the Ashley Starter, and checks that the rig takes Cody's joints and the feet stay at 0. The exported mod.json has donor, base and ai_row 1, and hips at 0.9048 m.
- Blender 5.3.0 Workbench renders of all 11 bodies from the front: `blender_front.png`, above. The order is Ashley, Cody, Kaito, JJ, Carol, Big Chief, Miranda, Lola, Will, Gloria, Suzuki.
- makemod on each committed .blend: DONE, no WARN.
- opentennis `tools/shot.sh` with "Hot Shots Tennis (USA).iso", `--mod DIR --play --shot-at 8`, for each of the 11. Each one loads as 1P in a doubles match, upright, with the racket in hand and the feet on the court.

  ![Starter (Ashley), in a doubles match](play_starter.png)
  ![Starter (Cody), in a doubles match](play_starter_cody.png)
  ![Starter (Kaito), in a doubles match](play_starter_kaito.png)
  ![Starter (JJ), in a doubles match](play_starter_jj.png)
  ![Starter (Carol), in a doubles match](play_starter_carol.png)
  ![Starter (Big Chief), in a doubles match](play_starter_big_chief.png)
  ![Starter (Miranda), in a doubles match](play_starter_miranda.png)
  ![Starter (Lola), in a doubles match](play_starter_lola.png)
  ![Starter (Will), in a doubles match](play_starter_will.png)
  ![Starter (Gloria), in a doubles match](play_starter_gloria.png)
  ![Starter (Suzuki), in a doubles match](play_starter_suzuki.png)

- `--inspect DIR --shot-at 60`, for each. `inspect_all.png` shows them in the same order, top row then bottom. Each one is in its donor's pose, with the feet on the floor and nothing stretched. Carol and Will hold the racket left-handed.

  ![All 11 bodies in the inspect pose](inspect_all.png)

## Not verified

- The Donor menu in a Blender window, used by a person. It was checked headless only: the test sets the donor and exports. The sidebar panel and the export dialog were not looked at on screen.
- Undo (Ctrl+Z) after picking a donor. Not tried.
- Blender before 5. The add-on says 4.2+, but that was not run.
- The zips through the game's Add mod menu. There is no command-line way to do it, same as F2. The folders load with `--mod` and `--inspect`.
- Big Chief's very wide shoulders flare Starter's shirt (see `blender_front.png`). It plays fine but looks blocky.

## Next

Next: D8 (filed) points the guide (MAKE-A-MOD.md, and README "Make your own mod") at `examples/starter_<name>` and at the add-on's Donor menu.
