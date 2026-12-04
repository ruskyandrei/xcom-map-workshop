### A made shape's skin of another map's look brings its material, as a wall face's look does

Found while making the made shells plan's corner block (stage S8): a prefab whose made floor took the Bar's wood
floor (a skin's look naming URB_Bar) failed its Build on the prefab test stage, "skin 1's material ... is not in the
map (its look's map URB_Bar was not staged)". The plan (section 5) has a skin's material brought from its map where
the base map lacks it, as a wall face's look is; the Build only found materials the map already held, so the earlier
specimens each copied a game piece that draws the material to bring it in.

- [made_shell.py](../../tools/bake/made_shell.py) `skin_looks`: the skins of a made shape's request whose look names
  another map than the one built, each (map, material) once.
- [wall_faces.py](../../tools/bake/wall_faces.py) `skin_donors` and `stage`: those skins' materials are staged with the
  face looks' donors, each found in its map by its path and brought as an asset where the map has none of that path;
  a material its map does not hold is refused (`donor-changed`), naming the material.
- [transplant.py](../../tools/bake/transplant.py) stages them with the face donors, and
  [build.py](../../tools/editor/build.py) runs the transplant stage when a made shape has such a skin.
- Checked by [test_wall_faces_build.py](../../tools/bake/tests/test_wall_faces_build.py): the skins found from a
  request (none for the map's own, none without a map), the small scout's hull sheet staged into URB_Bar and found
  there by `shell_materials`, a material the map lacks refused; and the corner block's prefab test, which now builds
  with its floors in the Bar's wood.
- Known gap: a material its map only imports (a ref under zero) is not brought; none of the looks used so far is one.
