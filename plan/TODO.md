# TODO — open tasks, in order

### Next

### Follow-ups
- [ ] **D4** (follow-up, normal) Goal G1: fix three things in MAKE-A-MOD.md, found by following it with the released game v2.2.0. (1) The guide calls the game "Hot Shots Tennis Rust", but the download page, the file names (opentennis.exe, opentennis) and the title screen say OpenTennis. Add one line saying they are the same game, and that the Mac download is Apple Silicon only. (2) The optional command near the end runs hst, which no download contains: use the released file name. (3) Step 3 Shape: enlarging the Head by 1.3 swallows the Hair, so the character comes out bald. Say to resize or move Hair along with Head. If B1 is done by then, soften the step 4 delete warning. Check: every command and name in the guide matches the release assets, per gh release view -R FIZL0/opentennis. | files: MAKE-A-MOD.md | after: F4
- [ ] **T1** (follow-up, normal) Goal G1: publish check. Run git fetch origin, then gh api repos/FIZL0/opentennis-mods/contents --jq ".[].name". If MAKE-A-MOD.md is listed, done. Otherwise block with: DECIDE: Should the new mod guide and example in opentennis-mods be published to GitHub now? [Publish (recommended) / Keep local]. Only the listing is checked; do not push main. Check: the gh api listing. | files: journal/ | after: D4
