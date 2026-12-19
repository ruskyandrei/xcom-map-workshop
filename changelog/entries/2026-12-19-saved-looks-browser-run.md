### A browser run checks saved looks end to end

The browser run `looks` (check `saved-looks`) checks saved looks in the editor, start to end (asset library stage M6,
item 8). It runs on the Bar, with the settings' game install read only.

- It dresses a made wall with game materials from the picker's offered cards: face 1's surface, its band and the
  trims.
  - This tree keeps one trims zone for the whole wall, and the check sets it.
  - Per-face trims belong to another stage. The check skips them with that reason and sets them where a tree has
    them.
- It saves the wall through Save as look…. The window says what the look keeps and what each wall keeps of its own.
- It gives the look from the picker's Yours, which comes first:
  - to a shorter second wall with a gap, in one undo step, undone and redone;
  - to a third and fourth wall picked together, in one undo step for both, undone and redone.
  - Each wall keeps its size, gaps and break pattern.
- On the Assets side's Looks chip it finds the card, and the card under In this map.
- It renames the look, exports it as a bundle and deletes it. Every wall stays as it was.
- It imports the bundle into a second, clean library on `--second-port` and finds one new look there, with the same
  choices.
- It saves the project, builds it quick and reads the built map back. Each of the four walls has a fracturing
  component holding the three materials the look set.
- The code is:
  - [`browser_saved_looks.py`](../../tools/viewer/tests/browser_saved_looks.py);
  - its entry in [`browser_smoke.py`](../../tools/viewer/tests/browser_smoke.py) (CHECKS, and ALL_RUNS `looks` with
    `install=True`);
  - its line in [ARCHITECTURE.md](../../ARCHITECTURE.md).

**Checked:**

- The check passed on a test server given the install and a copy of a scratch cache, with the second library on
  8791.
  - The quick Build read back four components holding the look's three materials.
  - The per-face trims part was skipped with its reason.
- It passed again inside `browser_smoke.py --all --runs looks`.

**How a user and an agent find it:**

- It is a check, so nothing changes for a user or an agent.
- `python -B tools/viewer/tests/browser_smoke.py --help` lists it.

**Known gaps:**

- The look in this check names game materials only. A look naming a material from pictures is checked through its
  bundle in `test_look_bundles.py` and through mapmaker in `test_look_transfers.py`.
