# TODO — open tasks, in order

### Next

- [ ] **D5** README: call the remaster OpenTennis (its own name), not 'Hot Shots Tennis Rust'. Retitle line 1 (e.g. '# OpenTennis Mods'), and replace 'Hot Shots Tennis Rust' on lines 6 and 47 with OpenTennis, matching line 68's spelling and link. Leave the game names (Hot Shots Tennis/Golf, the donor games, SCUS-97610) as they are. Check: grep -n 'Tennis Rust' README.md finds nothing. | files: README.md
### Follow-ups
- [~] **T1** (follow-up, normal) Goal G1: publish check. Run git fetch origin, then gh api repos/FIZL0/opentennis-mods/contents --jq ".[].name". If MAKE-A-MOD.md is listed, done. Otherwise block with: DECIDE: Should the new mod guide and example in opentennis-mods be published to GitHub now? [Publish (recommended) / Keep local]. Only the listing is checked; do not push main. Check: the gh api listing. | files: journal/ | after: D4 BLOCKED: DECIDE: Should the new mod guide and example in opentennis-mods be published to GitHub now? [Publish (recommended) / Keep local] (asked 2026-12-07 08:58)
