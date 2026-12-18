### The asset writes and weight keep the repository's file rules

The full viewer suite found two places where the asset library's server code broke a rule its tests hold: an upload
moved into place with `os.replace` rather than `atomic_files.replace`, which tries again while Windows holds the file
for a moment (KB-10's rule; [asset_writes.py](../../tools/viewer/asset_writes.py) `receive`), and the built map's
packages folder spelled out rather than taken from `settings.COOKED`
([asset_weight.py](../../tools/viewer/asset_weight.py) `map_bytes`). Both now follow the rule; nothing a user or an
agent sees changes.

**Checked** by `test_atomic_files.py`, `test_game_layout.py`, `test_asset_writes.py` and `test_asset_weight.py`, and the
full viewer suite.
