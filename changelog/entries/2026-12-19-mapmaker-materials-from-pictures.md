### The map maker makes, shows, checks, names and deletes materials from pictures

- **Commands** ([`material_commands.py`](../../tools/mapmaking/material_commands.py), from
  [`asset_commands.py`](../../tools/mapmaking/asset_commands.py)):
  - `mapmaker asset new material <id> --colour <file> [--normal <file>] [--normal-green directx|opengl]`, with
    `[--mask <file> | --shine/--metal/--glow <file>] [--repeat <u>[x<v>]] [--fit-across] [--surface ...]`,
    `[--size <n>] [--shine-value] [--glow-value] [--tint r,g,b] [--preview]`. It makes a material in the workspace's
    store and says each picture as read and as built, its normal map's green and what chose it, its uses on
    PROP_Objects, and its weight at each size.
  - `asset set <id> [--type material]` changes it in a new revision (a picture given again replaces its role's,
    `--drop`, `--tile`).
  - `asset show|check <id> --type material`: `check` reads every picture whole and makes every texture.
  - `asset delete <id> [--type]` names what names a material first (`material-in-use`) and goes ahead.
  - `looks material --mine` lists each material with its zone form `{asset, revision}`.
  - `asset set <model> --material <slot>=<material>|file` binds a model's slot to a material and back.
- **Naming.** A generator's `materials=` ([`piece_sources.zoned`](../../tools/mapmaking/piece_sources.py)) and the
  change list's `material` operation ([`change_lists.py`](../../tools/mapmaking/change_lists.py),
  [`change_things.py`](../../tools/mapmaking/change_things.py)) take `{asset, revision[, mapping]}`.
- **Checks.** `check project`'s `materials` part judges these zones on the workspace's store
  ([`project_checks.py`](../../tools/mapmaking/project_checks.py)): `custom-material-missing` next
  `mapmaker looks material --mine`, and the zones it names noted. `needs` gives a row of role `asset` and kind `material`
  for each ([`project_needs.py`](../../tools/mapmaking/project_needs.py),
  [`editor_reads.py`](../../tools/mapmaking/editor_reads.py)). `check size` lists the build's row of kind `material`.
- **Skill.** [SKILL.md](../../tools/mapmaking/skill/SKILL.md) names the new page
  [materials-from-pictures.md](../../tools/mapmaking/skill/references/materials-from-pictures.md): making one, naming
  it, the dado as its worked example, and what to check.
  [models.md](../../tools/mapmaking/skill/references/models.md) gives `--material`. Contracts section 27f and section
  25a's map maker paragraph say the same. [ARCHITECTURE.md](../../ARCHITECTURE.md) has a row for the commands.
- **For agents.** An agent finds it from `mapmaker asset --help`, `mapmaker asset new --help` and the skill's page,
  and checks it with `mapmaker asset show <id> --type material` and `mapmaker asset check <id> --type material`; the
  build's `customMaterials` and `mapmaker check size` say what was written.
- **How it was checked.** `mapmaking -k test_material_commands` (5 tests, from a fresh workspace with nothing
  installed: a preview writing nothing; making one from a colour and an OpenGL-named normal; show's sizes, uses,
  weight and green note; check; a change in revision 2; `looks material --mine`'s zone form; a GIF refused with
  `picture-kind` and nothing written; a PNG named `.jpg` kept as `colour.png`; a model's slot bound and back; a
  delete naming the model; a generator's `materials=` and a change list's `material`). Also `-k test_skill_texts`,
  `-k named_materials`, `-k asset_commands`, `-k needs` (17), `-k change` (35), `-k project_checks` (37) and the
  `repo` suite.
- **Known gaps.** `needs` judges a material against the workspace's store only, not the user's library: offering
  one to the user's library is the bundles' and offers' commit.
