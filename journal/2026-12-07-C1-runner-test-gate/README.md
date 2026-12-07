# C1 Runner test gate

Task C1: runner.toml at the repo root now sets `[run] test = "python3 -m pytest -q tests"`.

Why: with no test step, merges stayed local (38 commits apart from origin, per the task text). With a gate, a merge runs the 28 tests and is then pushed, since `[git] push_merge` is true by default.

## Checks run

- `python3 -m pytest -q tests`: 28 passed.
- `agent-runner settings` lists `[run] test = "python3 -m pytest -q tests"  # repo` under "Set here".
- Nothing failed along the way.

## Not verified

- That the merge actually runs the gate and pushes to GitHub. That happens only after this session ends, when the runner merges the branch.
