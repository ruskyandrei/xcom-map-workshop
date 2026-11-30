### Walls showing one side of their look on both faces, played in the game (EXP-109, F-282)

- [EXP-109](../../research/experiments/EXP-109-wall-sides.md), played unattended in the LWR 2.x lab copy: three
  walls in the look of URB_Bar's other inside wall on its car park (as the look, both faces side A, both side B), a
  baked Build. Each face shows the side it should from either side; a copied face looks as the side it copies (the
  same materials, texture size and upright, its paint, its light); after an HE grenade the faces round the break keep
  their copied material. The broken edges' inside material faced away from the camera and was not seen.
- [F-282](../../research/findings-register.md): what a copied face is and that it draws as the original; the rule
  that a wall's ends draw in the material of the side its face A shows; the looks whose side reaches past the wall's
  middle.
- [exp109_project.py](../../tools/editor/examples/exp109_project.py) writes the project;
  [EXP-109-shots.json](../../research/experiments/EXP-109-shots.json) its marked editor shots.
- [tools/bake/looks.py](../../tools/bake/looks.py) imports `wall_profile` at the top (it had put a folder on the
  path inside a function, which the structure test refuses).
- Checked: the `repo`, `editor`, `lab` suites and the looks and wall tests of the `bake` suite; the built map's three
  meshes read back (W2 with side A's face slots on both faces and side B's empty, W3 the other way round).
