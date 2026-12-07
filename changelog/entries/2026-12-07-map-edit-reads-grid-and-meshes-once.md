### The map edit reads the map's tile grid and each mesh's points once

- The map edit ([native_copy.py](../../tools/bake/native_copy.py)) read the same things from the map again and again,
  the same answer every time, since it never changes the package it reads:
  - the map's tile grid (`level_grid`), at every copy it adds and in several stages after: each time through every
    export of the map four times (the level volume, then `scene_metadata.game_grid`'s world data and volumes);
  - the points of a piece's meshes (`piece_box`, through `lightmap_texels.component_mesh`, which decodes the whole
    mesh), at each box of a copy and of every member of the buildings.
  On a map edit of 1,143 copies these were about a tenth and a quarter of its time in a profile.
- Both are now read once for each open package, kept by the package as its static flags and diagonal cover tiles
  already are: `level_grid` gives a copy of the grid each time (`_GRID`), and `piece_box` takes a mesh's positions
  from `mesh_points` (`_POINTS`, by the mesh).
- Checked on the map edit of a project of 13 made shapes (the one the made shapes' store was measured on), three
  runs started together so that they shared the computer alike, each map byte for byte the reference: the
  code before the made shapes' store, 161 seconds; with the store empty and these two, 131; with the store filled
  and these two, 90. In the last one's profile `clone_copies` is 16% of the time (42% before) and the buildings'
  edit is out of the list; the tile rebuild is half of it. The `bake` suite's tests of the buildings' edits, sized
  copies, flags, diagonal cover kept, nothing to relight and the grid (`-k grid`) pass.
- Not done: the rest of the edit's time (the tile rebuild's plan, the made meshes' assembly, the package growth's
  name lookups) was left as it is.
