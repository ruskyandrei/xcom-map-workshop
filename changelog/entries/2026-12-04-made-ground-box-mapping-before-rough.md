### Made ground: a rough face is box mapped from the side its face had before the rough

Found by the made shells S8 high ground and its second pair of eyes: hard rectangular seams and checkers of square
blocks on the rock band.

- **Why:** box mapping ([made_shell_skin.py](../../tools/bake/made_shell_skin.py)) lays each face's texture from the
  side it faces most, and a rough part's faces are its triangles after the rough: on a steep face the pattern tilts
  some triangles past 45 degrees, which were mapped from above while their neighbours were mapped from the side, a
  square of texture each.
- **The fix:** [made_shell_rough.py](../../tools/bake/made_shell_rough.py) gives each triangle of a rough part its
  face's facing before the rough (`mapNormal`), and box mapping lays the texture by it, so one face keeps one side.
  Where a smooth face turns past 45 degrees the mapping still changes side along a line (box mapping's own seam); a
  face meant to carry its texture along it takes map mode 'run' instead.

Checked: a new bake test in [test_made_shell_ground.py](../../tools/bake/tests/test_made_shell_ground.py) (a rough
plateau's steep face, some of whose triangles the rough tilts past 45 degrees, mapped from the side all over), the
made shell ground tests.
