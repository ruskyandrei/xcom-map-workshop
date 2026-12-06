### Made shapes: a fourth kind of made piece, a profile swept along a path or a plate cut to an outline

The made shells plan's stage S1: a copy of a plain piece may carry `generated: {kind: 'shell', version: 1, shell}`,
a shape made of parts in the record's own frame, built by the Build as one plain static mesh and drawn by the editor
from the same generator. It is shaped by a script (the agent's tools come in later stages); the editor shows it,
picks, moves, turns, copies, deletes, groups and pastes it as any piece, and has no handles on its parts.

- **The parts** ([made_shell.py](../../tools/bake/made_shell.py)): a **sweep**
  ([made_shell_sweep.py](../../tools/bake/made_shell_sweep.py)), a profile carried along a path, its runs meeting on
  the bisecting plane at each point (a hip outside, a valley inside, shared points so no gap or overlap), a point's
  `scale` and `roll`, its ends open or filled; and a **plate**
  ([made_shell_plate.py](../../tools/bake/made_shell_plate.py)), an outline with holes between two heights, its top
  and bottom cut into convex pieces, its edge round the outline and each hole. A profile or outline stretch is
  straight or an arc (its bulge), cut into chords by a tolerance, not a count; a point is a crease or smooth (left
  out, a crease where the line turns by more than 30 degrees), each stretch with its skin and its band across the
  texture ([made_shell_profile.py](../../tools/bake/made_shell_profile.py)). Each part has its own place and turn.
- **Smooth shading:** [made_mesh.assemble](../../tools/bake/made_mesh.py) takes a normal a corner (the tangent made
  square to it); the older kinds give none and are made as before.
- **Outlines** ([outline.py](../../tools/bake/outline.py)): arcs to chords, a line simplified and offset, an outline
  with holes triangulated on the method of Mapbox's earcut (a grid of 100 holes in line goes through) and cut into
  convex pieces.
- **Skins:** a section each, the component's Materials the skins' materials found in the map by their path
  ([frac_walls.shell_materials](../../tools/bake/frac_walls.py)); a texture runs along the path by its repeat
  (unstretched on every face, restarting in step at each run) and across the profile by its bands, or lies flat on a
  plate by its origin, turn and repeat.
- **Collision** made apart from the drawn shape: `shell` (thin convex pieces 16 behind a profile simplified at 12, so a
  unit walks under a vault), `solid`, `none` (scenery: the copy collides with nothing) or `given`; the mesh saves
  UseSimpleLineCollision and UseSimpleBoxCollision true whatever its donor's, so no trace meets its drawn triangles.
  The Build prints each shape's collision elements.
- **Flags** ([piece_flags.py](../../tools/viewer/piece_flags.py) `MADE_SHELL`, twin in
  [piece_flags.js](../../tools/viewer/web/piece_flags.js)): the copy is retyped as a ground shape's; a structure
  blocks walking, gives cover and blocks sight and is no floor, written always
  ([native_copy.py](../../tools/bake/native_copy.py) `shell_collision`, `set_roles`), the record's own flags over them;
  the ground role takes a made ground's. A structure is listed on building floors by its own box; a ground one on none.
- **The compiler** ([made_edits.py](../../tools/editor/made_edits.py) `shell_valid`,
  [compiler.py](../../tools/editor/compiler.py)): checks the numbers as the Build does, refuses one over a limit by its
  name (`shell-limit`), stands it in its own box anywhere at any angle, and notes that it predicts nothing of its tiles.
- **Limits** (decision D16): 9 deep, 64 parts, 512 points a line, 16,384 heights a surface, 32,768 values, held by
  the compiler and the prefab's check alike ([prefabs.py](../../tools/viewer/prefabs.py) `check_shell`); a prefab's
  size measures a shape by its own box ([prefab_bounds.py](../../tools/viewer/prefab_bounds.py)).
- **The page** ([made_shells.js](../../tools/viewer/web/made_shells.js)): the mesh asked for by `POST
  /generated/shell.glb` with the numbers as the body ([generated.py](../../tools/viewer/generated.py),
  [viewer.py](../../tools/viewer/viewer.py)), the glTF loader wrapped once to fetch it; skins drawn in the map's own
  material of their path; a "Made shape" section in the piece panel.
- **Docs:** [ARCHITECTURE.md](../../ARCHITECTURE.md) rows, [editor-contracts.md](../../research/editor-contracts.md).

Checked: new bake tests (`test_made_shell.py`: outlines, profiles, mitres, watertight joins, ends, smooth runs, the
texture's run, plates with holes, the record's checks and limits, collision, a build into URB_Bar read back with its
skins, simple-collision flags, retyped class and structure and scenery flags), compiler tests (a shape in its own box,
left out on a fracturing piece or malformed, a limit refused by name), viewer tests (the preview's sections, a large
prefab near the limits kept and one over each limit refused by name), node tests (`made_shells_test.mjs`, the flags'
parity cases with shells); the bake files for made walls, slabs, ground and flags, and the editor, viewer, node and
repo suites. On a test server: a prefab of a 500-point closed kerb ring with options on every point, a 60-point vault
and a plate with 100 holes (4,090 values, 13,192 vertices, 1,611 collision elements) saved, reopened unchanged,
previewed (a 55 KB request body, too long for an address) and built in a quick prefab test with no issues; opened in
the builder in a headless browser, drawn, picked, its section shown, no console errors.

Known gaps: a shape over 65,535 vertices is refused (cutting large shapes comes with stage S3); a skin whose material
is not in the map stops the Build (bringing it from its look's map comes later); the editor draws a skin of a material
it can't find in the map's export in the donor's; nothing of it was seen in the game yet (stage S0's experiments).
