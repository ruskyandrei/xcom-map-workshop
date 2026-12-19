### A game material's path may hold hyphens

The rule for a reference to one of the game's materials (`{"game": "Package.Group.Name"}`) took only letters, digits
and `_` in its names, and a package that starts with a letter or `_`. The game's own names hold hyphens: 194 of the
5,223 materials the index lists (`TexLibrary_Surfaces.Materials.Brick_LightGrey-Dirty_BLEND`,
`TexLibrary_Roof.Materials.Roof_AsphaltA-B_BLEND`), and two packages start with a digit (`6douch`). Naming one on a
made piece's zone was refused as malformed. Found building stage M2's second trial (F-650).

- [asset_refs.py](../../tools/viewer/asset_refs.py) and [asset_refs.js](../../tools/viewer/web/asset_refs.js):
  each name of letters, digits, `_` and `-`, not starting with `-`; two to four names as before (the index's paths of
  five names are maps' own per-actor instances, `TheWorld.PersistentLevel....`, which stay out).
- [asset_ref_cases.json](../../tools/viewer/tests/asset_ref_cases.json): a hyphen, a digit-first package, a name
  starting with a hyphen (refused).
- [change_lists.py](../../tools/mapmaking/change_lists.py): the `material` field's form, the same rule.

Checked: `run_tests.py viewer -k test_asset_refs -k test_made_materials`, `node -k shared_cases -k made_materials`;
every path of the index but the five-name ones and one with a trailing backslash passes the rule.

Agent use: `mapmaker looks material` lists such paths, and `materials=` and the change list's `material` operation now
take them.
