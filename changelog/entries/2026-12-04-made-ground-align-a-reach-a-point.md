### Made ground: lining a crest up with the tiles takes a face's reach a point and points that stay

For the made shells S8 high ground's second version, whose face changes round its outline (steep blocks and gentler
ones, an overhanging lip here and a long foot there) and whose ramps meet straight stretches of crest laid between the
tile middles.

- [land.py](../../tools/shapes/land.py): `align(ring, reach, grid, fixed)` moves a crest ring as `plateau`'s
  align='tiles' moves its outline (no tile middle from the crest to 8 past the foot, the moves even round the ring),
  for a generator that makes its own face round a top. Its `reach` may be one number a ring point, each point's band
  its own; a `fixed` point stays where it is. `faces_tiles` and `folds` take a reach a point too (a middle the larger
  of its nearest stretch's two ends').

Checked: a new shapes test in [test_land.py](../../tools/shapes/tests/test_land.py) (S8's curved outline with a reach
of 22 to 34 round it and four points fixed: every middle cleared, no fold, the fixed points unmoved; 30 to 48 cleared
too; a reach a point read point by point), the shapes suite.
