### Browser checks read prefab schema 6

Two browser checks still expected a saved prefab at schema 5 after the broken props work raised it to 6 (pieces
carry `state`): `made-prefab` in [browser_editing.py](../../tools/viewer/tests/browser_editing.py) and
`library-flares` in [browser_smoke.py](../../tools/viewer/tests/browser_smoke.py). Both read 6 now.

Checked: `browser_smoke.py --all` on the branch (ports 8794-8797, headless), then the runs it stopped short of by
hand: every check passes but `temple-look`, which fails on main too (the 27 November likeness work). In the `--all`
runs, made while a hidden game ran beside them, `time-of-day` failed twice at its sun-marker drag; run alone, after
the checks before it, and after them with `api-names` first, it passes, on main and on the branch alike. The second
`--all` run, reusing the first one's cache, also stopped at `precache-pictures` (two EWI_MeldTutorial wall looks read
as not DDS files), which passed in the first run on a fresh cache.
