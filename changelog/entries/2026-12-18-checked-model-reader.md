### One checked reader for models made outside the game, with the import's limits

The proof's reader of a Blender `.glb` ([model_file.py](../../tools/bake/model_file.py)) is now the one reader every
caller uses, and checks the whole file before it makes anything of it (the asset library plan, 6.1 to 6.3 and 6.7):

- **The container and its references**: the header's length against the file's, every chunk inside it and whole,
  the JSON's depth and finite numbers, every index in range, each buffer view inside the buffer, each accessor's
  type, stride, alignment and range inside its view, a primitive's attributes of one count, whole triangles and
  indices in range, finite numbers. Nothing outside the file is opened: a buffer or picture named by an address
  (a file beside it, a data address) is refused.
- **The scene**: the default scene (or the sole one) walked from its roots without recursion, each node one parent
  and none its own ancestor, transforms of empty parents composed and each instance of a reused mesh drawn; a file
  with several scenes and no default is refused with how to export one; a file naming no scene draws each node
  once, from the nodes that are no node's child (the proof read every child twice there).
- **Geometry**: normals by the inverse transpose of the node's transform; under a node that mirrors two corners
  swap, so a triangle's front stays the side its normal is on, and the change to the game's frame
  (`to_game`, now giving the texture coordinates with the corners they belong to) does the same; zero-area
  triangles are left out and counted in a note, and a model with none left is refused.
- **Refused by name, with the remedy**, where the proof passed over them: a required extension it lacks, compressed
  (Draco, meshopt) or sparse streams, skins and morph targets (with how to export the evaluated mesh), triangle
  strips and fans, a texture transform that changes anything, a picture bound to a second UV set, a textured slot
  with no UVs, a picture that is not PNG or JPEG. Points and lines, a second UV set, tangents and vertex colours,
  animations and a file naming no scene are said in the model's `notes`.
- **Limits**, each with both numbers and a remedy and met from the counts before any array is made: 250,000
  triangles after every instance is counted (`TRIANGLES`), 16 material slots (`SLOTS`), 4,096 pixels a picture's
  side, read from its header (`PICTURE_SIDE`), 256 MiB a file, from its size before it is read (`FILE_BYTES`);
  the reader's own memory is bounded too (`WORK_BYTES`, `MAX_ACCESSOR`, `MAX_INSTANCES`, `JSON_DEPTH`). Every
  error is a `ModelError` with a `code`, `where` (the node, primitive, material, picture or the file) and `remedy`.
  `verify_pictures` decodes each picture once, one at a time.

The proof's made shape part (`made_shell_mesh.py` (removed in stage L1b; a placed model is [made_model.py](../../tools/bake/made_model.py))) reads through it unchanged
otherwise, and its 14 tests pass (`test_model_import.py`, moved in stage L1b to [test_made_model.py](../../tools/bake/tests/test_made_model.py) and [test_model_build.py](../../tools/bake/tests/test_model_build.py), its
frame test taking `to_game`'s new answer). The tests make every file in code: a `.glb` writer, a box and small
pictures for every suite's tests are in [shared_fixtures.py](../../tools/tests/shared_fixtures.py) (`Glb`,
`box_model`, `png_bytes`).

- Checked with [test_model_reader.py](../../tools/bake/tests/test_model_reader.py) (26 tests: each refusal, the
  scene's traversal, the winding under a mirror, each limit at its value and one over, met with no array made) and
  the bake suite's model, made store and made shell tests.
- Known gaps: an external `.gltf` with its files, a second UV set, tangents, vertex colours and several
  materials' bindings are later stages (L1c); charts, collision and materials are as the proof left them.
- Agent use: the reader is reached through `mapmaker asset import` and `asset check`, which come with the asset
  store; until then nothing an agent runs changes.
