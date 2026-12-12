### browser_smoke.py --all runs every check again

[browser_smoke.py](../../tools/viewer/tests/browser_smoke.py) `--all` refused to start: twelve checks named only
with `--only` were in none of its runs (`editor-log`, `import-map`, `imported-pieces`, the five `mirror` checks,
`patches`, `size-tool`, `sized-pieces`, `skyranger`). Four runs take them, each on a test server of its own:

- `size` (the Bar, `--projects`): `sized-pieces`, `mirror`, `mirror-made`, `mirror-building`, `mirror-builder` (it
  saves in the builder), `mirror-tiles` (it opens the Police Station too) and `size-tool`;
- `imports` (the Bar, `--projects`): `import-map` and `imported-pieces`, which import a copy of the install's Bar into
  the server's library of imported maps, beside its scratch projects, so no other check meets the imported map;
- `patches` (the Bar, `--projects`): `patches` (it opens the blank map, the Barrens and the Police Station too, and
  saves Part D's project) and `skyranger`;
- `editor-log` (the Bar): it writes the session's log and a bug report beside the run's scratch settings file.

`--all --runs <names>` runs only the runs named, in their order, to run again those a change reaches; a name `--all`
lacks is refused with the list, and `--runs` without `--all` is refused.

Checked: `--all --runs size,imports,patches,editor-log` over a scratch cache on test servers 8790-8793, each stopped
after its run: all four passed, every check named ran (12), no page or server errors; `imported-pieces` skipped one
part (the scratch library has no imported map lending a piece no game map places, so the Imported tag and Remove's
question were not looked at; its import, merge and removal ran). The other runs, and the whole of `--all`, were not
run here; Play never is.
