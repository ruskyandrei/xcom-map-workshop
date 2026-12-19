### The map maker sets, says and checks how a model breaks

An agent makes a workspace's model break, reads it back and is warned where it matters, through the editor's own
store, checks and words:

- **`mapmaker asset set <id> --breaks nothing|wreck=<id>|off`** with `--hit-points <n>`, `--effect <preset>|none`,
  `--blast <preset>|none`, `--burns-first on|off` and `--wreck-offset move=<x>,<y>,<z>|turn=<degrees>|size=<s>|none`
  ([asset_break_commands.py](../../tools/mapmaking/asset_break_commands.py), wired into
  [asset_commands.py](../../tools/mapmaking/asset_commands.py)): a new revision, `--preview` writing nothing; the
  store's refusals (a wreck that breaks, a model its own wreck) with their remedies; an unknown preset or an option of
  a break on a model that stays whole a usage stop.
- **`mapmaker asset show <id>`** says how it breaks, its hit points, its presets with a blast's reach in tiles, and the
  tiles its wreck leaves (`data.breaks`, `data.wreckTiles`); **`asset check`** warns of a wreck the workspace lacks or
  that breaks, notes a preset no game run has shown yet and warns of a blast.
- **Placements**: `d.model(..., durability=)` and `p.model(..., durability=)`
  ([map_doc.py](../../tools/mapmaking/map_doc.py), [prefab_doc.py](../../tools/mapmaking/prefab_doc.py)) and the change
  list's `model` op ([change_lists.py](../../tools/mapmaking/change_lists.py),
  [change_things.py](../../tools/mapmaking/change_things.py)) take one; the project view
  ([project_view.py](../../tools/mapmaking/project_view.py)) says a breaking model's hit points, what it leaves and its
  durability as a prop's; the `durability` op on a whole model says how to make its asset break
  ([map_features.py](../../tools/mapmaking/map_features.py)); a change's words no longer say a model has no hit points
  ([patch_ops.py](../../tools/mapmaking/patch_ops.py)).
- **`mapmaker check project`** ([model_break_checks.py](../../tools/mapmaking/model_break_checks.py), in its `models`
  part): `model-wreck-missing`, `durability-model-whole` and `model-blast-near` (a blast in reach of the base's
  soldier start points or the project's landing zones, or of a mission level's objective), each a warning.
- **An offer to the user's library** (`mapmaker asset import <id> --editor --proposal`,
  [asset_transfers.py](../../tools/mapmaking/asset_transfers.py)) names the wreck it does not carry: a warning with
  the line that offers it where the user's library lacks it, a note where it holds it as here, a warning where it
  holds an older revision than the model names.
- The skill says it all ([models.md](../../tools/mapmaking/skill/references/models.md)'s "A model that breaks",
  [SKILL.md](../../tools/mapmaking/skill/SKILL.md)); the help of `asset set` lists the options.

Checked with the mapmaking suite's `test_breaking_models` (4: the commands end to end in a workspace, a placement's
durability and the view's words, the check's three warnings), `test_asset_transfers`'
`test_an_offer_of_a_breaking_model_names_its_wreck` (two real editors: named, offered first, then the model offered
and its reference kept), `test_placed_models`, the `test_asset` tests and `test_skill_texts`.

Agent use: found through `mapmaker asset set --help`, `mapmaker api model`, the skill's models page, and verified by
`mapmaker asset show <id>` (`data.breaks`, `data.wreckTiles`), `mapmaker check project <key>` and the compile report.
