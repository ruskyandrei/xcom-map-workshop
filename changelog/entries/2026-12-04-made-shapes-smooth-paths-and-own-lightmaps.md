### Made shapes: paths shade smoothly through small turns, and keep a lightmap of their own size

Two fixes from the made shells plan's first game run (EXP-111) and the texture and light checks.

- A sweep's path point left without a corner is now smooth where the path turns by 30 degrees or less, the profile's
  rule, and a mitre beyond that. `corner: 'smooth'` and `'mitre'` say it outright. Across a smooth point the
  normals are shared, the texture runs along the middle line and the lightmap chart goes on. Before, every point not
  rounded was a crease, so a roof following a curved rim given by its points was lit in hard facets (F-309).
- A closed path that is smooth where it starts takes the repeat nearest its skin's that goes round a whole number of
  times, so its texture meets itself where it began ([made_shell_sweep.py](../../tools/bake/made_shell_sweep.py)).
- A made shape's lightmap keeps its own rectangle at its own density, up to the game's largest texture, instead of
  being fitted into its donor's atlas ([frac_walls.py](../../tools/bake/frac_walls.py)). A shape's donor is any plain
  piece, often a stage's floor plate with a small atlas: the S3 ring's three meshes got 1 by 64 texels each, and the
  other shapes half the game's density (F-310).

EXP-111's notes and findings F-307 to F-312 are written in
[EXP-111](../../research/experiments/EXP-111-made-shells-first-specimens.md) and the findings register.

Checked by new bake tests ([test_made_shell.py](../../tools/bake/tests/test_made_shell.py)):
- a quarter circle given by nine points, with one normal and one u at each point;
- the same points marked mitre, each run its own chart;
- a sharp turn left as it was, and made smooth when asked;
- a ring of 24 points whose texture comes round whole.

The bake suite's made shell tests ran. Not played again: E1, E3 and E7 are to be made again and played.
