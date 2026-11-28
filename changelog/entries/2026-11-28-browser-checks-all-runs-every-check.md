### The browser checks' --all runs every check again

`browser_smoke.py --all` stopped at its own assert before starting a server: seven checks of its table were in none of
its runs (`step-pick`, `step-views`, `carried-copy`, `same-controls`, `rail-lists`, `open-window`,
`precache-pictures`, added with the controls, Open window and picture caching work).

- **Changed:** [browser_smoke.py](../../tools/viewer/tests/browser_smoke.py) `ALL_RUNS` gains a run, `controls`, on
  the Bar with `--projects`, that names the seven. Its server is one of `--all`'s own, with scratch projects, builds
  and settings, which `rail-lists` (it writes the favourites beside the settings file) and `carried-copy` and
  `open-window` (they save) need; `precache-pictures` puts its pictures into the scratch cache `--all` serves.
- **Checked:** `all_covered()` is empty, so `--all` passes its assert and starts its servers.
