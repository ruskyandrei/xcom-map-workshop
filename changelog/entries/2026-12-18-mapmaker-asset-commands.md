### mapmaker asset: an agent imports, shows and checks models in its workspace

A new command family, [asset_commands.py](../../tools/mapmaking/asset_commands.py) (named in `mapmaker.FAMILIES`),
reads and writes a workspace's own assets store (`.mapmaker/assets`, the `assets` setting) through the editor's own
store ([asset_store.py](../../tools/viewer/asset_store.py)) and checked reader
([model_file.py](../../tools/bake/model_file.py)), each with `--help` and `--json`:

- `mapmaker asset list [<words>] [--type model|material|look]`: the assets, one of a newer schema or that can't be
  read said as a warning, an interrupted save settled first;
- `mapmaker asset show <id>`: a model's size in tiles, levels and storeys at its size and pivot, slots, collision,
  light, each import limit beside what it comes to, revision, content digest and files' SHA-256 (its geometry read
  from the cache, or made and kept there: [asset_model.py](../../tools/bake/asset_model.py));
- `mapmaker asset import <file> [--preview]` (with `--name`, `--id`, `--tag`, `--licence`, `--credits`): the file
  copied in as a new model after the reader takes it; a refusal ends `failed` with the reader's code and where, and
  writes nothing; `--preview` writes nothing;
- `mapmaker asset check <id>`: files against their hashes (a damaged one is a conflict, code `damaged`), the model
  read again with the import's limits, its slots against its file, its cached geometry made again where missing and
  compared with what the files make; the collision check is said as skipped (hulls leave no leak to find yet).

Nothing here reaches the user's own asset library. The skill has a new page,
[models.md](../../tools/mapmaking/skill/references/models.md), and [SKILL.md](../../tools/mapmaking/skill/SKILL.md)
names the commands; a reader's refusal now ends its words with a full stop before the remedy.

- Checked with [test_asset_commands.py](../../tools/mapmaking/tests/test_asset_commands.py) (an agent's import into a
  fresh workspace with nothing else installed, the source removed, show, check and list, the cache deleted and made
  again, a file with shape keys refused with nothing written, a damaged asset, every command's help, the user's
  library untouched), test_skill_texts (every `mapmaker asset` line the skill shows parses), test_mapmaker,
  test_workspace_doctor and the release's family test (the family ships with no release edit).
- Known gaps: placing a model in a map, and offering a workspace's asset to the user's library, come in later stages.
- Agent use: `mapmaker asset --help`, the skill's models page; `mapmaker asset check <id> --json` verifies an asset.
