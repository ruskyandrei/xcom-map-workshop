### Needs name the assets a project places, and publishing refuses the ones the user's library lacks

What a project or prefab needs now holds the assets it places as well as the maps it is made of (the asset library
plan, 22.4), and the commands that write to the user's editor refuse a model its library is not known to hold.

- [project_needs.py](../../tools/mapmaking/project_needs.py) `requirements` gains rows of role `asset` (`kind`, `id`,
  the `revision` its records name, `records`), `asset_requirements` and `judge_asset` (present when the workspace's
  assets hold it in a state a Build takes, with its content digest; else missing, with the import that makes it, or
  unavailable). A model's `from` names no map any more: it is a hint only, so a project or prefab never asks for a map
  because of a model. [editor_reads.py](../../tools/mapmaking/editor_reads.py) `observe_assets` reads the workspace's
  store; `mapmaker needs`, `fetch` and `prefab fetch` list the asset rows with the maps.
- [project_patch.py](../../tools/mapmaking/project_patch.py) `new_assets`, `assets_refusal`: `publish`, `put` and
  `prefab import` refuse (`assets-not-in-library`, unavailable) a project or prefab placing a model that the user's own
  copy does not place (a put's baseline, the library's prefab an import replaces; a publish has none), naming the
  assets and saying that bringing an asset into the user's library is not available from mapmaker yet, with nothing
  written. The editor answers no question about its assets yet; a later stage's `asset import --editor` is the step
  that will offer one.

Checked: [test_placed_models.py](../../tools/mapmaking/tests/test_placed_models.py) `Needs` (the rows and their
judgements, a prefab's, the store observed, the ids a write would send) and `Publishing` (publish, with and without
`--apply`, put after the copy gains a model, and prefab import, each refused with the user's editor's files
unchanged, against two real editor servers); `run_tests.py mapmaking -k test_placed_models -k test_project_patch -k
test_prefab_transfers -k test_transfer -k test_project_needs -k test_editor_reads -k test_fetch`.

Known gaps: an asset the user's library holds but no copy of the user's places is refused too, until the editor can
be asked (the later stage's routes).

Agent use: `mapmaker needs <key>` (its `asset` rows and their next steps); a refused `publish`, `put` or `prefab
import` answers `assets-not-in-library` with the assets and what to do.
