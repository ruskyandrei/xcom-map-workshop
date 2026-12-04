### Made shapes: a flat end filled across a game section's near-straight runs has no slivers

A game piece's section often has runs a hair off straight: the abductor's roof edge has three points bending 0.2
degrees and three bending 0.8. A sweep, loft or turn carried on from it and closed by a flat end filled that end by
ear clipping, which made a sliver (or a triangle of no area) of each such three; merging the triangles into convex
pieces could not take them away, since a merge across such a corner was not quite convex. The made bow's vault had 4
triangles of no area and 8 slivers at its two flat ends, which the shape checks list as must be none (G8).

- [outline.convex_pieces](../../tools/bake/outline.py) takes `straight`: a corner bending less than that counts as on
  a straight run, either way, when two pieces are merged. The ends of a sweep, a loft and a turn
  ([made_shell_sweep.py](../../tools/bake/made_shell_sweep.py), [made_shell_loft.py](../../tools/bake/made_shell_loft.py),
  [made_shell_turn.py](../../tools/bake/made_shell_turn.py)) pass `outline.NEAR_STRAIGHT`, a degree.
- A flat face of four corners or more ([made_shell.py](../../tools/bake/made_shell.py), a plate's or an end's) whose fan
  from its first corner would hold a corner under a degree is fanned from the corner whose fan's least angle is the
  largest, or from its centre where that is larger still. Other faces are written as before.
- Checked: `test_made_shell_parts.FlatEnds`: a sweep and a loft of such a section, both ends flat, have no end
  triangle under half a degree or of no area, and the end's triangles still cover the section; `convex_pieces`
  merges across the near-straight corners only when asked (both fail with the change turned off); the bake, shapes
  and editor suites.
- Found making the made shells plan's stage S8 bow, whose vault halves are the abductor roof edge's section carried
  along the horseshoe's ridge.
