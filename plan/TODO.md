# TODO — open tasks, in order

### Next

- [ ] **F5** (follow-up, high) Run F3's skipped on-screen check on the person's desktop (they said Blender's window may open there): start /usr/bin/blender with a window, install the add-on from the repo-root zip, run File > Export > HST mod (.zip) once on a good test rig and once on a rig that fails check.py, and screenshot (grim) the report line and the error popup. Check: the popup shows in plain words and fits on screen; attach the screenshots to the done message; fix tools/blender/hst_mod_addon.py if it does not. | files: tools/blender/hst_mod_addon.py
- [ ] **C1** (follow-up, high) set [run] test = "python3 -m pytest -q tests" in a new runner.toml: merges then run the 28 tests and get pushed to GitHub ([git] push_merge is already true by default; with no test step merges stayed local, 38 commits behind origin). Check: the file parses (agent-runner settings shows test set) and python3 -m pytest -q tests passes | files: runner.toml
- [ ] **C2** (follow-up, high) add .runner/ and runner.local.toml to .gitignore: the runner's own files were not ignored, so R1, R2 and D4 each committed .runner/fetched-claims, and D4's copy held its merge for 8h. Check: git check-ignore .runner/fetched-claims runner.local.toml prints both | files: .gitignore
### Follow-ups
- [ ] **T1** (follow-up, normal) Goal G1: publish check. Run git fetch origin, then gh api repos/FIZL0/opentennis-mods/contents --jq ".[].name". If MAKE-A-MOD.md is listed, done. Otherwise block with: DECIDE: Should the new mod guide and example in opentennis-mods be published to GitHub now? [Publish (recommended) / Keep local]. Only the listing is checked; do not push main. Check: the gh api listing. | files: journal/ | after: D4
