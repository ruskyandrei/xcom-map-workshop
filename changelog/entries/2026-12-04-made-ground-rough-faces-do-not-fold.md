### Made ground: rough faces no longer fold over themselves

The shape checks on the S6 specimens' baked build found the rough plateaus, the E10 rise and the E13 tops crossing
themselves, 59 to 383 pairs of faces each. Most crossings were under a unit deep, the worst 5.5, all in the sloping
faces. The rough pattern moved neighbouring points so differently, or into a crease, that faces turned over.

- The pattern's moves are now halved, round by round, at the corners of any face they would turn over or crush to
  under a quarter of its area ([made_shell_rough.py](../../tools/bake/made_shell_rough.py) `unfolded`,
  `KEEP_AREA`, `UNFOLD_ROUNDS`). Built offline:
  - E12's plateaus went from 101 crossing pairs to 0;
  - in E10 only the pairs where its ramp runs into the plateau are left.
- Check G8 tells a fold from parts meeting ([check.py](../../tools/shapes/check.py) `surfaces`). Faces of one joined
  surface that cross must be none. Faces of surfaces that are not joined, crossing as two parts set through each other,
  are to judge.
- Checked:
  - tests `test_made_shell_ground` (a move that would turn a face over at a crease is halved), `test_checks` (a fold
    must be none, unjoined triangles to judge);
  - the made-shell bake tests and the shapes suite.
