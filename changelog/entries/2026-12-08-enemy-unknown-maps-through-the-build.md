### A map of Enemy Unknown's format through the Build

The fifth stage of importing a map: a project on an imported map of Enemy Unknown's format (licensee 59, which the
converted maps keep, as the game reads each package by its own number) builds quick and full like one on a game map.

- The lighting: the relight's writer and the step that puts the lightmaps inside the map take Enemy Unknown's
  packages, whose lighting records and textures are laid out as Enemy Within's
  ([lightmap_writer.py](../../tools/bake/lightmap_writer.py), [inline_lighting.py](../../tools/bake/inline_lighting.py),
  [lightmap_fields.py](../../tools/bake/lightmap_fields.py)); a material's resource is read to its end in both
  ([materials.py](../../tools/viewer/materials.py), as [native_fields.py](../../tools/upk/native_fields.py) reads it).
- Fracturing meshes: a fragment of Enemy Within's ends with one more index than Enemy Unknown's. The mesh writer reads
  and writes each package's own form ([gen_mesh.py](../../tools/bake/gen_mesh.py)), so a made wall or slab in a map of
  Enemy Unknown's format is saved as that cook saves its fragments ([frac_walls.py](../../tools/bake/frac_walls.py));
  the reader marks where a fragment ends (`FRAGMENT_END`), and a fracturing piece copied between the two cooks has
  each fragment's last index dropped, or added as -1 ([transplant.py](../../tools/bake/transplant.py) `refragmented`).
- Import ([map_import.py](../../tools/viewer/map_import.py), [map_import.js](../../tools/viewer/web/map_import.js)): a
  map of Enemy Unknown's format has its own texture cache put inside it as Enemy Within's maps do; where its textures
  can't be written inline (an unconverted map's empty mip entries) the cache stays beside it with a note, and the
  import step says which.

Checked: [test_gen_mesh.py](../../tools/bake/tests/test_gen_mesh.py) (every mesh of Enemy Unknown's own Gas Station,
from the install's base-game folder, written back byte for byte),
[test_transplant.py](../../tools/bake/tests/test_transplant.py) (a fracturing piece brought from Enemy Within's police
station into Enemy Unknown's gas station and one brought the other way, each mesh in its new package's form and read
to its end), [test_inline_lighting.py](../../tools/bake/tests/test_inline_lighting.py) (Enemy Unknown's gas station
relit by the writer into a cache of its own and that cache put inside it),
[test_native_fields.py](../../tools/upk/tests/test_native_fields.py),
[test_materials_and_floors.py](../../tools/viewer/tests/test_materials_and_floors.py),
[test_map_import.py](../../tools/viewer/tests/test_map_import.py),
[map_import_test.mjs](../../tools/viewer/tests/map_import_test.mjs); the `bake`, `upk`, `viewer`, `editor`, `node` and
`repo` suites. On a test server, a project on the imported converted Gas Station with a moved piece, a deleted piece,
a changed light, a piece copied from the Bar and a made wall (its donor a fracturing wall of the industrial office)
built quick and full with no error (the made wall's 16 fragments saved in the map's own form, 168 lightmap textures
written); the offline audit of the converted maps found on the built map what it finds on the map, but for the brought
pieces: their lightmaps' mips in Enemy Within's shared Lighting.tfc, their materials with Enemy Within's IDs, and three
of their objects that Enemy Unknown's scripts can't walk (Enemy Within's walk them).

Known gaps: not played in the game yet. A map of the library of imported maps lends no pieces to other projects (the
Add panel's All maps lists the install's maps alone), so a piece of Enemy Unknown's cook is never copied into a map of
Enemy Within's by the Build (the copier would add each fragment's last index, as tested).
