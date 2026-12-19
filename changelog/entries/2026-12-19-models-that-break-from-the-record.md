### A model's asset says how it breaks, and the compiler and the Build build it from the record

A model of the user's assets can now break in battle by its own record, with no hand-made hook:

- **The record.** The asset gains `breaks` (asset schema 1, an optional field: a record written before reads, digests
  and stays byte for byte): `{hitPoints, wreck?: {asset, revision}, wreckOffset?: {move, turn, size}, effect?,
  blast?, burnsFirst?}`. [asset_breaks.py](../../tools/viewer/asset_breaks.py) checks it for the store's validator
  ([asset_store.py](../../tools/viewer/asset_store.py)): a model may not be its own wreck, an offset goes with a wreck,
  burning first with a blast, each refused with what to do. Presets are names only.
- **One asset naming another.** At a save the store refuses a wreck that breaks itself and a break on a model that is
  another's wreck (each naming the models and the remedy), and a wreck of a later revision than it holds; a wreck it
  lacks is let through and said (the model leaves nothing until it is there). A delete of a wreck goes ahead (it is
  restorable) and names the models it serves (`wreckOf`, a note). A reimport keeps the break; a bundle's import
  (`commit_many`) judges a model and its wreck written together. The listing's rows carry `breaks` {hitPoints,
  wreck}.
- **The capture follows the reference.** [asset_pins.py](../../tools/viewer/asset_pins.py): a build's capture takes
  each breaking model's wreck under the same hold of the lock (its row's `wreckOf` names whose it is), so a build goes
  stale when the wreck changes; a capture with a model that breaks keeps the presets' version, and `changes` calls a
  build of another table stale (`break-presets`). A plain capture is as it was.
- **The compiler.** [model_breaking.py](../../tools/editor/model_breaking.py), a compiler family that
  [model_edits.py](../../tools/editor/model_edits.py) asks for each placement: the Build's request from the record and
  the placement's `durability` (over the asset's hit points, or indestructible); its wreck from the capture, moved by
  the model's offset; a preset its game run has not shown left out with a note (`break-preset-waits`); a blast warned
  of with its reach (`model-blast`); a wreck the capture lacks, that breaks or is more than one mesh at the placement's
  scale, built as leaving nothing with a warning (`model-wreck-missing`). The effects and sounds it plays go into the
  native edit's new `breakAssets` lane ([native_edit.py](../../tools/editor/native_edit.py)), each with a map that holds
  it; the Build ([build.py](../../tools/editor/build.py)) stages only those the base map lacks.
- **Groups.** [group_edits.py](../../tools/editor/group_edits.py): a breaking model is breakable in a group that breaks
  together, its indestructible placement skipped as a prop's is; a model of several cuts in no such group gets a break
  group of its own (`model-cuts-break`), so its actors break as one.
- **Durability on a model** (project schema 24 and prefab schema 12, grown before their first release, no new
  number): the prefabs' check ([prefabs.py](../../tools/viewer/prefabs.py)), the projects' and the page's
  (`project.js` `validDurabilityOf`) take it by its shape, held to one case file,
  [model_durability_cases.json](../../tools/viewer/tests/model_durability_cases.json). On a model whose asset stays
  whole the compiler warns (`durability-model-whole`) and builds it as before; it never refuses.

Checked with the editor suite's `test_compiler_model_breaks` (7 tests, one compiling a project and building its
requests on URB_Bar read back: class, toughness, events, the wreck's mesh and body setup, a mirrored wreck, a group's
children) and `test_compiler_model`, the viewer suite's `test_asset_breaks` (10) and `asset` tests (119), the prefab
tests and the node `durability` test.

Agent use: through the record, which the map maker's `asset set --breaks` writes in a following change of this stage;
a compile's report says it (`models[].breaks`, the notes and warnings above). Stages already merged need no
migration: no released project, prefab or asset holds any of it.
