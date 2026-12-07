# T1: publish check (Goal G1)

- **What:** checked whether the new mod guide (MAKE-A-MOD.md) is on GitHub. Ran `git fetch origin`, then `gh api repos/FIZL0/opentennis-mods/contents --jq ".[].name"`.
- **Result:** the listing on 2026-12-07 was: .github, .gitignore, README.md, build.sh, extras, notes, standard, tools. MAKE-A-MOD.md is not listed, so the guide and example are only local (on main here, not pushed).
- **Outcome:** blocked with a DECIDE asking the person whether to publish the guide and example to GitHub now (Publish recommended / Keep local). Main was not pushed, as the task says.
- **Answer:** the person answered Publish, and main has since been published to origin (by the run, not by this task).
- **Recheck (2026-12-07):** `git fetch origin`, then the same `gh api` listing: .github, .gitignore, GLOSSARY.md, MAKE-A-MOD.md, README.md, build.sh, docs, examples, extras, hst_mod_addon.zip, journal, notes, plan, runner.toml, standard, tests, tools. MAKE-A-MOD.md and examples are listed, so the guide and example are on GitHub. Done.
- **Tried that failed:** none.
- **Not verified:** none (the check is the listing itself, which was run).
- **Next:** none.
