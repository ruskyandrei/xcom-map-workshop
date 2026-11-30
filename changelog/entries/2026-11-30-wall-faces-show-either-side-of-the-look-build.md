### The Build makes a made wall whose faces show either side of its look (wall sides, stage A: the Build)

A free-form wall's numbers take an optional `sides` {A, B}: which of its look's two sides each face shows ('A' or
'B'; a face left out shows its own). Most of the game's wall looks draw one thing on one side and another on the
other (brick outside, plaster inside); with `sides` a wall can show the same side on both faces. Nothing new goes
into the map: a face showing the other side takes that side's half of the look's recipe, drawn in materials the
wall's copy already binds, and the side it no longer shows leaves its face slots empty.

- [tools/bake/wall_profile.py](../../tools/bake/wall_profile.py): `sided` copies the shown side's outline, strips,
  face slots, splits and face textures onto the face, each texture mirrored along the wall about the frame's origin
  (u at x read at -x), so the face shows what that side shows, read the right way round from its own side, and a
  wall that shows one side on both faces looks the same turned round (Flip sides). `free_shape` takes `sides` before
  it resizes the outline. A side that reaches in past the wall's middle (30 looks: the UFO and supply ship walls,
  some warehouse walls) crosses itself on both faces at the look's own thickness: refused (`thickness`), its words
  saying how far apart the faces must be (`least_faces`). `shown_sides` checks the field (`sides`), `tidy_sides`
  gives the spelling a project keeps.
- [tools/bake/frac_wall.py](../../tools/bake/frac_wall.py): `free_shaped` passes `sides`, `check_free` checks it,
  `build` gives the built wall its `sides`.
- [tools/bake/frac_walls.py](../../tools/bake/frac_walls.py): `painted` reads a copied face's paint from the side it
  shows, at the place mirrored end for end (`copied_halves`, `made_span`).
- [tools/bake/looks.py](../../tools/bake/looks.py): the page's listing gives each wall look `sides` (`side_facts`:
  whether its two sides draw alike, and the least distance between the faces for each side on both); the compiler's
  atlas note reads the sides a wall's faces show (`shown_faces`).
- Tests: [test_wall_sides.py](../../tools/bake/tests/test_wall_sides.py) (every catalogued look built with each side
  on both faces at an odd size, with a gap and a leaning end; the twin of a sample, measured again, draws its sided
  recipe; a split wall's pieces carry it and the texture goes on across a cut; the paint; the numbers),
  [test_wall_profile.py](../../tools/bake/tests/test_wall_profile.py) (the recipe step, on every catalogued look: a
  copied face at (x, z) is the source side at (-x, z)), [test_looks.py](../../tools/bake/tests/test_looks.py) and
  [test_free_build.py](../../tools/bake/tests/test_free_build.py) (a sided wall built into URB_Bar: side B's face
  slots empty, side A's on both faces).
- Checked: the wall and Build tests of the `bake` suite (266 tests, walls without `sides` unchanged). Not played yet.
