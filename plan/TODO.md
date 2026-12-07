# TODO — open tasks, in order

### Next

### Follow-ups
- [~] **T1** (follow-up, normal) Goal G1: publish check. Run git fetch origin, then gh api repos/FIZL0/opentennis-mods/contents --jq ".[].name". If MAKE-A-MOD.md is listed, done. Otherwise block with: DECIDE: Should the new mod guide and example in opentennis-mods be published to GitHub now? [Publish (recommended) / Keep local]. Only the listing is checked; do not push main. Check: the gh api listing. | files: journal/ | after: D4 BLOCKED: DECIDE: Should the new mod guide and example in opentennis-mods be published to GitHub now? [Publish (recommended) / Keep local] (asked 2026-12-07 08:58)
- [ ] **B4** (follow-up, normal) makemod.py on a .blend ignores the Donor picked in the Blender add-on: run from a terminal, the rig is reshaped to the picked Donor (e.g. Lola) but mod.json keeps donor 0, so Ashley's moves play on Lola's proportions. Fix: makemod.py MODEL.blend reads the scene's hst_donor (Donor menu) and writes the same donor, params.base, ai_row and hand that the add-on's set_donor does in tools/blender/hst_mod_addon.py. Once it does, remove the step 5 warning about it from MAKE-A-MOD.md. Check: a test runs makemod on a Starter .blend with another Donor picked and asserts mod.json's donor (and params.base, ai_row, hand) match that Donor; python3 -m pytest -q tests passes. | files: tools/makemod.py, tests/test_makemod.py
- [ ] **B2** (follow-up, low) the help line under the Blender add-on's Donor menu is cut off ("Reshapes Starter_...and sets mod.json") both in the 3D View sidebar's HST mod tab and in the export window at default width; shorten it or split it over two labels so it reads whole, rebuild hst_mod_addon.zip, retake the export-window picture. Check: a test that each label under the Donor menu is at most 34 characters; python3 -m pytest -q tests passes. | files: tools/blender/hst_mod_addon.py, hst_mod_addon.zip, tests/test_blender_addon.py, docs/images/blender-export-window.png

### Parked

- [ ] **D9** (follow-up, later) MAKE-A-MOD.md step 5: once opentennis's mod test mode (--mod-test, opentennis F104) is in a released game, add --mod-test to the play command and name its two keys. D7 left it out because it had not landed. Check: run the command on a copy of examples/starter with the released game; screenshots in the journal. | files: MAKE-A-MOD.md
