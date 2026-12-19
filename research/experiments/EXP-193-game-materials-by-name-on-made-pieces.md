# EXP-193 · Game materials by name on made pieces: drawn, lit, broken and saved

18 to 19 December 2026 · LWR 3.00.01, the LWR v3 lab copy (`--game lab3`) · one hidden run ·
[F-597](../findings-register.md#rendering) to [F-605](../findings-register.md#rendering)

The game run of stage M2's trial (built offline in [F-596](../findings-register.md#rendering)). The editor is about to
let any made wall, floor or ground shape take any of the game's materials by name. This run decides what it may offer
on each kind of piece, whether the fitness rule that refuses a material without the static lighting usage is right
(F-594), and which rule to use for what a wall shows when it breaks (`DestroyedMaterials`, F-590 to F-592).

## What was built

- **The map**: URB_Bar with its car park's cars, vans and wheel stops deleted, and 22 made pieces in four rows,
  each case beside an untouched **twin** (the same piece, length and seed, in its look's own materials). Every wall is
  the commercial kit's outside crown wall look (`Wall_ExtCROWN_384A_FRACTURED`, slots 0 and 1 side A facing north,
  2 and 3 side B, 4 the crown trim, 5 the inside faces), 384 long and two storeys tall on a tile edge.
- **The cases** (the material on the named slots; D is what the Build wrote in that slot's `DestroyedMaterials`):

  | Case | Piece | Material | D |
  | --- | --- | --- | --- |
  | C1 | wall, slots 0-3 | `GroundCemetery.Materials.Grass_GreenYellow` (ENV_Terrain) | none |
  | C2 | wall, slots 0-3 | `DrainPipe.Materials.DrainPipeA` (PROP_Objects, masked, a prop's texture sheet) | none |
  | C6 | wall, slots 0-3 | `Brick.Materials.Brick_Brown` (BLDG_Enterable, no permutation) | none |
  | C7 | wall, slots 0-3 | `FX_Destruction.Generic_Chunk` (no static lighting usage: the fitness rule refuses it) | none |
  | C8A | wall, 0-3 and 5 | faces `Brick_LightGrey-Dirty_BLEND`, inside `ConcreteB-RubbleB_BLEND` | 0-3 the faces' `_Destroyed` twin |
  | C8B | the same | the same | none |
  | C8C | the same | the same | the donor's left (the hazard, on purpose) |
  | C5 | wall, slots 0-1 (side A) | `TexLibrary_Interiors.Materials.RestInteriorBaseCWhite` (the Bar's inside wall) | its twin |
  | C9L, C9J1+C9J2 | a 6-tile wall; two 3-tile walls joined | `BrickWall_A.Materials.BrickWall_C_MINST`, mapped to the world | its twin |
  | C3 | made floor on the ground, its top | `ConstructionSiteHole.Materials.MINST_DirtTile` (ENV_ForestGround) | none |
  | C4 | ground shape 2 by 1 tiles, 64 tall | `Stucco.Materials.Stucco_DarkCream` (BLDG_Enterable) | (a plain piece has no list) |

- **The build**: baked (`URB_Bar_M2Trial`, 24.6 MB), the materials brought from ten maps (106 objects, 197 KB).
- **Staged** into lab3's test slot with `lab_install.py install <package> --game lab3`. lab3's
  `LWRMapPacks\Billys_Fix_Pack_V2` was moved aside before the start and put back after the last check (both checked
  with a listing).
- **The run**: `hidden_game.py --game lab3 --map URB_Bar_M2Trial --saving --squad
  tools/viewer/tests/squad_default_lwr.txt --out <lab>\hidden-runs\exp193-a --timeout 7000 --step "waitlog 240
  m_bTacticalIntroDone" --step "wait 50" --step "key 0x91" --serve 1800`. Turn 1 after about 280 s of the run's clock.
  The map is lit at night, so every picture has a blue cast; brightness is compared in the same picture.
- **Aliens out of the way**: the first teleport of a soldier into the car park revealed two pods and every alien moved
  onto the rows' lanes. Six Sectoids standing by the pieces were killed with `ExplodeIt 32 50 0` at their tiles
  (world damage 0: the log's frac line read 0, nothing broke); two active and two hidden ones were left so the battle
  went on.
- **Blasts**: as EXP-178's, `aim <x> <y> --floor 0 "console ExplodeIt 192 1 35"` on the tile just south of a wall's
  middle, one each; every wall broke at the first.

## What the game did

1. **Loads clean: passed.** Turn 1 reached. The log names one trial material only:
   `Warning, Material FX_Destruction.Generic_Chunk missing bUsedWithStaticLighting=True!`, four times at the map's
   load and four more as the level is attached (C7's four slots), and the same eight after the reload. No other trial
   material, no `DefaultMaterial`, no shader-map line, no `Incorrect destruction materials`. The convex cooking notes
   for the ground shapes and the floor are the note every piece logs; the rest (`Texture None.undefined` x20, the shell
   imports, `MeldCanister_ARC`, visibility updates) are in every lab3 log.
2. **Lit like its twin: passed for every case but C7.** From the south (and the north for C5 and row D):
   - C1: a dark mottled green-brown ground texture over both faces, blotches tens of units across, its brightness the
     twin's brick and base (the same means in the same picture); crown trim kept.
   - C2: the drain pipe prop's texture sheet tiled four times across the wall, lit dimly as the walls round it.
   - C6: brown brick from foot to crown, courses the size of the twin's; the same brightness and a lamp's warm spot.
   - C9L and C9J: rough stone-brick courses over the whole face; in shade as the walls away from the street lamp.
   - C5: its north face the Bar's white tiles with rows of black diamonds, its south face the outside look as the
     twin's.
   - C3: a brown-grey dirt square in the asphalt, as bright as the asphalt round it and its twin's grey tile floor.
   - C4: a light cream block beside its twin's dark asphalt one, both lit as the ground.
   None black, none glowing, no checker or grey default, no stretching. The pub base band is gone where slots 0 and 1
   are named (expected: they are the base and the brick); the crown (slot 4) stays the look's.
3. **The expected failure, C7: the refusal is right.** C7's faces draw a flat two-tone checker of squares about a tile
   wide, no texture or shading detail: the engine's default material, with the log's line above. A material whose root
   lacks the static lighting usage cannot be drawn on a lit made wall.
4. **Cut-away: the same as the twin.** A soldier teleported to the tile north of the middle of C1, C1's twin, C2, C6
   and C7, the camera on him from the south: every wall, the twin included, stands full height and the soldier shows
   through it as the game's silhouette. Free-standing walls with no building volume over them do not cut down or fade
   for anyone; a ground or prop material changes nothing there. (The building cut-down, EXP-110's case, is not in this
   layout.)
5. **Breaks on row C** (twin, C8A, C8B, C8C; close shots from the south and the north, pitch 60 degrees):
   - the twin: a jagged hole through the lower middle; round it its red brick and dark pub panelling as before;
   - C8A: a long hole; round it the light grey brick as before;
   - C8B: a slot-shaped hole and gaps at the foot; round them the light grey brick as before; side by side with
     C8A's, 3x brightened, the brick round the holes cannot be told apart (the same mean);
   - **C8C: failed, as expected.** At the first break the whole wall, both faces, turned to the crown look: red brick
     over the dark pub panelling where it had been light grey brick. The donor's destroyed materials drawn on every
     slot that had one, over the whole piece (F-590's rule, seen).
   - The inside faces (sills and jambs): flat dark blue untextured bands in all four, the twin's own interior faces
     included, even 6x brightened and with a narrower lens as a second take. What material they draw is not told by
     these pictures: **unclear**.
   - Which rule: C8A's (the twin) and C8B's (none) both look right beside the twin; the game showed no visible
     difference between them in this light.
6. **More breaks and the rest:**
   - C1 broken: grass kept round the hole on both faces (passed). C6 broken: brown brick kept round the hole (passed).
   - C3 (the floor on the ground): not broken by one blast of 35 nor, as the second take, by one of 1000 (the log's frac
     line read each); the dirt square whole and unchanged. Whether such a slab breaks at all where it lies on the ground
     was not settled (**unclear**); dirt was kept.
   - Seams on row D: from the north with a narrow lens on the join at x -192, the stone courses run straight across
     without a step, a line or a change of scale; C9L's six tiles are one even face (passed).
   - C5's two faces: north white diamond tiles, south the outside look (passed).
   - A soldier ordered onto C3 by `goto`: "moved 1 tiles", he stands at z 72 (67 on the asphalt), on the dirt square
     (passed).
   - A soldier on the tile north of C4: `m_bInCover` True, `m_iCurrentCoverValue` 30, `CurrentCoverPointFlags` 270882
     (cover to the south, low); a half shield on the cream stucco block (passed).
   - C2's masked sheet: opaque everywhere, its black strips drawn black, nothing behind showing through (passed).
7. **Save and reload: passed.** A quicksave, then Load Game from the pause menu (the list opened on an old Ironman
   game's tab; `key Q` to the run's quicksave, F-485), then `key 0x91` and `ToggleFOW` again. The same views before and
   after: every piece in its material, every hole where it was, C8C still in the crown look's brick and panelling, C1
   still grass round its hole, the soldier still at cover 30 by C4.

Seen in passing: `SetCameraYaw` does not take a compass direction (on URB_Bar 295 looked north and 115 south); a
`ViewLocation` camera 380 units from its target drew the walls near it cut, useless for a close shot (900 worked);
`ExplodeIt` on Long War counts a unit's damage from the projectile's start, which halved it (50 to 25), while walls
took the full world damage.

## What it means

- **On a made wall** a game material by name draws and lights as the wall's own when its root has the static lighting
  usage: a ground material (ENV_Terrain), a prop's (PROP_Objects, masked, no permutation), three BLDG_Enterable
  bricks, the map's own inside wall material, world-mapped and across a join. All may be offered.
- **The static lighting refusal is right** (F-594): without it a wall draws the engine's default checker.
- **On a made floor's top** a ground material (ENV_ForestGround) draws, is walked on and saved; **on a ground shape** a
  BLDG_Enterable material draws and the shape keeps its low cover.
- **At a break** a slot given a material by name keeps its look when its `DestroyedMaterials` entry is its twin or
  empty, and turns into the donor's look over the whole piece when the donor's entry is left. The Build must write the
  entry: either rule looks right; F-592's (the twin where there is one, else empty) matches the game's own walls.
- Named materials and a wall's broken state survive a save and a reload.

## Left open

- What the inside faces of a break draw (slot 5 named or not): flat dark in every picture, the twin's too. A day map,
  a lit test or a read of the inside faces' mapping would settle it.
- Whether a made floor lying on the ground can break (C3 did not under 1000).
- Whether a twin's `Damaged` look shows at all on these bricks (the twin and C8A showed no damage pattern at night).
- The building cut-down with a ground or prop material on a wall inside a building.
- The quick build and plain Enemy Within were not played.

The run's pictures and log stay in the lab folder; none is kept in the repository.
