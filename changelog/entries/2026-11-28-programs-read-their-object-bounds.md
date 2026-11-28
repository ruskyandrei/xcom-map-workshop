### The Game look's programs read their piece's bounds: no dancing light spots on rain puddles

In the Game look, the rain puddles of the intro level (Basic Training, `Act1_IntroLevel`) showed soft bluish light
spots that jumped about the ground every frame; the game shows none. The puddles' material
(`FX_Water.Rain_Runoff.MInst_Gutter_Water_Patter`, `_Patter_E`, on `ASE_Puddle_Simple` and `ASE_Puddle_Rivulets`)
multiplies the ground by a sparse reflection texture whose UVs a scrolling noise normal map bends, and tiles that noise
by `0.004 x` the object's radius (UE3's ObjectWorldPositionAndRadius, the program's engine constant
`objectWorldPos`). The page never set that constant, so every program read its offline stand-in `[0, 0, 0, 1]`: a
radius of 1, the noise read from one point for the whole puddle, the same bend everywhere, and the reflection's blobs
carried whole across the puddle as the noise scrolled. With the puddle's own radius (66 to 451 units here) the noise
tears them into fine glints, as in the game. Four midground building materials (their windows offset by their place)
and the moths (lit from their system's centre) read the same constant.

- **Changed:**
  - [material_program.js](../../tools/viewer/web/material_program.js) `programGlsl(program, outputs, { objectBounds })`:
    with `objectBounds` the constant is a varying the vertex shader makes from the mesh's bounding sphere (the
    `OBJECT_BOUNDS` attribute, `progBounds`) and the model matrix: the centre carried into the world in the game's
    axes, the radius by the matrix's largest axis scale, as UE3 carries a component's bounds. Without it, a uniform as
    before. The result says whether the program reads the constant (`object`).
  - [scene_pieces.js](../../tools/viewer/web/scene_pieces.js): pieces' programs ask for it (a material is shared by
    every piece of its kind, so a uniform can't hold one piece's value); `programBounds` puts the mesh's sphere (its
    box's centre and its farthest vertex, as UE3 makes a mesh's bounds; not the glTF loader's `boundingSphere`, the
    sphere round the box) on the geometries of `buildRoot`'s and `drawLook`'s parts whose program reads it.
  - [effects_preview.js](../../tools/viewer/web/effects_preview.js): a particle program's constant is filled each step
    with the box its particles fill (`placeObject`), in the world, half its diagonal for the radius.
  - [editor-contracts.md](../../research/editor-contracts.md) says what `objectWorldPos` holds and where each comes from.
- **Checked:** `node` ([material_program_test.mjs](../../tools/viewer/tests/material_program_test.mjs): the constant a
  uniform by default and a varying with `objectBounds`), `repo`, `viewer -k material -k program -k effects_draw -k
  likeness`. In the browser on a test server with the intro level: the puddles' radii are the export's mesh bounds
  (166.56 and 416.50 at scale 1), no shader errors, the moths' constant their emitter's place; beside the statue, the
  soft round spots shown with the radius put back to 1 are gone with the fix, the puddles dark and wet with faint fine
  glints. `browser_smoke.py --only skins,map-lights` and `--only likeness` pass on the Bar.
- **Known gaps:** a picture's geometry (the look picker's samples, thumbnails) gets no bounds attribute and reads
  WebGL's default, a radius of 1, as before. Not compared with the game in a game run: the game's puddles were
  described, not shot.
