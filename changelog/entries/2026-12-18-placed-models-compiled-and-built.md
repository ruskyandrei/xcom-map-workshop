### A placed model is compiled and written into the map with its own textures

A made piece of kind `model` (a model of the user's assets) now goes through the compiler and the Build's map edit,
replacing the proof's made shape `mesh` part and its skins' `custom`.

- **The compiler** ([model_edits.py](../../tools/editor/model_edits.py), a compiler family): the record checked by
  asset_refs' one rule; durability, a state, blasts, a partner and a tint refused on a model with their reasons; the
  asset taken from the build's capture ([asset_pins.py](../../tools/viewer/asset_pins.py)), its revision noted where
  the record names another; the donor chosen in the map being built ([model_donor.py](../../tools/viewer/model_donor.py),
  the record's `from` a hint); the copy boxed by the model's own geometry at its scale, never its donor's; cut into
  `<actor>_part<k>` copies where one mesh can't hold it; listed in a building floor by its own box and taking none of
  its donor's lights or loot; its flags a structure's (it blocks walking and sight, gives cover, takes mouse hits, is no
  floor), its asset's flags over them and the placement's over those, with a floor turned on making it a deck
  ([made_cursors.py](../../tools/bake/made_cursors.py)). The report gains `models` (a row a placement: its id, asset,
  revisions named and taken, digest, scale, cuts, donor, slots) and `assets` (each asset's capture state and the
  placements it serves). The Build's request carries the compiler's `build` (digest, cut, placement, roles, collision,
  box), which no client's record may hold.
- **The flags** ([piece_flags.py](../../tools/viewer/piece_flags.py) `model_roles`, `model_collides`, and their twins
  in [piece_flags.js](../../tools/viewer/web/piece_flags.js), held to `piece_flag_cases.json`).
- **The meshes** ([made_model.py](../../tools/bake/made_model.py)): the asset's geometry under the placement's signed
  scale (positions times the factors, normals by the inverse transpose, two corners of each triangle swapped where the
  scale mirrors), actor and component left at scale one (F-319); a chart an island of the model's unwrap; one mesh while
  every corner and the lightmap fit the real limits (65,535 corners, 1,022 texels inside a 1,024 texture), else cut
  between triangles in their order (F-437: the proof cut every 2,500 triangles); a hull round each part from the
  corners farthest out in 32 directions (the proof's, kept: a true hull of each part's every corner through
  `hulls.hull_element` took 3.6 s for 2,000 points). One mesh a variant (content digest, signed scale, collision mode,
  light density, cut), shared by every placement of it.
- **The writer** ([model_writer.py](../../tools/bake/model_writer.py), called by
  [frac_walls.add_walls](../../tools/bake/frac_walls.py)): the meshes in the made pieces' package `XComMapEdGeo`, each
  slot's instance and its textures once a content in its added group `XComMapEdGeo.Materials` (as the game's content
  packages inside a map keep theirs, net indices counted with the package's), names bounded with the content's digest;
  the component's Materials its slots' instances; the control instance brought into a map other than URB_Bar by the
  staging ([wall_faces.py](../../tools/bake/wall_faces.py) `skin_donors`). The copy tool
  ([native_copy.py](../../tools/bake/native_copy.py)) shows the copy, sets its collision, writes its flags, seeds its
  tiles, takes `--assets` and `--asset-cache`, and its manifest section lists each model's materials and a `models`
  table of what was written.
- **The material** ([material_make.py](../../tools/bake/material_make.py)), fixed by L0's audits (F-433): the packed
  mask stored sRGB, each value saved as its sRGB code so the shader reads what was painted; the normal map linear with
  `TC_Normalmap`, `TEXTUREGROUP_WorldNormalMap` and `UnpackMin` -1, colour and mask at the class's defaults as the
  game's own save them; colour filtered in linear light, normals made unit again each mip; sides a power of two to 1,024
  (512 for the mask); mips through the threaded `dxt1.encode_mips`, kept under `<cache>/materials/custom/<key>/`;
  `EmsValue` 1. Several slots are made, a section each.
- **The proof's leftovers** removed: `made_shell_mesh.py`, its `mesh` part and the `custom` skin in
  [made_shell.py](../../tools/bake/made_shell.py), the hook in `frac_walls.add_walls`, the `XCOM_MODELS` setting in
  [run_tests.py](../../tools/run_tests.py) and the proof's modules in `made_store.SOURCES`. Its 14 tests:
  the reader's four (a box's triangles, a node's move, the game's frame, a file that is no .glb) are the reader's own
  tests; the part's six and the textures' four moved onto the kind in
  [test_made_model.py](../../tools/bake/tests/test_made_model.py) and
  [test_model_build.py](../../tools/bake/tests/test_model_build.py) (the custom skin's now that it is refused). The
  13 December ledger entry and EXP-146 keep their words, their links to the removed files turned into names.

Checked: `run_tests.py editor -k test_compiler` (458, with
[test_compiler_model.py](../../tools/editor/tests/test_compiler_model.py)), `bake -k test_model_build -k test_made_model
-k test_made_store -k test_made_shell -k test_shell_build -k test_wall_faces -k frac_walls -k test_made_cursors`
(test_model_build builds two equal placements, a mirrored one and a second asset of the same name into the install's
URB_Bar and reads the package back), `viewer -k test_prefabs -k test_piece_flags -k test_model_donor -k test_asset_refs`,
the `node` suite and the `repo` suite.

Known gaps: the Build's own stages (build.py's capture, `--assets`, the manifest's asset table, Play and the queue)
pass the capture in the next change of this stage; until then only the copy tool's command line and the tests make
models. Not played in the game: the materials group's net indices follow the game's own content packages, which a game
check settles. Plain Enemy Within could not be read (no plain install here): URB_Bar and its control are Firaxis's on
both.

Agent use: none of `mapmaker`'s yet (its `Doc.model` is the next stage's); the compile report's `models` and
`assets` rows and the copy tool's `--assets` are what an agent reads and drives.
