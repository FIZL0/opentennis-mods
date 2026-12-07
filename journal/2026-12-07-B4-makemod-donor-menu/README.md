# B4: makemod.py on a .blend takes the Donor picked in the Donor menu

## What I did

- Reproduced on main's code: a new test, `test_blend_takes_the_donor_picked_in_the_donor_menu`
  (tests/test_makemod.py), copies the Starter's .blend, picks Carol in it as the add-on's Donor menu does (scene
  `hst_donor` = 6, Starter_Rig reshaped with hst_bodies.reshape) and runs makemod on it with the Starter's
  mod.json (Ashley's) beside it. Before the fix: `assert (0, 0, 0, 'right') == (6, 6, 6, 'left')`
  (before.txt). After: it passes (after.txt). Carol, so the left hand is checked too.
- Fix (tools/makemod.py): Blender's side of the export (`export_open_blend`) writes the scene's `hst_donor` next to
  the .glb it exports (`X.donor.json`, like the changed moves' `X.motions.json`); `make()` reads it for the first
  costume and `apply_donor` writes donor, params.base, ai_row and hand, and the same donor_why, as the add-on's
  `set_donor` does. A mod.json already that character's is kept as it is. A NOTE line says which Donor was
  taken.
- The add-on's export runs the same `export_open_blend` + `make()`, so its mod.json now has the Donor already when
  its own `set_donor` runs (which then changes nothing), and the "moves loaded from character N, but the donor is
  M" warning compares with the picked Donor instead of mod.json's old one. The add-on file is unchanged.
- Rebuilt hst_mod_addon.zip (it carries makemod.py).
- Removed the step 5 warning in MAKE-A-MOD.md ("It takes the Donor from mod.json, not from the Donor menu …").

## Tried and failed

Nothing.

## Not verified

- The add-on's own export in Blender's window, by hand: not run; it calls the same two functions the test runs,
  and its `set_donor` afterwards writes the same values.

Next: none.
