### A model and its wreck imported from one file

A `.glb` or `.gltf` whose top-level objects named `<name>_wreck` or `<name>_destroyed` (any case) stand beside others
is now offered as a pair at its import: the model made from the others, breaking and leaving the wreck made from
those, which stands where the file puts it. It can still be taken as one model, and a reimport of a model that leaves
a wreck from such a file offers to update both.

- **The rule** ([model_pair.py](../../tools/bake/model_pair.py)) reads the file's objects on the one checked reader's
  own scene ([model_file.py](../../tools/bake/model_file.py) `scene_roots`): which top-level objects are the wreck, a
  collision helper going with the half that draws what it names, and each half made a self-contained `.glb` of its own
  objects, materials and pictures, read whole by the reader before anything is written.
- **The writes** ([asset_pairs.py](../../tools/viewer/asset_pairs.py)): both models written together or neither
  (AssetStore.commit_many), the model breaking at 90 hit points and leaving `<id>-wreck` ("<name> wreck"); no wreck
  offset is needed, both taking the file's origin at size 1. The import's check says what the file holds
  ([asset_writes.py](../../tools/viewer/asset_writes.py): `pair`), its save takes `as: 'pair'` or `'one'`; a reimport's
  preview adds both halves' previews and the wreck's other users, and `both: true` saves both
  ([asset_exchange.py](../../tools/viewer/asset_exchange.py)).
- **The Import window** shows one Wreck row with the choice (A model and its wreck, or One model; This model and its
  wreck, or This model alone), the rows above it the choice's
  ([asset_pair_choice.js](../../tools/viewer/web/asset_pair_choice.js)). [asset_import.js](../../tools/viewer/web/asset_import.js)
  calls it where it lists a check's rows and sends its button, and [asset_api.js](../../tools/viewer/web/asset_api.js)
  sends the extra fields: nothing else of the window changed.
- **For agents**: `mapmaker asset import <file>` imports such a file as the pair by default, since naming objects so is
  how a file says it holds a wreck and one model drawing both on top of each other is not what such a file is for;
  `--as-one` takes it as one model, `--pair` asks for the pair and stops with `no-pair` on a file holding none. Its
  result says what it made (`data.pair`: the wreck's id and revision, the objects each was made from, the model's
  `breaks`; a `pair` note naming `--as-one`; a plain file's `data.pair` is null), and `--preview` says it first. The map
  maker has no reimport. The skill's [models page](../../tools/mapmaking/skill/references/models.md), contracts 27h
  and the architecture table say so.

Checked with the bake suite's `test_model_pair` (the names, the halves, a helper going with its wreck, no pair for a
plain file, a wreck alone or a nested one, each half's triangles, materials and pictures the file's own), the viewer
suite's `test_asset_pairs` (the check's pair, Import as a pair and as one, a bad choice refused, a taken id refusing
the pair whole, a free wreck id made, a reimport of both with the wreck's other users named and its revision pointed
at, a wreck saved since refusing both, a model with no wreck), the node test `asset_pair_choice_test.mjs`, the
mapmaking suite's `test_breaking_models` (`Pairs`: by default, `--preview`, `--as-one`, `--pair` on a plain file, a
`.gltf` with its files) and `test_skill_texts`, and the browser run `breaking`'s `check_pair` (the Wreck row and its
choice in the window, the rows following it, Import making both, Reimport updating both). Not seen in the game:
EXP-202 breaks a pair imported from one file.
