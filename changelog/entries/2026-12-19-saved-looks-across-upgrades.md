### A saved look an older editor kept is listed, opened and given by a newer one

The library upgrade tests now use the saved look as well as finding it (asset library stage M6, item 7).

- The schema-1 fixture's look is the M6 record. It is read by the newer editor's own routes, as its page and its
  picker ask them:
  - listed, with what each wall keeps of its own;
  - opened, its material from pictures held;
  - given to a made wall, which takes the look's faces and keeps its own size.
- Every file of the library stays byte for byte as it was, in each way an upgrade happens without Setup: a portable
  copy unpacked over the old one, or beside it, before and after the old folder is deleted, and with a library kept
  beside an old copy's projects.
- The code is [`test_asset_upgrades.py`](../../tools/viewer/tests/test_asset_upgrades.py) `look_used`.

**Checked:**

- `python -B tools/run_tests.py viewer -k asset_upgrades`: 5 tests.

**How a user and an agent find it:**

- Nothing changes for either: an upgrade keeps their looks as they were.
- An agent reads them with `mapmaker asset list --type look`.

**Known gaps:**

- None known.
