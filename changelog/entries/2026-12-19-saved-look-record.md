### A saved look's record: a made wall's look taken by exclusion

A saved look is now a record of its own in the user's asset library: what a made wall shows, kept so another wall can
be given it (asset library stage M6, item 1; mock 8A).

- The record, `looks/<id>.json`, holds `piece` (`wall`), an optional `setting` and `choices`.
- `choices` is the wall's numbers less what each wall keeps of its own, through one table, `saved_looks.LEFT`:
  - its size, gaps, break pattern and place;
  - what the editor and the Build work out where it stands.
- So a field a later stage adds to a wall is kept by a look without a change to the rule.
- Materials stay references; a look copies no picture.
- Giving a look to a wall (`saved_looks.applied`) keeps the wall's own fields and takes the rest from the look. What
  does not fit is said and given as near as it can be:
  - a face the wall is too thin for shows its own side;
  - zones of a form this editor does not read are left out.
- A material's delete names the saved looks that name it.
- The look record reserved before this stage (`look`, `trims`, `body`, `mappings`, `materials`) was never written by
  an editor. Schema 1 grew in place to `choices`, and the kept schema-1 fixture is the new form.
- The code is [`saved_looks.py`](../../tools/viewer/saved_looks.py),
  [`asset_store.py`](../../tools/viewer/asset_store.py) `_validate_look` and
  [`material_assets.py`](../../tools/viewer/material_assets.py) `users`. What is in and out is in
  [research/editor-contracts.md sections 24 and 27j](../../research/editor-contracts.md).

**Checked:**

- [`test_saved_looks.py`](../../tools/viewer/tests/test_saved_looks.py) covers:
  - what a look takes and leaves;
  - a later stage's field kept;
  - a wall given a look and keeping its own;
  - a face too thin, and zones of an unread form;
  - an older form's wall refused with what to do;
  - the words, and the record's rule;
  - the schema-1 fixture.
- [`test_asset_store.py`](../../tools/viewer/tests/test_asset_store.py) saves, renames and refuses looks of the new form.
- `test_asset_upgrades.py` and `test_asset_exchange.py` still pass.

**How a user and an agent find it:**

- Nothing is shown yet: the window, the picker's cards and the Assets side's chip are the next items of the stage.
- An agent reads the record with `mapmaker asset show <id> --type look`.

**Known gaps:**

- A saved look is a wall's only. Floors, roofs and ground keep their looks' own until a later stage.
