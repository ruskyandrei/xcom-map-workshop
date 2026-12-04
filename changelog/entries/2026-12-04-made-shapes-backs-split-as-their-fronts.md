### Made shapes: a two-sided face's back is split as its front

A profile drawn on both sides (`sides: 2`) made its back from the front's corners in reverse order. A four-cornered
face was then split along its other diagonal, so the back's triangles never lay exactly on the front's. In the game
this changes nothing: a face is drawn from its front only. But the shape checks cast rays that meet front and back
alike, and G2 reported the backs of EXP-112's vaults and roof sheet as seen.

- A back now takes the front's corners turned round about the first, [a, b, c, d] to [a, d, c, b]. It is split into
  the front's own triangles, facing the other way. This is `made_shell_profile.back_order`, used by the sweep and
  its turned ends, the turn and the loft.
- The shape checks' scene counts a triangle with such a twin as two-sided ([geometry.py](../../tools/shapes/geometry.py)
  `doubled`), as a material that draws both sides is counted.
- Checked:
  - tests `test_made_shell_parts` (a back is its front turned round) and `test_geometry.Doubled`;
  - EXP-112's vault and roof sheet built again: every triangle has its twin;
  - the made-shell bake tests, and the shapes and viewer suites.
- Builds made before this keep their old backs, which G2 still reports.
