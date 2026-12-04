### Made shapes in the ground role: the surface part, rough on any part, paint by slope, land collision

The made shells plan's stage S6, its part in the kind: a made shape of `role: 'ground'` now has a part and a
collision of its own, and any made shape can be rough and painted.

- **The surface part** ([made_shell_surface.py](../../tools/bake/made_shell_surface.py)): heights over an outline on
  a grid of 24 to 48 units a cell, the heights one row of numbers (16,384 at most, the limit already held), its edge
  falling to its bottom by a profile (`edge`: points out and down from the top's line). A cell inside the outline is
  its quad of heights (split along its flatter diagonal), one the outline crosses keeps its part inside, cut along
  the outline, which is first cut at every grid line, so the cells and the edge share every point: closed but for
  its bottom, whatever the outline (concave, curved, along grid lines). Smooth, its texture flat on the top and along
  and down the edge; each face's cut is its grid row, so a large surface is made as meshes cut along grid lines.
- **Rough** ([made_shell_rough.py](../../tools/bake/made_shell_rough.py)): `rough: {seed, layers: [{grain, depth}],
  shading, level}` on any part. Its faces are cut into triangles, every edge longer than half the finest grain split
  at its middle by its own length (two faces sharing an edge cut it alike), then each point moved along its normal by
  seeded value noise in layers, in the record's frame. A level area's points and the part's own open edges (where
  it meets the top, the ground, its end) are not moved, the pattern coming in over two edges; faces flat-shaded or
  smooth (creases kept). The same seed gives the same points.
- **Skins** ([made_shell_skin.py](../../tools/bake/made_shell_skin.py)): map mode `box` (each face from the direction
  it faces most, for faces a mapping from above would smear) and `paint: {level, steep, from, to, seed, wobble, grain,
  edge}`: each corner's colour between a level and a steep colour by the slope there (its faces' mean normal, so
  faces sharing a point share its colour), the border uneven by a seeded pattern, the last ring at the foot painted to
  an edge colour. The paint catalogue ([looks/paint.json](../../tools/bake/looks/paint.json)) is read: whether an
  instance mixes by painted colour, and the colour that brings each of its layers (RockPlateaus_Ground: rock with red
  and green empty, grass by red, leaves by green).
- **Collision `land`** ([made_shell_land.py](../../tools/bake/made_shell_land.py)), the ground role's default: a plate
  (a top) its outline's convex pieces from its bottom up; a sweep a convex piece under each stretch of its profile
  simplified to 2 units, along each run of its path (a path at one height simplified in plan first); a surface its
  grid's blocks within 3 units of its heights where they are under 45 degrees (the collision's tolerance where
  steeper; at most 400 blocks, taken more loosely past that) and pieces under its edge; a turn filled. Made from the
  parts before they are rough, so a rough top's tiles keep their level.
- **The compiler** ([made_edits.py](../../tools/editor/made_edits.py)): notes `shell-paint` (a painted skin whose
  material mixes nothing by painted colour; a ground skin whose material does, with no paint: drawn in its one colour)
  and `shell-rough-top` (a rough ground part with no level area whose pattern may move its drawn top more than P10's 4
  units off its collision, or tilt it past 10 degrees).
- **The page** ([made_shells.js](../../tools/viewer/web/made_shells.js)): a surface's box until its mesh loads, the
  ground role's collision words, rough parts and painted skins said; the preview draws the paint (its colours go with
  the mesh, as the Build writes them).
- **Docs:** [ARCHITECTURE.md](../../ARCHITECTURE.md) row, [editor-contracts.md](../../research/editor-contracts.md).

Checked: `test_made_shell_ground.py` (bake: surfaces closed but for their bottom over a mound, a star, arcs and an
outline along grid lines; the top's plan the outline's and its grid heights exact; texture; numbers checked; a
surface of 16,384 heights made as two meshes under the limits and one more refused by name; rough's seed, cut, level
areas and open edges kept, shading, what it does to a top measured; paint by slope, its seeded border and edge ring,
box mapping, the catalogue's layer colours, the notes; land collision on a plateau, a mound and a ramp against the
drawn ground; a rough painted mound built into URB_Bar and read back: painted, its collision elements, walked on and a
floor), compiler tests (`MadeGround`), the viewer's preview test, `made_shells_test.mjs`; the bake files of made
shapes, editor `MadeShapes`, viewer `Shells`, node and repo suites.

Known gaps: nothing of it seen in the game yet (experiments E10 to E13); a surface's lightmap chart is its plan, so a
steep surface's light is stretched; a mound's land collision takes many elements where units stand (114 for a mound
of 20 by 20 cells), its cost in Long War's checks unknown until E7; a loft (stage S5) has no land collision of its
own yet.
