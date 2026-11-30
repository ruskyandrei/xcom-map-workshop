### The Build, compiler and editor's server make a wall whose face shows another look

A made wall whose face shows a side of another look is now built as it is drawn: its mesh's slots for that face come
after its own look's, and its copy's Materials are its own donor's followed by that look's donor's, slot by slot (on
every catalogued wall look the donor's component binds every slot of its mesh, all forced exports of its map). A look
of another map has its materials brought into the map as assets with what they need (a face of the ice cream shop's
look on URB_Bar: three materials, 34 KB, brought once for two walls, their textures already in the map). That face's
paint is read from its look's donor (mirrored where it shows the donor's other side); where that donor paints none,
its look's face colour.

- [tools/bake/wall_faces.py](../../tools/bake/wall_faces.py) (new): a request's face donors (the catalogue's
  placing), those of another map, the materials staged, what the Build needs of each face, the copy's Materials.
- [tools/bake/transplant.py](../../tools/bake/transplant.py): `stage_edit` brings those materials and gives each copy
  with such a face that map's file (`faceFiles`); a donor gone from its map is refused as a foreign copy's is.
- [tools/bake/frac_walls.py](../../tools/bake/frac_walls.py): `add_walls` writes the copy's Materials and reads each
  face's paint (`painted`'s `faces`); the record lists the faces' looks (`faceLooks`).
  [native_copy.py](../../tools/bake/native_copy.py) hands `faceFiles` through.
- [tools/editor/made_edits.py](../../tools/editor/made_edits.py): a face of another look is checked (a catalogued
  look; one of the wall's own written as its letter), its copy given `faceDonors` and the wall a note saying where
  the look comes from; [compiler.py](../../tools/editor/compiler.py) and
  [native_edit.py](../../tools/editor/native_edit.py) carry `faceDonors` to the native edit;
  [build.py](../../tools/editor/build.py) stages the map when a face's look is another map's and reports the
  materials brought.
- [tools/viewer/generated.py](../../tools/viewer/generated.py): a wall with such a face is drawn with that look's
  sections after its own; the face in the tidy spelling.
- Tests: [test_wall_faces_build.py](../../tools/bake/tests/test_wall_faces_build.py) (staged and built into URB_Bar:
  the materials brought once, each copy's Materials, the mesh's sections, a donor gone refused; the paint),
  [test_compiler_free.py](../../tools/editor/tests/test_compiler_free.py),
  [test_generated.py](../../tools/viewer/tests/test_generated.py).
- Checked: the bake suite (all of it), the editor suite, the viewer's generated tests. The size of what a face of
  another map brings is in the Build's transplant stage, not shown before the Build.
