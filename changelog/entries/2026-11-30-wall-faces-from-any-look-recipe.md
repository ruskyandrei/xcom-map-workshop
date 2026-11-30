### A made wall's face can show a side of another look (the recipe)

A free wall's `sides` may now name, for a face, a side of another look: `{look: {mesh, measure}, side}` beside the
letters of before. That look is shaped alone at the wall's faces, bottom, top and band, as a wall of it would be, and
its face put on the wall (its outline, strips, face slots, storey splits and textures, its own texture rise); its
material slots come after the wall's own look's, the mesh's sections their sum. The wall's own look (its body) keeps
the caps, the broken edges' inside faces, colours, cells, collision and lightmap. The outline is checked whole, and a
side reaching in past the middle is refused with the distance the faces need.

- [tools/bake/wall_profile.py](../../tools/bake/wall_profile.py): `face_look`, `own_sides`, `other_faces`, `faced`,
  `faced_least`; `shown_sides` and `tidy_sides` take the new values (a face of the wall's own look written as its
  letter); `thickened` can leave the check to `faced`.
- [tools/bake/frac_wall.py](../../tools/bake/frac_wall.py): the face's texture rise read per side
  (`Profile.uzs`, `uvShiftZSides`); `check_free` refuses a face whose look has no recipe; `build` gives each such face's
  look, side and first slot (`faces`).
- [tools/bake/looks.py](../../tools/bake/looks.py): `resolved` puts the faces' looks' recipes in from the catalogue
  (`resolved_faces`).
- [tools/bake/frac_walls.py](../../tools/bake/frac_walls.py): `copied_halves` reads only the faces of the wall's own
  look.
- Tests: [test_wall_faces.py](../../tools/bake/tests/test_wall_faces.py): pairs of catalogued looks built at an odd
  size with a gap and a leaning end, each face as on a wall of its look alone (slot and texture at every height, a
  band too), soundness, one other look on both faces taking its slots once, the thickness refusal, split pieces, the
  numbers' check and spelling.
- Checked: the new tests and the bake suite's wall, look, split and free-build tests. The Build's materials and paint
  for such a face, the editor and the compiler come in the next steps.
