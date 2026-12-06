### Made ground: a surface's land blocks fitted to its top as the game's line check meets it

Found by S1's large prefab built again with a ground surface at the heights limit (128 by 128 heights, cell 24,
gentle hills 48 deep): check P10 found 60 of its 1,024 floor tiles standing up to 8 units off their collision.

- **Why:** the cooker keeps one of two face normals within about 1.4 degrees of each other (hulls.PARALLEL, UE3's
  GenerateHullData), and the game's line check takes a convex piece's saved face normals as its only axes
  ([tile_world.py](../../tools/bake/tile_world.py) `_line`). A large block whose top tilts gently loses one of its
  top triangles' normals (to level, or to the other triangle's), and a trace down meets it on the plane of a kept
  normal through the corner farthest along it: up to the block's highest corner.
- **The fix** ([made_shell_surface.py](../../tools/bake/made_shell_surface.py)): `_game_height` gives the height a
  trace down meets a block's piece as the line check does (the lowest plane of its kept upward normals, the higher
  outcome where the cooker's order picks between two near-parallel normals), and blocks are fitted to that; it
  agrees with tile_world's trace of the built element (32.16 at the large surface's worst tile). Limits too tight for
  400 pieces are loosened by an eighth at a time, not doubled, and a twisted cell's two pieces count toward the 400.
- **Result:** the large surface's 376 pieces keep its 1,024 floor tiles within 4.3 of the drawn ground (6 tiles over
  P10's 4, at the limit of 4.8 its 400 pieces allow); E12's mound passes.

Checked: a new bake test in [test_made_shell_ground.py](../../tools/bake/tests/test_made_shell_ground.py) (a gently
tilted surface traced by tile_world's line check against its pieces, within the standing limit: fitted to the
corners' upper hull alone it was one block 9 off); the made shell bake tests; S1's large prefab saved, read back
unchanged, previewed and built in a quick prefab test, P8 to P12 run on it.

Known gaps: a surface whose heights need more than 400 pieces at the standing limit has some feet over 4 (P10 lists
them); the clipped blocks at the outline are fitted as whole blocks.
