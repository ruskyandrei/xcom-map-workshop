### Made shapes: an opening's hole in the collision meets its drawn jambs at any tolerance

A loft's and a turn's collision now place an opening's hole along the part where the drawn surface has it, whatever
the shape's `tolerance`. Before, both measured the opening's s as the part is drawn at a tolerance of 1.5, so at
another tolerance the hole and the drawn jambs could be a fraction of a unit apart.

- **Loft.** [made_shell_loft.collision](../../tools/bake/made_shell_loft.py) takes the shape's tolerance and skins
  and builds the drawn loft exactly as `build` does, openings included. A distance along a loft is the mean over a
  row's points, so the drawn line's points are what set it.
- **Turn.** [made_shell_turn.collision](../../tools/bake/made_shell_turn.py) measures its reach (the radius an
  opening's s is measured round) at the shape's tolerance.
- [made_shell.solids](../../tools/bake/made_shell.py) passes the shape's tolerance, and its skins for a loft.

Checked with two new tests in [test_made_shell_parts.py](../../tools/bake/tests/test_made_shell_parts.py). A lined
loft at tolerances 1.5 and 12, and a barrel turn whose widest place is its arc at 1.5, 6 and 12: a point 0.05 into
the opening beside each drawn jamb is in no collision piece, and one 0.05 out of it is in a piece. At 6 and 12 the
turn failed this check before the change. Suites: bake `-k made_shell`, editor `-k MadeShapes`, repo.

Known gap: an opening's t (up the profile) is still measured along the collision's own line, which may be cut at a
coarser tolerance than the drawn line. On a profile's arcs the hole's sill and head can therefore lie a little off
the drawn ones.
