### The Build's tile rule gives cover beside a piece that collides by its triangles (F-288)

A piece whose mesh has no simple collision (the farm's hay bales, a metal ladder, a trash can) is met by its
triangles. The Build's own reading of the game's tile build got three things about a box against a triangle wrong,
and gave the tiles beside such a piece no cover: on CsmallScout_Farm as the game ships it, 130 of the 131 sides the
bake gives cover on. A Build writes those tiles before the battle's rebuild works them out again (what the game
reads at its start, F-157), and writes a marked diagonal tile for good.

- [tools/bake/tile_world.py](../../tools/bake/tile_world.py):
  - `Triangles`: a triangle's front is the side its corners run clockwise from, as the game's meshes have them; the
    normal pointed the other way, so a line from above passed through a bale's top (its climb read as over, not
    onto) and a box met a bale's far side from inside.
  - `_sweep_tris`: a box meets a triangle from either side (a line still from its front only), and its normal is the
    separating axis its contact came on, set against the sweep (the triangle's normal, the box's faces, the nine
    edge crosses), not the triangle's own normal: a box that meets a strand of a bale's rough side by its edge gets
    the way it came.
- [tools/bake/tests/test_tile_rule.py](../../tools/bake/tests/test_tile_rule.py): `TriangleSweeps` (a triangle's
  front, a box from either side, a line from the front only, the contact's normal on a strand lying flat) and
  `FarmBales` (four tiles beside CsmallScout_Farm's bales give the bake's cover bit for bit, with its place; reads
  the install).
- [research/native/cover-build.md](../../research/native/cover-build.md): section 4's world trace and section 9's
  first item say what a box does against per-triangle collision.
- [The findings register](../../research/findings-register.md): F-288.
- Checked: every straight cover direction of CsmallScout_Farm's floor tiles against its bake (6,729 directions: 142
  of 142 toward a piece met by its triangles the same, where 1 of 131 was, and the 11 the old reading met nothing on;
  the 126 tiles whose cover a bale gives the same bit for bit, step-outs and climbs included);
  `research/evidence/tile-build-check.py` on twelve maps with six sampled regions each, before and after: the farm's
  cover tiles 89.5% to 98.4% exact and its flags 98.9% to 99.3%, the other eleven maps' figures the same to the
  digit; the bake suite's tile, cover, link and diagonal tests, the repo suite.
- Known gaps: a box that starts touching a triangle is passed by, as before (not read in the exe); builds made
  before this change keep the tiles they wrote until built again, and the battle's rebuild still has the last word
  on all but marked diagonal tiles.
