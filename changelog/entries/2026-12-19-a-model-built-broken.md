### A placed model can start the battle broken: built as its wreck alone, or as nothing

A placed model whose asset breaks can now be built already broken, as a game prop can: its record's `state`
'destroyed' (project schema 24 and prefab schema 12, grown in place). It is built as its asset leaves it once broken:
its wreck alone where the model leaves it, or nothing where its asset leaves nothing.

- **The Build** ([model_breaking.py](../../tools/editor/model_breaking.py) `built_broken`,
  [model_edits.py](../../tools/editor/model_edits.py), [model_writer.py](../../tools/bake/model_writer.py)): the wreck
  asset as a plain placed model at the placement's pose and signed scale, its geometry under the whole model's
  `wreckOffset` (the request's new `build.offset`, a mesh variant of its own), its roles the whole model's with its top
  a floor and its collision the wreck's; no destructible actor, event, effect, blast or sound, and the wreck's own light
  from the bake. Its tiles are noted (`model-wreck-tiles`) and the report's row says `builtBroken`. A model whose asset
  stays whole, or a state but 'destroyed', is left out saying why (`model-state`); a durability on it is ignored with a
  note (F-767).
- **The editor**: the Damage section shows for a placed model in the map view and the prefab builder, Break (B) and
  Repair as a prop's ([made_breaking.js](../../tools/viewer/web/made_breaking.js) with `modelBroken`,
  [app.js](../../tools/viewer/web/app.js) passing it); a model whose asset stays whole is told why, nothing changed. Built
  broken it is drawn as its wreck at the asset's offset, or as its box's outline where nothing is built, with no ring
  ([model_wreck.js](../../tools/viewer/web/model_wreck.js), words in
  [asset_breaks_rules.js](../../tools/viewer/web/asset_breaks_rules.js) `brokenControls`). The record keeps the state
  ([piece_records.js](../../tools/viewer/web/piece_records.js), [project.js](../../tools/viewer/web/project.js),
  [prefabs.py](../../tools/viewer/prefabs.py)).
- **For agents**: `d.model(..., state='destroyed')` ([map_doc.py](../../tools/mapmaking/map_doc.py)), the change list's
  `model` with `"state": "destroyed"` and `damage` with `destroyed` or `restore` on a placed model
  ([change_lists.py](../../tools/mapmaking/change_lists.py), [map_features.py](../../tools/mapmaking/map_features.py)),
  each refusing a model whose asset stays whole with the reason; `mapmaker check project` stands it as its wreck or as
  nothing ([project_checks.py](../../tools/mapmaking/project_checks.py) `broken_box`), and warns `model-state` where
  the compile leaves it out ([model_break_checks.py](../../tools/mapmaking/model_break_checks.py)). `mapmaker patch
  apply --help` and the skill's [models page](../../tools/mapmaking/skill/references/models.md) say so; an agent
  verifies it by the compile's `model-built-broken` note and the report's `builtBroken` row.
- **Left**: the weight box still counts such a placement as its whole model with its wreck (KB-138, F-769).
  Contracts 17, 26.7 and 27h and the architecture table are brought up to date.

Checked with the editor suite's `test_compiler_model_breaks` (its wreck alone under the offset, roles, box, notes and
report row; nothing for a model that leaves nothing or whose wreck is gone; a model that stays whole or damaged left
out; built on URB_Bar and read back: no destructible actor, no events, the wreck's offset mesh) and `test_compiler_model`,
the viewer suite's `test_prefabs`, the node test `asset_breaks_rules_test.mjs` (the controls, the record's state), the
mapmaking suite's `test_breaking_models` (Doc, the check's wreck and nothing, `model-state`) and `test_placed_models`
(the change list's `model` and `damage`, refusals changing nothing) and `test_skill_texts`, and the browser run
`breaking`'s `check_built_broken` (Break, the record's state, the wreck drawn at the offset with no ring, undo, Repair,
a model that stays whole told why; the same in the prefab builder). Not seen in the game: EXP-202 builds two placements
broken, one a wreck and one gone.
