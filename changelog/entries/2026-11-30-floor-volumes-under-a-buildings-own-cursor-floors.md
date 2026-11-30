### A building's own cursor floors no longer make its floors flicker (F-281)

In a made building with cursor floors of its own, the floor under the cursor broke up into black hatched triangles
that shimmered as the camera or the mouse moved. The cursor's floor over a floor's box starts 2 under the box, and the
Build wrote the floor volume on the box itself, so the cursor's floor began in the volume of the storey below: the
game's cut-out box stood a storey low, reached the floor the cursor stood on, and cut it at the slab's own top.

- [tools/bake/buildings.py](../../tools/bake/buildings.py): `make` writes each floor volume of a building with
  `cursorFloors` `DEEP` (12) under its box, and the building volume as far down; the game's own maps have the
  cursor's floor 12 to 16 over its floor volume's bottom. What a floor lists still goes by the boxes.
- [tools/bake/tests/test_buildings.py](../../tools/bake/tests/test_buildings.py) `DeepFloors`: the volumes read back
  12 under their boxes, the cursor's floor starts inside its floor volume, the lists are a plain building's.
- [research/editor-contracts.md](../../research/editor-contracts.md): `cursorFloors` says so.
- [The findings register](../../research/findings-register.md): F-281, with the game's rule as read on its own map.
- Checked: the `bake` and `editor` suites; quick and baked builds of the project that showed it, read back in
  unattended game runs (the cut-out box on the cursor's storey, the floors not cut, the storeys still cut away one at
  a time).
- Known gaps: a building without `cursorFloors` was not looked at; builds made before this change keep the fault
  until built again; a cut outside wall leaves a grey strip along the floor's edge (KB-50, added with this change).
