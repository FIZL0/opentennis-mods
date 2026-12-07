
# D3: store index schedule wording

The module docstrings of tools/store_index/build.py (one mention) and tools/store_index/deploy.py (two mentions) said
the store index GitHub Action runs hourly. .github/workflows/store-index.yml has cron "*/5 * * * *", so they now say
every 5 minutes. The header comment in the workflow says GitHub may run it later than the schedule. Wording only: no
behaviour change.

How the facts were checked:

- The cron line: `grep cron .github/workflows/store-index.yml` gives `"*/5 * * * *"`.
- `grep -ri hourly tools/store_index` finds nothing now.

Failed attempts: none.

**Not verified**

- none
