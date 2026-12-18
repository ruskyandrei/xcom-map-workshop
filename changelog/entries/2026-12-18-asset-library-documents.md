### The asset library's store, schemas and modules written down

- [research/editor-contracts.md](../../research/editor-contracts.md) has a new section 24: the assets folder and its
  layout, ids, every record's fields and the model's, material's and saved look's (schema 1), references and the two
  scales, how a save stages, swaps and keeps the revision before, recovery, what reading never writes (an older or
  newer editor's records), import, delete and restore, the content digest, the derived cache and the model reader's
  refusals and limits.
- [ARCHITECTURE.md](../../ARCHITECTURE.md) section 2 has rows for the asset store, the model reader, what a model
  comes to in the cache, references and scales, and the `mapmaker asset` family; section 3's "One home" says that a
  model file has one reader and the user's assets one writer, and that what is made from an asset lives in the cache.
- [The findings register](../../research/findings-register.md) records F-450 (the made shapes' code digest missed the
  DXT1 encoder, and the test meant to catch it checked nothing in a folder with a space; fixed this morning).
- The map maker's test of `mapmaker asset` takes its models through its suite's fixtures module
  ([mapmaking_fixtures.py](../../tools/mapmaking/tests/mapmaking_fixtures.py)), as section 3's tests rule says.

- Checked with the `repo` suite (no folder of one computer, the links and names) and the `mapmaking` suite's
  test_asset_commands.
- Agent use: section 24 is what `mapmaker asset show --json` reports on; nothing an agent runs changes.
