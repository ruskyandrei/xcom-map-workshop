### The kit tools begin: a game piece cut by a plane, and its plan at a height

A new tool folder for the agent that will make shells (the made shells plan, section 7.2), not shipped:
[kit.py](../../tools/shapes/kit.py) reads one of the game's pieces as a shape and cuts it.

- `section(piece, plane, frame)`: the piece cut by a plane given in its own frame or in the world (`x=`, `y=`, `z=`,
  `mid` for the middle of its box, or a point and a normal). The cut comes back as chains of points in that frame
  and in the other, and on the plane's two flat axes. Each segment keeps the slot and material of the triangle it
  crosses and its texture coordinates (UV0) at both ends. Each chain is cut into stretches (a run of one slot with no
  jump in its UVs), each with its length and the place across the texture it lies on. Segments run with the face
  they cross on their right seen from the normal's side, so a solid's cut is a counter-clockwise loop, also for a
  mirrored piece cut in the world. Chains whose faces disagree are joined anyway and marked as not consistent.
  Triangles lying in the plane are counted.
- `outline(piece, height, frame)`: the same for the level plane at a height (by default the world's).
- A piece is read from the install's map (`read_install`, on `gen_mesh.read`) or from the cache's newest export
  (`read_cache`, its scene.json and mesh file). The two readings of the small scout's side shell in LSmallScout_River
  give the same cut.
- `python -B tools/shapes/kit.py section <map> <actor> <plane>` / `outline <map> <actor> <height>` prints the result
  as JSON (`--out` a file) and, with `--shots <folder>`, draws it into that folder. No folder is built in.
- Wired as a tool folder: `shapes` in [paths.py](../../tools/paths.py) `FOLDERS` and in
  [run_tests.py](../../tools/run_tests.py)'s suites, listed as "an agent's tool" (not shipped) in
  [structure.json](../../tools/repo/structure.json), and given a row in [ARCHITECTURE.md](../../ARCHITECTURE.md)
  section 2.

Checked: [test_kit.py](../../tools/shapes/tests/test_kit.py) (19 tests on made-up meshes: a box, an open tube, a box
whose top draws another slot with a texture laid by hand, a free plane through a corner edge, a mirrored and a turned
piece cut in the world, faces wound both ways, a mesh read back from a cache mesh file and from gen_mesh.read's form,
the plane's spellings, the picture); the shapes and repo suites. Known gaps: the rest of section 7.2 (open edges,
bands, density, kit, sockets, heights, land) is not built; a piece's other LODs are not read.
