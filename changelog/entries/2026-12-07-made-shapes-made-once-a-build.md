### A build makes each made shape once, not once for every mesh it is cut into

- A quick build of a project with large made shapes (made ground, hills, a creek with banks: 13 shapes in 25
  meshes, 225,000 faces, three of them rough and cut into four or five meshes) took fifteen minutes: five in the
  compile and ten in the edit of the map, where a quick build of a map of game pieces takes about one. Nearly all of
  it was the made shapes, worked out again and again:
  - the compiler asked each shape how many meshes it makes (`cut_count`) and then the box of each mesh's copy
    (`local_box`); the map edit asked each copy's box twice ([native_copy.py](../../tools/bake/native_copy.py)
    `clone_copies`, through `frac_walls.wall_box`) and then built each mesh. Every one of these made the whole
    shape's faces from its numbers and shared them out between its meshes again, and each mesh's build made the
    whole shape's collision again;
  - sharing the faces out (`groups`) read every face of the mesh so far again at each cut, to see whether one more
    cut still fits.
- [made_shell.py](../../tools/bake/made_shell.py) now keeps what a shape's numbers come to, by the numbers without
  their cut:
  - the box of the whole and of each of its meshes (`_facts`), small, for every shape asked for: `cut_count` and
    `local_box` read these and make nothing twice;
  - its faces, its meshes' faces and its collision (`_made`, `_meshes`, `_solids`), large, for the shapes last asked
    for: up to `MADE_KEPT` faces together (60,000, about 150 MB) in a process that stays, such as the editor's
    server, the last shape always; the map edit's process, which ends with its map, keeps up to `BUILD_KEPT`
    (300,000). `build` and `build_all` read these.
  - `groups` grows a mesh's extent a cut at a time (`_extent`, `_joined`, `_extent_fits`) instead of reading its
    faces again.
- What a build writes is unchanged. On that project the compile went from 292 seconds to 39 and the map edit from
  about 600 to 163, with the compiler's spec and report and the built map byte for byte the same as before.
- Checked: four new tests in [test_made_shell.py](../../tools/bake/tests/test_made_shell.py), class `Cuts` (the
  meshes are those of reading every face again at each cut; a shape asked for once a mesh has its faces and its
  collision made once; kept shapes are let go past the limit and still answer their count and boxes; a whole
  shape's box asks for no meshes); the `bake` and `shapes` suites.
- Not done: a shape's faces are still made once in each process that needs them (the compile, the map edit, the
  editor's server), since nothing is kept on disk; on that project the three rough shapes are most of the time that
  is left. A baked build gains the same seconds and no more: its bake is apart from this.
