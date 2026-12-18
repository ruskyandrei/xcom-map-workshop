### The asset store says a taken id at import, and a material's slot taken out takes its picture

Two fixes to [asset_store.py](../../tools/viewer/asset_store.py), found reviewing the store before its stage ends:

- **An import given an id that is taken** (`import_model(..., asset_id=...)`, `mapmaker asset import <file> --id
  <id>`) was refused as a save based on an old revision ("saved elsewhere since"). It is now refused as what it is:
  409 with code `taken` and the id, and nothing is written.
- **A material saved with a slot taken out** kept that slot's picture from the revision before, so the record
  named a picture no slot takes and the save was refused: a picture could never be dropped. A save now keeps only the
  pictures the new record's slots name (the revision before keeps the others, whole, in `.workshop/previous`).
- `new_id`'s description no longer says it passes over deleted assets' ids: it doesn't, and restoring one waits until
  its id is free.

- Checked with [test_asset_store.py](../../tools/viewer/tests/test_asset_store.py) (a taken id refused with nothing
  changed; a slot taken out, its picture gone from the asset and kept in the revision before; a slot naming a picture
  neither kept nor given refused), [test_asset_upgrades.py](../../tools/viewer/tests/test_asset_upgrades.py) and
  [test_asset_commands.py](../../tools/mapmaking/tests/test_asset_commands.py) (`--id` of a taken id: exit 3,
  code `taken`).
- Agent use: `mapmaker asset import <file> --id <id> --json` answers `conflict` with `data.code` `taken`.
