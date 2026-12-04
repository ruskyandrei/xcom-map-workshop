### Shape checks, first part: a built map's drawn shape as data, and rays that say what they met

The made-shells plan's stage S2 begins: an agent's checks that find leaks, seen backs, open edges and pieces through
walls on a built map or a prefab test. This first part is what they stand on.

- **A first-hit query beside the occluder's blocked test.** `Occluder.first_hit(origins, directions, far)` gives,
  ray by ray, the triangle met first, its piece (from `owners`, a new optional argument of the occluder), how far,
  the point, and whether the ray met the triangle's front or its back (its normal as `caster_triangles` winds it,
  against the ray). `blocked` and the relight are unchanged. [shadows.py](../../tools/bake/shadows.py).
- **A new tool folder, `tools/shapes`** (an agent's tool: listed as not shipped in
  [structure.json](../../tools/repo/structure.json), a suite of its own in [run_tests.py](../../tools/run_tests.py),
  a folder of [paths.py](../../tools/paths.py), a row in [ARCHITECTURE.md](../../ARCHITECTURE.md)).
  [geometry.py](../../tools/shapes/geometry.py) reads a built map's drawn shape by the checks' own rule, not the
  bake's: every mesh component of the level's actors that the game shows, whatever it does with shadows (a piece
  with shadows off is kept; a hidden piece that casts a hidden shadow is left out), handed to
  `shadows.caster_triangles` as its list. A fracturing mesh's interior section (drawn only where a fragment has
  broken off) and fragments its component paints out are dropped; doors are read by their skeletal mesh in its
  reference pose (shut); debris is left out. Each triangle keeps its piece, material, texture and lightmap
  coordinates, the mesh's corner normals, and whether its material is two-sided or see-through. Beside it: open
  edges (corners welded by position, joined into runs), even directions on the sphere, a union of boxes grown and
  where a ray leaves it, the nearest point on triangles, the building floors with their boxes and lists, and `load`,
  which takes a built map or a prefab test folder with what it was built from (a project, a prefab test's project or
  a prefab) and says which pieces are the building's own (a prefab's: those within its placed bounds; a project's:
  what its floors list) and how prefab space lies in the built map.

Checked by [test_shadows_first_hit.py](../../tools/bake/tests/test_shadows_first_hit.py) (bake suite, that file) and
[test_geometry.py](../../tools/shapes/tests/test_geometry.py) (shapes suite: the drawn rule on a stand-in package, a
ray's piece and side, envelopes, open edges, welding, nearest points); read on a quick test build of the Small UFO
Claw Bow prefab: 98 drawn pieces, 43,488 triangles in about a second. The repo suite passes.
