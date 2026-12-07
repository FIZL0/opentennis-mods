# C2 — Ignore runner files: .runner/ and runner.local.toml in .gitignore

The runner's own files were not ignored. Tasks R1, R2 and D4 each committed .runner/fetched-claims, and D4's copy held its merge for 8h. This entry adds `.runner/` and `runner.local.toml` to .gitignore so those files stay out of commits.

What changed:

- .gitignore: `.runner/` and `runner.local.toml` added as ignored paths.

Nothing tracked needed removing: `git ls-files .runner runner.local.toml` prints nothing on this branch.

## Checks run

- `git check-ignore .runner/fetched-claims runner.local.toml` prints both paths, so both are ignored.
- `git ls-files .runner runner.local.toml` is empty.

## Not verified

- none

## Next

None.
