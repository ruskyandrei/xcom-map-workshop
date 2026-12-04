### Made ground: rough parts cut to different grains meet point for point

The rough cuts each part on its own, every edge halved until it is no longer than half the part's finest grain. Two
parts at different grains that share an edge are cut differently along it. The made shells S8 high ground has its top
rough at a grain of 96, cut to 48, and its face at 32, cut to 16. The face's cut points stood on the top's crest edges:
26 to 41 units long on the top's side against 10 to 14 on the face's. These are T-junctions, open edges on both sides
of the crest, which the shape check's G3 found at three places and which the game draws as a broken line of sky along
the crest.

- [made_shell_rough.py](../../tools/bake/made_shell_rough.py): `conform` splits each rough triangle where a point of
  the shape's open edges stands on one of its own open edges. A point counts when it lies within `ON_EDGE` of the
  edge, between its ends. The split fans from the triangle's middle through its corners and those points, with their
  normals, texture and colour taken along the edge. A point nearer than `MERGE` to an end, or to the last point taken,
  is taken as that one, so no sliver is cut between the two.
- [made_shell.py](../../tools/bake/made_shell.py): `faces_of` conforms the rough parts' triangles once every part is
  made.

Checked:
- A new bake test in [test_made_shell_ground.py](../../tools/bake/tests/test_made_shell_ground.py): a top rough at
  96 over a face at 96 and 32 is open only along its foot, its top still level and covering its square. Without
  `conform` the test fails on the crest's open edges.
- The made shell ground tests and the full bake suite.
- On the S8 high ground's record, the open edges over the ground fell from 156 to the face lofts' own ends under the
  ramp's head.
