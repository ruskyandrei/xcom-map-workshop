### A wall in a donor look with a face of another look compiles; Cache everything draws the face cards' pictures

- [tools/editor/compiler_tables.py](../../tools/editor/compiler_tables.py): `donor_shape` puts in the recipes of the
  looks a wall's faces show before shaping it; a wall in a donor look with a face of another look had stopped the
  compiler (a KeyError on the face's recipe). Found while making EXP-110's project. Test:
  [test_compiler_free.py](../../tools/editor/tests/test_compiler_free.py) (such a wall compiles, its face's donor
  listed).
- [tools/viewer/web/precache_pictures.js](../../tools/viewer/web/precache_pictures.js): Cache everything draws each
  wall look's sample from its side B too (`wall:B`, the look picker's face B card), but for a look whose two sides
  draw alike. Test: [precache_pictures_test.mjs](../../tools/viewer/tests/precache_pictures_test.mjs).
- [tools/editor/examples/exp110_project.py](../../tools/editor/examples/exp110_project.py) (new): EXP-110's project
  (three walls on URB_Bar whose faces show sides of other looks: one of another map's, one of the map's other inside
  wall, one an outside wall's on a wall inside the Bar).
- Checked: the editor suite's compiler tests, the node suite; EXP-110's project compiled and built (baked, 75 s), its
  copies read back (each face's slots and Materials as meant, three materials of EWI_MeldTutorial brought, 34 KB).
