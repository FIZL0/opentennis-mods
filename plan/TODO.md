# TODO — open tasks, in order

### Next

### Follow-ups
- [~] **T1** (follow-up, normal) Goal G1: publish check. Run git fetch origin, then gh api repos/FIZL0/opentennis-mods/contents --jq ".[].name". If MAKE-A-MOD.md is listed, done. Otherwise block with: DECIDE: Should the new mod guide and example in opentennis-mods be published to GitHub now? [Publish (recommended) / Keep local]. Only the listing is checked; do not push main. Check: the gh api listing. | files: journal/ | after: D4 BLOCKED: DECIDE: Should the new mod guide and example in opentennis-mods be published to GitHub now? [Publish (recommended) / Keep local] (asked 2026-12-07 08:58)
- [ ] **D8** (follow-up, normal) Guide: point 'Make your own mod' at the Starter for each HST body (examples/starter_<name>/, one per body) and the Blender add-on's Donor menu (sidebar HST mod tab), so a modder starts from the body of the character they play as. Check: README and MAKE-A-MOD.md name examples/starter_<name> and the Donor menu; python3 -m pytest -q tests passes | files: README.md, MAKE-A-MOD.md | after: F6
