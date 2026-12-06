### The game's high ground read as shapes (made shells audit A7)

A read-only audit for the made shells plan's ground role: the plateau, mud and stone rock pieces, the tall and blocking
rocks and the branch ramps, read across the 28 base maps that place them (1,903 placings of 31 meshes, 85 mesh and
scale pairs), nothing written to the game.

- [made-shells-high-ground.py](../../research/evidence/made-shells-high-ground.py) reads each mesh (its tops and their
  heights, the face profiles below every top to the foot or the next terrace, a ramp's grade and clear width, how
  straight crest and foot run, roughness at grains of 8, 32 and 96, its UV mapping on tops and faces, its collision
  hulls against the drawn top) and each placing (its flags, its tops over the map's tile corner and over its ground,
  the baked floor tiles that name it, drawn and baked floor against collision under every tile middle, the baked links
  climbing onto its top by type, its vertex colours by slope, and what stands at its foot and crest).
- Its output, [made-shells-high-ground-2026-12-04.json](../../research/evidence/made-shells-high-ground-2026-12-04.json):
  per map its level line, per family a summary, per mesh its measures, per material its paint by slope (the
  histogram the paint audit reads), each placing on one line.

Checked by running it over the install's base maps and reading its numbers against the pieces' own (a top at 63.8 over
a one-level piece's pivot, the baked floor on the collision's top, as F-83 has it). The notes are with the paint
audit's change. Gaps: the profiles are read from above (overhangs are counted, not profiled); the dressing is sorted by
mesh name; streamed levels are not read.
