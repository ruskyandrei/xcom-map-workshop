### Made ground: rough parts shaded smooth by default, as the game's rock is

Found by the made shells S8 high ground and its second pair of eyes: the rock band's face lit in flat triangles,
nothing like the lumpy ledges beside it.

- **Why:** a rough part's shading was 'flat' unless told (each triangle its own normal), on the word that the game's
  rock is lit so; [land.py](../../tools/shapes/land.py) `rough` wrote 'flat' into every record. The game's rock is not:
  RockPlateau_Piece09 (XComLevelActor_673 on CLrgScout_DeepWoods) has 1,252 corners for its 1,104 points (a normal a
  face would need 6,213), RockPlateau_Piece05 844 for 729: its corners share their normals, but at its texture seams.
- **The fix:** [made_shell_rough.py](../../tools/bake/made_shell_rough.py) takes `SHADING` 'smooth' when a rough part
  gives none (a corner's normal the mean of its moved faces' within `CREASE`, 60 degrees, of its own first facing, so
  a sharp corner of the shape keeps its crease), and `land.rough` writes 'smooth' unless asked for 'flat'. A record
  that names 'flat' keeps it.

Checked: the flat and smooth shading bake test in
[test_made_shell_ground.py](../../tools/bake/tests/test_made_shell_ground.py) gives a part with no shading the smooth
one's normals, its corners sharing one normal a point; the made shell ground tests and the shapes suite.
