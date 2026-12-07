# B3: the help line under Load donor's moves reads whole

The help line under "Load donor's moves" said "Changed moves go into the mod's motions.glb" (43 characters). At the default sidebar width it was likely cut off, the same way the Donor line was in B2.

## What changed

- `tools/blender/hst_mod_addon.py`, `draw_motions`: the line is now two labels: "Changed moves go into the mod's" (info icon, 31 characters) and "motions.glb" (blank icon, so it lines up). Same pattern as B2.
- `tests/test_blender_addon.py::test_motions_labels_read_whole` (new): installs the committed `hst_mod_addon.zip` in headless Blender, makes one action named as a donor's move, draws `draw_motions` on a stand-in layout, and asserts each label is at most 34 characters.
- `hst_mod_addon.zip`: rebuilt with `python3 tools/makemod.py --addon-zip hst_mod_addon.zip`.

## Check

- Before the fix, the new test failed on the 43-character line (`before.txt`).
- After the fix, all 14 tests in `tests/test_blender_addon.py` pass (`after.txt`).
- Nothing else was tried that failed.

## Not verified

- The look in Blender's sidebar at its default width was not checked. No screenshot was taken. The check is the character count, the same 34-character measure B2 used.

## Next

None.
