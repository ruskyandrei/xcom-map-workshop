### A model's mesh keeps each identical corner once, takes its file's tangents and lays its light charts by shared edges

The asset library's stage L1c, items 4 to 6, which are one path: what the Build writes of a placed model's mesh.

- **Tangents** ([model_mesh.py](../../tools/bake/model_mesh.py) `frames`): the file's `TANGENT`, now read by
  [model_file.py](../../tools/bake/model_file.py), turned as a direction by its node's transform and the placement's
  scale, its sign turned under each mirror ([made_model.py](../../tools/bake/made_model.py) `placed`); where the file
  gives none, derived as before and averaged over the corners that meet in place, normal, texture coordinates and
  sign, so a curved surface shows no seam, and kept apart where the handedness flips.
- **Joined corners** (`model_mesh.assemble`): a corner is written once in its section where everything the mesh keeps
  of it is the same, so hard edges, texture and chart seams and a back drawn twice stay apart; indices, sections and
  the collision triangles come from the joined corners together, and a layout counts a cut's corners before its
  charts are packed. The made shapes keep `made_mesh.assemble` unchanged, byte for byte.
- **Light charts** ([model_charts.py](../../tools/bake/model_charts.py)): the file's second texture coordinates where
  they are whole, finite, of area and not overlapping within a part (an instance of a reused mesh is a part of its own),
  repacked at world density; else the first set's islands joined only through a shared edge whose ends meet in place
  and texture coordinates (the proof joined through one corner); an island over itself or of no area split into
  pieces facing one way and down to single faces. The asset's `light.charts` (`auto`, `second`, `first`, `split`) may
  ask for one ([asset_store.py](../../tools/viewer/asset_store.py)); one that can't serve is said and the next tried.
  Every mesh's packed coordinates are read again as half floats: placed, inside its rectangle and not overlapping, or
  refused; a single face too big at the density is named with what to do, and the density is never lowered.

Measured on a real model offline (F-532): 62,964 corners written as 30,816 vertices, its 3,844 islands with 9 split
into 4,270 charts. Contracts section 26.5 ([editor-contracts.md](../../research/editor-contracts.md)).

**For agents.** `mapmaker asset show <id>` notes and gives in `data.mesh` the triangles, the vertices joined and the
corners, the charts and the method that served (and why the others could not), the split islands and the lightmap
sizes ([asset_commands.py](../../tools/mapmaking/asset_commands.py), [model_forecast.py](../../tools/mapmaking/model_forecast.py)).

**Checked** by [test_model_mesh.py](../../tools/bake/tests/test_model_mesh.py): an asymmetric normal map against a
reference with exported tangents, the file's and derived, under a mirrored node and a mirrored placement; the file's
tangents and their sign; smooth tangents across a bend and two signs where a quad's halves are mapped mirror-wise; a
box's hard edges, a flat quad's shared corners, a back and a seam kept apart; indices, sections, winding and the
collision triangles against the placed triangles; a layout's count; a made shape's mesh byte for byte; second
coordinates whole, instanced twice, stacked, overlapping and partial; islands only through a shared edge; tiled,
mirrored and missing texture coordinates and the split method; the rounding check's refusals; a face too big.

**Gaps.** Not played: the joined mesh, its tangents and its light charts in the game are the next run's.
