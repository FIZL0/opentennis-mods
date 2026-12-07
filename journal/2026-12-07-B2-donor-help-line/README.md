# B2: the Donor menu's help line reads whole

The help line under the Donor menu was cut off. It said "Reshapes Starter_Rig to them, and sets mod.json" (47 characters), and at the default width it did not fit in the 3D View sidebar's HST mod tab or in the export window.

## What changed

- `tools/blender/hst_mod_addon.py`, `draw_donor`: with Starter_Rig in the scene it now shows two labels: "Reshapes Starter_Rig to them," (info icon) and "and sets mod.json's donor" (blank icon, so it lines up). Without the rig, the one line "Sets mod.json's donor to them" (29 characters) stays as it was.
- `tests/test_blender_addon.py::test_donor_menu_labels_read_whole` (new): installs the committed `hst_mod_addon.zip` in headless Blender, draws the Donor menu on a stand-in layout with and without Starter_Rig, and asserts each label is at most 34 characters.
- `hst_mod_addon.zip`: rebuilt with `python3 tools/makemod.py --addon-zip hst_mod_addon.zip`.
- `docs/images/blender-export-window.png`: retaken with F5's headless sway script (`journal/2026-12-07-F5-addon-on-screen-check/run.sh`, run from a scratch copy that names the file Starter.zip, so the alt text in README stays true). Cropped to the same area and size as before (651x441). Both lines read whole.

## Check

- Before the fix, the test failed on the 47-character line (`before.txt`).
- After the fix, it passes: 3 passed (`after.txt`).
- The first retake used `run.sh` as it is, which names the file Good.zip. The alt text says Starter.zip, so the picture was taken again.

## Not verified

- The sidebar's HST mod tab was not screenshotted, only the export window. The test covers the same labels the sidebar draws (`draw_donor` is shared), and the export window is about as wide.

## Filed

- B3: the help line under Load donor's moves ("Changed moves go into the mod's motions.glb", 43 characters) is likely cut off in the sidebar the same way. Not in this task's scope.

## Next

Next: B3.
