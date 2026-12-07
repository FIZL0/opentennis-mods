# T1: publish check (Goal G1)

- **What:** checked whether the new mod guide (MAKE-A-MOD.md) is on GitHub. Ran `git fetch origin`, then `gh api repos/FIZL0/opentennis-mods/contents --jq ".[].name"`.
- **Result:** the listing on 2026-12-07 was: .github, .gitignore, README.md, build.sh, extras, notes, standard, tools. MAKE-A-MOD.md is not listed, so the guide and example are only local (on main here, not pushed).
- **Outcome:** blocked with a DECIDE asking the person whether to publish the guide and example to GitHub now (Publish recommended / Keep local). Main was not pushed, as the task says.
- **Tried that failed:** none.
- **Not verified:** none (the check is the listing itself, which was run).
- **Next:** once the person answers Publish, push main to origin and rerun the listing to see MAKE-A-MOD.md.
