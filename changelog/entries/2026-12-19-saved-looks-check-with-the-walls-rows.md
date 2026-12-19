### The saved-looks browser check drives the wall's new rows

Two stages met in the wall's panel: saved looks' browser check dresses a wall through its zone rows, and the walls
stage moved the wall's one trims row into the Body fold and gave each face a Trims line. The check
([browser_saved_looks.py](../../tools/viewer/tests/browser_saved_looks.py)) now opens the Body fold for "Top and
trims", and sets a material on face 1's trims through the Trims line's Choose…, so the part it skipped until now (a
look that keeps per-face trims) runs. The editor is unchanged.

- **Checked:** `python -B tools/viewer/tests/browser_smoke.py --all --runs looks`.
- **For agents:** nothing changes; no command or behaviour is touched.
