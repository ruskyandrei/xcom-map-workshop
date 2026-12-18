### The asset record's new fields have defaults, and older records read as they were

The asset library's stage L1c, item 9. Schema 1 of `asset.json` is not released yet, so the fields this stage adds go
into it in place rather than a schema 2: `collision.cell` (12, 24 or 48), a slot's `glow` (0 to 16) and `material`
(`{asset, revision}` or `{game}`), `detail` (`{level}`), `light.charts` (`auto`, `second`, `first`, `split`) and
`origin.sources` (a `.gltf` import's kept files with their given names), each checked by the one validator
([asset_store.py](../../tools/viewer/asset_store.py)). A record written before reads with their defaults (cell 24,
glow 1, the file's own material, every part, charts `auto`), is listed `ok` and is never rewritten; the cached
geometry's version is raised (`ASSET_MODEL_VERSION` 4, [asset_model.py](../../tools/bake/asset_model.py)) so every
asset's geometry, collision and notes are made again. Contracts section 24
([editor-contracts.md](../../research/editor-contracts.md)).

**For agents.** No new command here: `mapmaker asset show <id>` prints the record with its fields, and this stage's
`mapmaker asset set` changes them.

**Checked** by [test_asset_store.py](../../tools/viewer/tests/test_asset_store.py): the schema-1 fixture of an older
record reads, builds its geometry with the defaults and is left byte for byte as it was; a record with every new field
is kept as it is, and a chart method, a cell or a detail level the file lacks is refused (with the earlier tests of the
fixture's other assets, a newer schema's and an unreadable record).

**Gaps.** None known.
