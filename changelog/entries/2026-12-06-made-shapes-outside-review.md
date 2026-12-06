### Made shapes: an outside review's findings fixed (25, and two met on a whole map)

An outside review of the made shapes branch as merged (421daf9a) gave 25 findings. Each was reproduced by a test
before it was changed: 24 were real and are fixed, one is as meant. Two more faults of the shape tools were met while
the checks were first run on a whole built map. The numbers are the review's.

**A release.**

- 1: a release held no paint catalogue, so every Build of a made shape would have failed there.
  [make_release.py](../../tools/release/make_release.py) ships `bake/looks/paint.json`; the release test of the data
  files a shipped module reads now looks in the folders a module names beside itself; an unpainted skin of a shape
  not of the ground role no longer reads the catalogue at all (`made_shell_skin.paint_notes`).

**What a record may ask for.**

- 3: a record could pass every limit and still make without bound (two path points far apart, a turn or an arc of a
  great radius, rough at a fine grain, a surface's outline over thousands of grid lines). Three limits more, worked
  out from lengths, radii, tolerances and counts before anything is made, in
  [made_shell.py](../../tools/bake/made_shell.py) `LIMITS`: `chords` 2,048 (a line's points as drawn), `triangles`
  250,000, `pieces` 8,000 (collision), through `limits_problem` and `check` (`size_problem`, each part module's
  `size`). Every shape made so far passes (the largest: 112,084 triangles by the estimate, 3,630 pieces, 404 points).
  A rough part is refused over 250,000 triangles (400,000 before), counted before each round is made. A surface's
  land collision no longer stops loosening at a standing limit of 256: the worst surface the limits allowed took 89
  seconds and made 32,000 pieces, now 1.4 seconds and 43; a surface whose blocks fitted keeps them.
- 12: the prefab's check and the compiler's disagreed both ways (a version 2, a `cut` of its own, `parts: [{}]`,
  blasts taken by the prefab; a material path of 202 characters refused by it). Both ask one check now,
  [made_edits.py](../../tools/editor/made_edits.py) `shell_problem`; a shape's texts are held to 400 characters in
  both (`SHELL_TEXT`, the same as `library.MATERIAL_TEXT`); one table of records
  ([shell_record_cases.json](../../tools/viewer/tests/shell_record_cases.json)) runs through both.
- 19: a skin's material was looked up by its name's tail whatever its package, and an exact name of another class was
  taken as a material (`frac_walls._find_material`: an exact material, the map's own object, else the one material
  whose path ends in the whole request).
- 22: the page asked for more than 64 materials of one map in one request, which the server refuses whole; it asks in
  parts (`made_shells.js` `inChunks`, the number held equal in `twin_constants.json`).

**The Build.**

- 2: on a donor mesh with no body setup the shape's body setup was saved as a static mesh
  ([frac_walls.py](../../tools/bake/frac_walls.py) `add_walls` takes a body setup of the map as its pattern, or
  refuses in words). A ground shape on such a donor had the same fault.
- 6: a shape of the ground role with collision `none` still collided. Collision `none` is scenery whatever the role:
  nothing collides and its flags are scenery's ([piece_flags.py](../../tools/viewer/piece_flags.py) `shell_collides`,
  `shell_ground`, `shell_roles`, and the page's twins; `native_copy.clone_copies`).
- 7: a ground-role shape's Floor turned off was lost, its flags planned on its donor's settings and not on what the
  Build had written; and a structure on a low backdrop donor was made walkable as low scenery, so a roof became a
  floor (`piece_flags.made_settings` with the shape; the low scenery loop passes made shapes over).
- 8, 9, 10: a deck (a structure whose flags turn its floor on) alone brought no cursor floors, in the Build
  (`native_copy.floors_and_cursors`), the compiler ([floor_edits.py](../../tools/editor/floor_edits.py)
  `with_made_slabs`) or the page (`made_shells.js` `isShellDeck`, `map_grid.js`); only the first mesh of a deck cut
  into several was one; and a structure with no flags of its own was counted as floor by the compiler, so a spawn or
  a mission object could be passed on a roof nobody stands on. `made_edits.shell_floor` gives every mesh its floor
  from its role with the record's flags over it. A shape that collides with nothing is no floor and no deck
  (`made_cursors.is_deck`).
- 11, 14: a shape was put on its building's floor lists by its donor's collision, in the Build
  ([buildings.py](../../tools/bake/buildings.py) `rule(..., collides=)`) and on the page
  ([floors.js](../../tools/viewer/web/floors.js) `listCollides`, `madeShapeListings`); on the page a ground-role
  shape copied from a piece of one of the map's buildings still hid with it. This does not explain KB-61: the roof
  seen undrawn stood on a donor that collides.
- 13: a prefab's measured box put a shape at its actor's place, not where its donor's mesh component puts it
  ([prefab_bounds.py](../../tools/viewer/prefab_bounds.py)).

**The generators.**

- 4: a loft with free sections in the ground role drew with no collision under it (`made_shell_land`).
- 5: an opening ending where a closed path closes stopped the Build (`made_shell_sweep.build`).
- 15: paint by slope went by the order of a face's corners, so a level ring from a turn was painted as steep
  (`made_shell_skin._paint`).
- 16: a plate too large for one mesh could not be cut; its pieces are cuts of their own, kept together where they fit
  (`made_shell_plate.build`, `made_shell.groups`). A shape that fitted builds the same mesh.
- 21: the page's box for a loft with free sections, drawn until its mesh loads, lay on the wrong axis
  (`made_shells.js` `shellBox`).

**The shape tools** ([tools/shapes](../../tools/shapes)).

- 17, 18: `make.cut_for_floors` refused a cut well over a window, and gave both halves the whole of a hand-written
  collision.
- 20: of several placed copies of one made mesh only the first was checked (`geometry.mesh_pieces`).
- 23: `check.py --only P4` left out the part that needs rays from inside; `--only F4` ran none of the checks its
  objections are tied to; an objection whose checks were skipped read as run.
- 24: the four turns check stopped on a cover block written in whole tiles.
- Met on a whole map: with its project, no building matched, the Build writing a building's floor volumes 12 under
  its boxes (`geometry.written_boxes`, `match_buildings`); and on a quick Build the stored-light check stopped the
  run (`texture_checks.baked` reads the Build's manifest; a check that can't read its input is skipped with a line).

**As meant (25).** A ground shape on a hidden donor is written shown, as a made shape is: a made piece draws a mesh of
its own. On a shown donor no byte changes.

**Checked.** Every suite on the fixed tree (`python -B tools/run_tests.py`). The older kinds' byte checks pass. The
page's changes by the node tests and the browser checks `prefabs`, `made-prefab`, `cursor-floors` and `floors-cut` on
a test server, headless. Nothing was played.

**Left.**

- [KNOWN-BUGS.md](../../KNOWN-BUGS.md) KB-63, KB-64 and KB-65: three faults of the older made kinds the review's
  reading turned up (a ground shape listed by its donor's collision; a made piece on a sized donor whose mesh is set
  off; the editor's cutaway of made pieces in a map building left alone).
- The shape checks take every building's floors as one building's: on a map with more than one building the roofs,
  the rooms, the floor lists check (P5) and the cursor views are wrong (`play_checks.roof_actors`, `Tiles.rooms`,
  `Tiles.base`, `p5_lists`, `check.views_for`). On one building, a prefab test's, they are right.
- A deck cut into several meshes is one box on the page until it is built; the Build gives a box a mesh.
- The estimate of a rough part's triangles runs low on long thin faces (the count before each round is the limit).
