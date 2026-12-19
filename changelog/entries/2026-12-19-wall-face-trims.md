### A made wall's faces take their trims apart from what they show, or none

A free-form wall's face names what its trims are apart from what it shows: its sides entry grows `trims` (`'none'`, a
side of the wall's own look, or `{look, side}` of another look; left out, those of what it shows), and `trim`, a
material on that face's trims alone ([made_materials.py](../../tools/viewer/made_materials.py) and its page twin
[made_materials.js](../../tools/viewer/web/made_materials.js), on the shared
[cases](../../tools/viewer/tests/made_material_cases.json); `set_trims`, `trims_of`). Every `sides` value saved before
reads as it did, and project schema 24 and prefab schema 12 grow in place.

- **The shape** ([wall_profile.py](../../tools/bake/wall_profile.py) `faced`): a face keeps its surface (its face
  slots, textures, storeys' splits and texture rise) and takes the outline across its side from its trims, that look's
  side shaped alone at the wall's size, its trim strips in that look's slots after the faces' looks (one look once,
  `faces` naming it `'<face>.trims'` for its donor's materials and paint: [wall_faces.py](../../tools/bake/wall_faces.py),
  [frac_walls.py](../../tools/bake/frac_walls.py) `painted`). The outline is checked whole; openings, a leaning end,
  a mirrored face, a stretched wall's bands and a split wall's pieces take it ([frac_wall.py](../../tools/bake/frac_wall.py),
  [made_split.py](../../tools/bake/made_split.py) unchanged, [looks.py](../../tools/bake/looks.py) `resolved`).
- **Trims None** (`flat_side`): one flat surface on the face's plane from foot to top in its surface's slots by height,
  its band the first face slot up to the storey's split as before. What changes: the outline on that side stands on the
  face's plane, so the wall is that much thinner there (the CROWN look's trims stood 4 proud of its faces, the extent
  across going from 24 to 20 with one face bare, 16 with both); its collision, cells, seed, caps, ends and inside faces
  are its look's, so its cover and tiles are unchanged. A leaning end's corners reach along the wall by the lean times
  the outline's reach, so a wall with both faces bare has its end cells a little nearer the end. The compiler notes it
  (`trims-none`, with how far in the face stands) and warns of a face whose look draws no face there (`trims-no-face`:
  it keeps its trims).
- **The crown is each face's Trims** (the plan's section 40, answer 2): `A.trim` and `B.trim` go on the slots of that
  face's trims ([made_zones.py](../../tools/bake/made_zones.py) and [made_zones.js](../../tools/viewer/web/made_zones.js)
  on the shared [cases](../../tools/bake/tests/made_zone_cases.json); [zone_edits.py](../../tools/editor/zone_edits.py)),
  before the wall's one `materials.trim`, which keeps reading as every trim and cap slot no face draws. No slot is made:
  where a look draws both faces' trims and its caps in one slot, a face's trims named alone show there too (noted).
- **The page's mesh** (`GET /generated/fracwall.glb`, [generated.py](../../tools/viewer/generated.py)) takes the same
  `trims`, and counts a trims look's sections; the page's own tables ([wall_faces.js](../../tools/viewer/web/wall_faces.js)
  `faceLooks`, `trimsLookOf`) count them in the same order and keep a face's trims through every change of what it shows.
- Documents: the contracts' section 25a (the record, the slots, the Build's trims and the crown).

Agents: a generator's `d.wall(sides={'A': {'trims': 'none'}})` and `materials={'A.trim': path}` reach it now through
the record's one rule (piece_sources.zoned); the map maker's own help, operation and skill text come with stage M3b's
agents item.

Checked: [test_wall_trims.py](../../tools/bake/tests/test_wall_trims.py) (None and another look's trims on a CROWN wall
with a doorway, a window and a leaning end: the outline, slots, textures, collision and cells; one look once; a strip
with no texture of its own; a face of trims alone; a stretched wall's pieces; the refusals and the spelling; the slot
table against the mesh), the shared case files on both sides, `test_compiler_zones` (the Build's numbers, the notes, a
face's trims named alone, the wall's trim as before), `test_wall_faces`, `test_wall_sides`, `test_wall_profile`. The
Builds of the recorded inputs compared with the base, byte for byte (`build_outputs.py`).
