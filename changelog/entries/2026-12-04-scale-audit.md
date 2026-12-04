### How the game's maps scale and mirror their pieces, and those meshes' collision: audit_scales.py

A research tool for the size tool plan's stage Z0 (not shipped: `structure.json`'s `not shipped` already counts every
`tools/upk/audit_*.py` as a research tool, so it needed no new line). [audit_scales.py](../../tools/upk/audit_scales.py)
keeps the count the plan's section 3 was made from, and adds the simple collision of every mesh the maps place
scaled, unevenly scaled or mirrored.

- The count: each map's newest export in the cache, as `catalogue.load_catalogue` picks it and
  `catalogue.read_scene` reads it. Every piece is one exported mesh component, classed by its actor. Scaled means the
  actor's scale is other than 1 on some axis, signs aside. Uneven means its axes' sizes differ. Mirrored means the
  matrix's determinant is negative. Scales are read to 4 places, so float noise counts as neither. It gives the
  plan's table exactly: 53,483 pieces, 3,509 scaled, 1,289 uneven and 864 mirrored, class by class. A scale read
  whole would give 1,292 uneven, 3 of them noise. It also counts per mesh, map by map: whether a mesh stands at more
  than one scale (signs counted) or at more than one size (signs aside). It names any piece whose unevenness comes
  from its component's scale alone (one, on TempleShip).
- The collision: each such mesh is found by name in the install's package of the map that places it
  (`maplist.package_of`), and read with the viewer's checked reader (`Package`, `collision.body_setup`). It records
  the shape counts in its BodySetup's AggGeom (spheres, boxes, capsules as `SphylElems`, convex hulls), the body
  setup's `bNoCollision` and its count of pre-cooked physics data, and the mesh's `UseSimpleLineCollision`,
  `UseSimpleBoxCollision` and `UseSimpleRigidBodyCollision`. A fracturing mesh is read as the static mesh it is. For
  each such piece it also records the component's and actor's collision switches, as the piece or its archetypes
  save them. It writes tables by class and by shape for the scaled, uneven and mirrored sets, and lists the meshes
  placed unevenly or mirrored that have a sphere or a capsule (shapes that, in Unreal Engine 3, do not take an uneven
  scale; general knowledge of the engine, not checked in this game). It writes `scales.txt` and `scales.json`.
- What the run over the cache's 46 maps and the configured install found:
  - 699 meshes are placed sized or mirrored. 676 of them have a body setup, none with pre-cooked physics data (the
    game cooks it as the map loads).
  - Of the shapes, only one sphere and no capsule turn up: `FX_Fire_B.ASE_Glow_Distort_Dome`, scaled 19 times, 5 of
    them unevenly, with CollideActors off on 18 of those pieces.
  - 12 sized meshes meet line, box and rigid-body checks with their triangles.
  - Every package read was the file exported.
- Not reproduced: the plan's per-mesh line, 860 of 4,818 meshes at more than one scale. Counted map by map by mesh
  export, the cache gives 8,603 meshes, 655 of them at more than one scale and 330 at more than one size. Neither
  keying by name nor any population tried gives 4,818. 860 is also the destructible row's scaled count.

Checked with [test_audit_scales.py](../../tools/upk/tests/test_audit_scales.py) (upk suite: the count on a made-up
scene, the collision reading on a made-up package, the shape tables) and the repo suite.
