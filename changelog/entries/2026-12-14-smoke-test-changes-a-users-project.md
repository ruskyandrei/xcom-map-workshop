### Release smoke test: a change to a user's project from the unpacked release, and both worked examples

- [smoke_release.py](../../tools/release/smoke_release.py), its new step 5b (`existing_project_steps`): from the
  unpacked release, with its bundled Python and no development Python, on a stand-in game folder (no game install
  and no browser needed), a stand-in for the user's editor is started by the release on a free test port (8790-8799
  besides the smoke test's own `--port`, never the main editor's) with empty stores and settings of its own, and a
  project is made in it as a user makes one (saved, a picture set and a save naming it; a deleted piece and a Terror
  mission of the user's own). A fresh workspace made by the release's `mapmaker.cmd init` must hold every worked
  example `EXAMPLES.txt` lists, file for file (the freight yard and the depot's gate). There `projects --editor <url>`
  must list the project, `fetch <id> --editor <url> --key depot` take it at its revision, `inspect depot` give the
  copy's hash (the base map's export stood in for by a small made-up one in the workspace's cache, as `prepare` would
  leave it: a lamp is placed on the map's grid), a change list adding a lamp be applied (its diff the lamp and the
  counter alone), `put` preview it with the editor's project unchanged, and `put --apply` save the next revision; the
  editor's save is read back: the lamp alone added, every other field as the user saved it, the picture's bytes the
  same. The stand-in editor is stopped
  whatever happened, and the workspace's own server if one was left. Each part prints PASS or FAIL as the other steps
  do; the options are the same.
- [test_release.py](../../tools/release/tests/test_release.py): the staged tools hold both examples (their READMEs,
  the depot's changes.json and EXAMPLES.txt), every file Git tracks of each listed example is in the release's data,
  and the smoke test's stand-in editor takes a free test port, never one that is held.

Checked: the `release` suite. A trial release (`make_release.py --out <short dist folder> --keep --no-installer`) and
its smoke test with `--no-browser`: every step passed but the installer's file, which a zip-only trial does not make;
the new step took about 15 seconds of the 35. Its first run found that `patch apply` answered exit 1 after saving
its change, and left the workspace's server running, on a server that exports no maps: fixed
([2026-12-14-server-stop-without-exports.md](2026-12-14-server-stop-without-exports.md)), and the second trial, made
after the fix, passed. The browser steps were not run on the trial.

Agent use: no command changed. The release check now runs the editing path of a project the user already has
(`projects`, `fetch`, `inspect`, `patch apply`, `put`) from the packaged tools, as an agent given only the
installation runs it, and proves a fresh workspace gets both worked examples, which the skill names.

Known gaps: the installer itself is still not run. The stand-in game has no maps, so the smoke step's change list is a
lamp on a made-up export (no base map's piece is targeted); the base map's own pieces and a real compile are the
mapmaking suite's (test_example_existing_project.py, and test_project_edit_missions.py's RealGame with the game).
