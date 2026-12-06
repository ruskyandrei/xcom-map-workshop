# Made shells: the audits before building (A1, A2, A3, A4, A6), 4 December 2026

Read-only audits for the made shells plan (a plan kept private: a fourth made kind, `shell`, whose parts are swept,
turned and lofted surfaces). Nothing was run in the game and nothing was written to it. Every number below comes from
the install's maps, read with the export's and the Build's own readers. The scripts and their dated outputs are in
[evidence](evidence/):

| Audit | Script | Output | Time |
|---|---|---|---|
| A1 donors | [made-shells-donors.py](evidence/made-shells-donors.py) | [made-shells-donors-2026-12-04.json](evidence/made-shells-donors-2026-12-04.json) | 75 s, 97 base maps |
| A4, A6 collision | [made-shells-collision.py](evidence/made-shells-collision.py) | [made-shells-collision-2026-12-04.json](evidence/made-shells-collision-2026-12-04.json) | 69 s, 97 base maps |
| A2, A3, S0 kits | [made-shells-kits.py](evidence/made-shells-kits.py) | [made-shells-kits-2026-12-04.json](evidence/made-shells-kits-2026-12-04.json) | 9 s, 8 ship maps |

The sections are made by the new kit tool, [tools/shapes/kit.py](../tools/shapes/kit.py) (`section`, `outline`).
Its pictures went into the private shots folder, never the repository. They are described in words below.

## A1. Donors: what a shell can be cloned from

**What was read.** A donor is chosen by the made ground kind's rule, which is what `frac_walls.add_walls` checks:

- an actor of `GROUND_CLASSES` (XComLevelActor, StaticMeshActor, XComOpacityFadeLevelActor) in the persistent level;
- the actor saves its own StaticMeshComponent;
- the component's mesh is a StaticMesh export of the map;
- that mesh has a BodySetup (add_walls copies its entry for the made mesh's body setup);
- the component's frame reads (no Absolute flags).

The mesh must be a template in two half-float texture channels: `made_mesh.assemble` refuses any other layout, and
`frac_slab.two_channels` rewrites a donor saved in another one. A StaticMeshActor donor is retyped XComLevelActor,
which needs the map's XComGame package.

**Numbers.**

- **Every one of the 97 base maps has donors:** 61,831 placings of 3,035 meshes.
  - Refused: 342 placings whose mesh has no BodySetup, and 108 whose mesh is not an export of the map.
  - 2,936 of the donor meshes are already in two half-float channels. 99 need the rewrite (the Skyranger, the sky
    dome, the manhole cover among them).
  - Every map holds XComGame as a package, so retyping is always possible.
- **No mesh is a donor in every map.** The widest:
  - `Skybox.Meshes.SkyDome`: 92 maps, but no placing casts shadows or collides.
  - `FX_VH_Skyranger.Drop_Zone`: 89 maps, the same.
  - `VEH_Lv1Skyranger_MOD.Meshes.VEH_Skyranger_Grounded_REV`: 85 maps, 55 of them with a plain placing (one that
    draws, casts shadows, takes lights and collides). Its mesh has 6,612 vertices and 9 hulls.
- **The fewest meshes that cover all 97 maps:**
  - by any placing, three: the sky dome (92 maps), `LDKit2.Meshes.1x1x1` (AlienBase01, AlienBase02, EWI_HQAssault,
    EWI_HQAssault_MP) and `Level_Design_Construction_Kit.Meshes.CFloor_864` (CB2_MP_Blank);
  - by plain placings, nine: the grounded Skyranger 55, `TreeDeco.Meshes.TreesFallenA` 23,
    `SidewalkAtlased.Meshes.SidewalkStrA8x2` 6, `AlienBase_MainFloor_1x1` 4, `RockPile_B` 3,
    `StructureCornerPost_384` 3, `WhaleBoatIntFloor_3x1` 1 and `CFloor_864` 1. Command1 has no plain donor; any
    placing there will do (`UrbUS_SideWalk.Meshes.1_Single2`).
  - Each map's own best donor is in the JSON (`byMap`): an XComLevelActor with a plain placing and a two-channel
    mesh with one LOD and the fewest vertices.
- **The donor meshes' collision flags.**
  - 3,005 of the 3,035 save none of UseSimpleRigidBodyCollision, UseSimpleLineCollision and UseSimpleBoxCollision.
    A flag that is not saved takes the engine's default, true, as `tile_world.MeshCollision` reads it; StaticMesh
    has no default object in the scripts to read it from.
  - 26 save all three false, and 4 save line and box false (HayBaleShort_B, PayPhone_B, Trashcan_E,
    ASE_Semi_Cab_B). Most of them are flat things laid on the ground: oil spills, street arrows, charring, water
    main covers, `Skybox.Meshes.GroundPlaneBlack`. The others: MidgroundBuildingGroupE, the silo, the windmill, the
    swing set, a couch, a corral fence and `AlienIndusFloor.Meshes.alienIndusWallMain`.

**What it means.**

- **A donor is easy to find in any map; one donor for every map is not.** The shell kind should take a donor from
  the map it is built in, as ground does. A table of one donor for all maps is no use.
- **Copying a donor's flags would almost always have given simple collision.** Only those 30 meshes would have made
  a copy that the battle meets by its drawn triangles. The plan's rule stays right all the same: a shell saves both
  flags true itself, so a badly chosen donor can't undo its collision.
- **A shell should ask for a plain placing.** Many of the widest donors (the sky dome, the drop zone, the road
  rubble) are placed with shadows or collision off, and a clone keeps those switches unless the Build sets them.

## A4. The collision the game's own hull pieces use

**What was read.** In every base map, every placed piece of the ship kits and of the alien base at least 192 across
or high:

- its mesh's simple-collision flags, its BodySetup and that setup's elements;
- its actor class;
- the flags the battle reads, as the game loads them (`tile_world.Resolver`): the actor's own, its archetype's, the
  class default's;
- what the battle's line and box traces meet of it, by `tile_world`'s rule.

The pieces read:

| Kit | Meshes | Placings |
|---|---|---|
| small scout | 25 | 437 |
| large scout | 67 | 1,856 |
| overseer | 4 | 33 |
| abductor (its packages are also used by the supply ship maps) | 105 | 1,500 |
| big ships (supply ship, battleship) | 148 | 2,370 |
| alien base | 152 | 2,499 |

**Numbers.**

- **No hull mesh saves UseSimpleLineCollision or UseSimpleBoxCollision false**, but one alien base wall
  (`alienIndusWallMain`, all three false). The fracturing walls and railings (14 abductor and 18 big-ship
  `*_FRACTURED` meshes) save UseSimpleRigidBodyCollision true; every other hull mesh saves none.
- **Every hull mesh has a BodySetup**, but two alien base pieces (DarkChasm2, TempleShipFinalPillar_C).
- **So the battle meets every colliding hull piece by its simple collision, for lines and for swept boxes alike, and
  never by its drawn triangles.** By placings:

  | Kit | Simple | Nothing (collision off) | Not a cover class |
  |---|---|---|---|
  | small scout | 437 | | |
  | large scout | 1,849 | 7 | |
  | abductor | 1,498 | | 2 (StaticMeshActors) |
  | big ships | 2,036 | 310 | 24 |
  | alien base | 1,838 | 629 | 32 |

  The pieces with collision off are scenery: the battleship's far body, its engines, valves, greebles and some frame
  walls, and the alien base's cave, chasms and wall tiles. Their component or actor does not collide.
- **Classes.** Most hull pieces are XComLevelActors. The breakable ones are XComDestructibleActors: the small scout's
  side shells, door frames and corner walls. The abductor's and big ships' walls are XComFracLevelActors, and the
  energy fields XComOpacityFadeLevelActors.
- **The commonest flags on a hull piece.**
  - On: bCollideActors, bBlockActors, bWorldGeometry, bPathColliding, bCanStepUpOn, bCanClimbOnto,
    bIsValidDestination, bAlwaysConsiderForCover, bBlockUnitVisibility.
  - Off: bIgnoreForCover, bIgnoreForPathing, bInteractive, bUseRigidBodyCollisionForCover, bCanClimbOver.
  - CollisionType is not saved.
  - Its component: CollideActors, BlockActors, BlockZeroExtent, BlockNonZeroExtent and BlockRigidBody all on.
- **The small scout's side shell** (SSWingStructRev, 56 placings, 50 of them XComDestructibleActors) has those flags
  but bCanClimbOnto. Its 3 convex hulls are met by both traces.
- **The energy fields** collide (bCollideActors) but block no actor and are no world geometry. They ignore cover,
  and their CollisionType is COLLIDE_TouchAllButWeapons. The battle's traces meet their 6 hulls; the engine's
  trace does not.

**What it means.** The game's hull pieces never rely on their drawn triangles for collision. A shell that saves both
flags true and carries thin convex pieces does what the game's own hull does. E2 is still owed to show it in a
battle.

## A6. How many collision elements the game's large pieces carry

**Numbers** (elements per mesh: convex hulls, boxes, spheres and capsules; spheres and capsules were never found):

| Family | Meshes | Elements: least, middle, most | Largest |
|---|---|---|---|
| small scout | 25 | 1, 3, 19 | the dome SSRoof 19 hulls (387 corners); ceiling 10 (5 + 5 boxes); spider arch 8; side shell 3 |
| large scout | 67 | 1, 2, 44 | ceiling LSCielingMain 44 (29 + 15 boxes); LSRoofMain 16; skirts 8 to 14 boxes |
| overseer | 4 | 1, 1, 3 | |
| abductor | 105 | 1, 1, 13 | AbductorWing 13 (3 + 10 boxes); AbductorFrontEnd 7 |
| big ships | 148 | 0, 1, 33 | BattleshipFrame_WallC 33 hulls; frame walls 16 to 20 |
| alien base | 152 | 0, 1, 10 | AlienMainFloorSShip_B 10 boxes |
| high ground: plateau pieces | 34 | 1, 5, 16 | see below |
| high ground: blocking rocks | 4 | 3, 4, 13 | rockBlockingPlateform2 13 boxes |
| high ground: branch ramps | 3 | 1, 1, 1 | one hull of 6 corners each |
| other large pieces (768 across or 384 high) | 1,165 | 0, 1, 50 | ExcavationGround_Dirt 50, TornGround 30, HighwayDbl_Busted_D_Edge 27 |

The high ground, one by one:

- **RockPlateaus.** Piece01 has 5 elements (1 hull and 4 boxes), Piece02 11 (2 and 9), Piece03 9 hulls (70 corners),
  Piece04 2 boxes, Piece05 3, Piece07 5 boxes, Piece08 7 hulls, Piece09 5 boxes, Piece10 1 box, TallPiece01 2 hulls
  and TallPiece02 1. Piece06 is placed in no base map.
- **The mud and snow twins** carry the same counts as the rock pieces they copy. The MudPlateau_Piece03 to 08 pieces
  carry 2 to 6 boxes, and StoneyPlateau_Piece02 16 (4 hulls and 12 boxes).
- **rockBlockingPlateform1** has 4 boxes, **2** 13 boxes and **3** 3 hulls.
- **BranchRamp_A, _B and _C** have one hull each.

**What it means.** The game's large pieces carry from 1 to about 20 elements, 44 to 50 at the very most. Most hull
pieces have 1 to 3, the large one-piece roofs and ceilings 16 to 44. The plan calls the high ground's collision
convex; read here, it is mostly boxes stepped to the terrain, with a few hulls.

A shell's count, printed beside these, is then within the game's range up to about 40 or 50. E7's three variants (1,
20, 200) cover the range and go well beyond it.

## A2. The ships' materials: band sheets and tiling ones

**What was read.** Every mesh of each kit placed in a map that shows the ship whole: 376 meshes in LSmallScout_River,
LLrgScout_Hillside, CLrgScout_Stonewall, COverseer_TheBarrens, LAbductor_FarmOutskirts, LSupplyShip_ForestGrove,
CBattleship_01 and AlienBase01. For each material its triangles were read, each with its texture's gradients in the
world and the spans of u and v over it. A material is classed (the script's notes give the thresholds) as:

- **tiles**: most of its area spans more than 0.3 of the texture both ways;
- **bands along u**: strips that span little of v, repeating along u;
- **bands along v**: the same the other way round;
- **mixed**: none of these.

**Numbers.** Of 68 materials, 31 are bands along u, 15 bands along v, 7 tiles and 15 mixed. By root:

- **ALIEN_Exterior** (all band sheets): `UFOIndustrialTileComboScout`, `...ComboAbductorWear`,
  `...ComboAbductorLadders`, `UFOIndustrial_LrgScout_TopCap` and `AlienDoorsFrame`.
- **ALIEN_Base**: `UFOIndustrialTileCombo`, `UFOIndustrialTileB`, `...Combo_HEX`, `...Combo_RED`, the battleship gun,
  the sectopod wall slats and others. They are band sheets but for the floors, which tile.
- **ALIEN_Base_Tint**: the supply ship's tiles, all band sheets.
- **ALIEN_Base_NoLMSPC**: `UFOIndustrialTileBScout`, `...TileBBattleship` (band sheets) and the alien base's floors
  (tiles).

**The first band catalogue.** A band is where the strips cluster across the texture: v taken modulo 1, by 256ths.
For each band below: where it lies in v, its share of the strips' area, how tall it is in the world, and its repeat
along the run, in world units. Every band of the small scout's two runs level on 91 to 99 per cent of its area.

- **UFOIndustrialTileComboScout** (the small scout's hull, also on the large scout): 99.9 per cent of its area is on
  strips, and a repeat of u spans about 343 world units along the run.

  | v | Share | High | Repeat along |
  |---|---|---|---|
  | 0.000 to 0.254 | 15% | 285 | 297 |
  | 0.273 to 0.469 | 12% | 215 | 378 |
  | 0.500 to 0.691 | 18% | 185 | 282 |
  | 0.715 to 0.984 | 53% | 339 | 381 |

- **UFOIndustrialTileB** (the scout's rim and inner wall bits):

  | v | Share | High | Repeat along |
  |---|---|---|---|
  | 0.000 to 0.250 | 24% | 285 | 477 |
  | 0.434 to 0.754 | 66% | 251 | 215 |
  | 0.922 to 1.000 | 6% | 185 | 479 |

- **UFOIndustrialTileCombo** (the shared sheet, on root ALIEN_Base) reads as *mixed* over all kits: the battleship's
  huge far pieces lay it with wide spans. On the small scout's pieces alone (the cap, the spider arches, the corner
  walls) it reads as bands along u.
- The other band sheets' bands are in the JSON (`a2`), each with its 64-step density profile.

**What it means, and the catalogue's limit.**

- **The ships' hull materials are band sheets**, as the plan supposed: strips stacked across v, repeating along the
  run every 280 to 380 units on the small scout.
- **The bands found are where the pieces' strips cluster, not the painted bands of the texture.** The hull pieces
  are curved and lay the sheet continuously across a wide range of v: the side shell's outer skin runs from v 0.97
  down to 0.84 over 232 units. So a band's world height is how the pieces use it.
- **The exact v of every stretch of a profile is in A3's sections**, and a made part carried on from a piece should
  take those (the plan's mapping "as its piece"). A finer catalogue would split each band where its density
  profile dips; that is the band measurer's work.
- **The building families were not read** (time); A2's script reads them by naming their maps and families.

## A3. Sections of the ships' roof, wall and rim pieces

**What was read.** Each kit piece at least 192 across or high whose name says roof, wall, wing, rim, cap, belly,
skirt, arch, ceiling and the like, but not a damaged or crashed state, a door, a floor, glass or a field. It is cut
across its run, by the plane square to the longer level side of its box through the box's middle, in the piece's
frame, and by its plan at half its height. The cuts:

| Kit | Pieces |
|---|---|
| small scout | 7: the dome SSRoof, SScoutCornerWallCap, SScout_Ceiling, the side shell SSWingStructRev, its lining SSWingStructRev_Int, SScoutSpiderArch, SScoutWall_Crnr |
| large scout | 22 |
| abductor | 56 |
| big ships | 69 |
| alien base | 14 |
| overseer | none matched |

Each chain comes with its points, its stretches (slot, material, length, the u and v they span) and the catalogue
band each stretch lies on.

**What the small scout's cuts show.**

- **The side shell** (cut across its run at local y 293) is three chains:
  - an outer skin (436 long) rising from the ground, bulging out and rolling over a crest into a short inner flap
    that ends open under the rim;
  - an inner wall (287) from near the flap's end up and over to a wall straight down at local x 103.7;
  - a closed box rim of TileB (134 round, 40 by 32) on top of that wall.

  So the shell is a closed D-shaped tube in section, open only at the bottom and at its ends.
- **The dome** is a broad shallow sheet whose edge comes down onto the shells' crests (next section).
- **The corner wall cap** is a short open profile (80).

The pictures of these cuts (in the private shots folder) show each chain on the plane's axes, each stretch in its
slot's colour, the side shell's outer skin as a tall hooked curve with the rim box at its top inside.

## For the S0 join

**The finding first: the side shell's top is not open.**

- The shell's mesh (`UFO_SmallScout.MeshesRev.SSWingStructRev`) has three open edges, and each is closed by the
  shell's own other faces within 4 to 8 units, or by the ground:
  - the outer skin's edge (1,260 long): the flap's end and the skin's foot;
  - the inner wall's edge (910): its top end and its foot;
  - the rim's open end (168).
- **What closes the ship's top is the dome** (`UFO_SmallScout.Meshes.SSRoof`, XComLevelActor_90). Its open outer rim
  lies on the shell's outer skin a little below the crest, 0.2 to 8.8 units off it (2.3 in the middle), for 525
  units along the shell. The dome rises from there, steeper first and flattening.
- So **a made roof part that "carries on from the side shell" carries on from that line**, where the dome's rim lies.
  It takes the dome's own first stretch of profile and leaves the shell's crest and flap tucked under it, as the
  game does. The Claw's flat deck plates at 190 stand in for that dome.

**The pieces.** In map **LSmallScout_River**:

- **XComDestructibleActor_15**, the shell to use: not mirrored. Its frame is a quarter turn: world = (-1376.0 +
  y, 1248.0 - x, 64.0 + z) from the piece's (x, y, z). Its matrix rows are [0, 1, 0, -1376.0], [-1, 0, 0, 1248.0],
  [0, 0, 1, 64.0].
- **XComDestructibleActor_16**: its mirror at the same corner (scale -1 on x, at -368.0, 240.0, 64.0).

The shell's box in its own frame is x -10.4 to 306.3, y 131.8 to 454.1, z -75.5 to 293.5. Its run is along local y
from about 132 to 300, where it turns a quarter toward +x and rises to its tall end at y 410 to 454. It draws two
slots:

| Slot | Material | Root |
|---|---|---|
| 0 | `TexLibraryUFO.Materials.UFOIndustrialTileComboScout` | ALIEN_Exterior |
| 1 | `TexLibraryUFO.Materials.UFOIndustrialTileB` | ALIEN_Base |

**The join line**, the dome's rim on the shell: 20 points, 525.2 long.

- Start: piece (60.2, 138.9, 183.7), world (-1237.1, 1187.8, 247.7).
- End: piece (306.3, 437.9, 241.7), world (-938.1, 941.7, 305.7).
- Its part along the straight run: 8 points, 174.9 long, ending at piece (60.7, 287.2, 209.7), world (-1088.8,
  1187.2, 273.7). Its piece points: (60.2, 138.9, 183.7), (60.7, 138.8, 180.3), (63.8, 138.8, 177.8), (52.5, 145.2,
  174.3), (41.2, 170.1, 172.6), (38.6, 199.6, 176.9), (41.4, 232.5, 188.7), (60.7, 287.2, 209.7).
- Past the straight part it climbs with the turn: (91.3, 326.0, 232.0), (127.4, 357.1, 250.8), (169.8, 382.0,
  265.9), (209.8, 398.9, 275.9), (250.9, 408.9, 283.8), (294.6, 413.5, 291.5). Then it drops down the tall end to
  (306.3, 437.9, 241.7).
- The line is not level: it rises from z 173 to 210 along the straight run, and to 291 at the turn's end.

**The plane to cut.** Local **y = 250**: across the straight run, world x = -1126.0. The JSON (`s0.sections`) also
holds y 160, 200 and 287.

The shell's section at y = 250, in the piece's (x, z), with world = (-1126.0, 1248.0 - x, 64.0 + z). Each stretch is
given by its points, with its slot, length and texture (v, and u where it matters; v at its start to v at its end):

- **Outer skin, open, 388.9 long:**
  - Points: (22.3, -75.1), (19.5, -66.5), (19.0, -64.8), (19.7, -64.0), (23.0, -59.9), (31.6, -55.9), (33.5,
    -55.1), (20.4, -26.4), (17.9, -20.6), (16.1, -20.2), (7.1, -18.4), (3.9, -16.5), (3.4, -16.2), (0.5, -7.3), (0.0,
    -5.9), (-0.8, 3.1), (-7.3, 52.8), (-6.9, 61.5), (-3.7, 110.2), (-1.3, 118.6), (11.3, 154.4), (15.5, 162.1), (33.6,
    190.2), (55.3, 206.3) the crest, (64.0, 204.2), (73.3, 202.7), (68.5, 183.8), (69.5, 158.1) the flap's open end.
  - Stretches:

    | Points | Slot | Length | Texture | Band |
    |---|---|---|---|---|
    | 0 to 6, the foot | 0 | 28.7 | v 1.655 to 1.627 | 2 |
    | 6 to 8 | 0 | 37.9 | v 0.127 to 0.094 | 0 |
    | 8 to 14 | 0 | 26.2 | v 1.626 to 1.656 | 2 |
    | 14 to 23, the skin from the foot to the crest | 0 | 232.5 | v 0.973 to 0.837 (-0.00058 a unit); u -0.905 to -0.836 | 3 |
    | 23 to 25, the crest | 0 | 18.4 | v 0.748 to 0.723 | 3 |
    | 25 to 27, the flap | 0 | 45.2 | v 0.966 to 0.882 | 3 |

- **Inner wall, open, 289.2 long:**
  - Points: (45.3, 115.6), (64.7, 161.5), (92.1, 177.3), (103.7, 187.1), (103.7, 115.6), (103.7, 22.4), (103.7,
    -5.4).
  - Stretches:

    | Points | Slot | Length | Texture |
    |---|---|---|---|
    | 0 to 3 | 0 | 96.6 | v 0.997 to 0.763 |
    | 3 to 4 | 1 | 71.5 | v 0.919 to 0.810 |
    | 4 to 5 | 0 | 93.2 | v 0.492 to 0.626 |
    | 5 to 6 | 1 | 27.8 | v -0.362 to -0.315 |

- **Rim box, closed, 134.2 round:** x 88.6 to 128.9, z 186.2 to 218.0, with its corners chamfered. All slot 1, v
  -0.209 to -0.528.

The same points in the world frame are in the JSON beside each chain.

**The dome's section at the same plane** (world x = -1126.0), its first 250 units from the rim:

- Piece points: (47.6, 195.4) the rim, (47.6, 202.1), (48.2, 204.0), (49.5, 207.6), (68.6, 231.8), (73.6, 236.2),
  (101.4, 256.3), (116.7, 264.6), (139.4, 276.8), (166.2, 287.2), (179.9, 292.4), (242.2, 307.7).
- World (y, z): (1200.4, 259.4), (1200.4, 266.1), (1199.8, 268.0), (1198.5, 271.6), (1179.4, 295.8), (1174.4,
  300.2), (1146.6, 320.3), (1131.3, 328.6), (1108.6, 340.8), (1081.8, 351.2), (1068.1, 356.4), (1005.8, 371.7).
- Its first stretch from the rim: slot 0, `UFOIndustrialTileComboScout`, 390.2 long. Its texture runs from (u, v)
  (-1.936, 1.960) to (-1.289, 1.799): v -0.00041 a unit, u +0.00166 a unit.
- **The dome's texture does not continue the shell's across the join.** It starts afresh at v 0.96 where the shell's
  skin under it is near v 0.85. Its rim overlaps the skin by a few units, so the seam is hidden by the overlap, not
  by matching textures.
- The dome's profile rises from the rim at about 50 degrees for 30 units, 36 for the next 35, 28, then 14 degrees by
  200 units in.

**A donor for the made part:**

- **CB2_MP_Blank** (the prefab tests' stage, where the Claw is pasted for game tests): every one of its 17 donors is
  an XComLevelActor placing of `Level_Design_Construction_Kit.Meshes.CFloor_864`, with **XComLevelActor_1** first.
  The mesh is a plate 864 by 864 by 2: 24 vertices, 12 triangles, one LOD, two half-float channels, one box element,
  no collision flag saved (so true). The placing is plain: it casts shadows, collides and is world geometry.
- **LSmallScout_River:** XComLevelActor_138 (`RocksVertPaint.MeshesGrass.RocksVertPaint96`: 100 vertices, one box)
  or XComLevelActor_1556 (`grassPlanes.Meshes.RockA_GroundPlane`, a 960 by 960 plane: 121 vertices, one box). Both
  are plain, in two half-float channels with one LOD.
- The other small scout maps' donors are in the JSON (`shellMaps`).

**Collision to match** (A4): the shell has 3 convex hulls (32 corners). The dome has 19 hulls, and its flags take the
class defaults: an XComLevelActor that is world geometry, collides, blocks, can be stepped and climbed onto, and gives
cover. The battle meets both by their simple collision.

## Proposed findings

Registered as F-295 to F-299 in the [findings register](findings-register.md), in this order:

1. **The side shell's top is not open.** SSWingStructRev's three open edges are each closed by its own other faces or
   the ground. The small scout's dome (SSRoof) is an open sheet whose rim lies on the shells' outer skin, 0.2 to 8.8
   units off it, for 525 units, a little below their crest. A roof carried on from a side shell carries on from that
   line. The dome restarts its texture there (v 0.96 over skin at about 0.85) and hides the seam by overlapping.
2. **The game's hull pieces are met by simple collision only.** No hull mesh of the four ship kits saves
   UseSimpleLineCollision or UseSimpleBoxCollision false, so every colliding hull piece is met by its convex hulls and
   boxes for lines and swept boxes alike. The one exception is the alien base's alienIndusWallMain (all three
   false). 30 of 3,035 donor meshes over the 97 base maps save line and box false, most of them flat things on the
   ground.
3. **No donor is in every map.** Any of the 97 base maps has donors for a shell, but no mesh is a donor in every one:
   three meshes cover all by any placing (the sky dome, LDKit2 1x1x1, the construction kit's CFloor_864) and nine by
   plain placings. A shell should take its donor from the map it is built in, preferring a plain placing.
4. **The game's large pieces carry 1 to about 20 collision elements.** Ship hull pieces have 1 to 19 (middle 1 to 3),
   one-piece roofs and ceilings 16 to 44, the high ground's plateau pieces 1 to 16 (middle 5, mostly boxes, not
   hulls), the blocking rocks 3 to 13, the branch ramps 1 hull each, and other large pieces at most 50.
5. **The ships' hull materials are band sheets.** On roots ALIEN_Exterior, ALIEN_Base, ALIEN_Base_Tint and
   ALIEN_Base_NoLMSPC, they are laid as strips across v, repeating along the run every 280 to 380 units on the small
   scout. The kits' floors and glass tile. Curved hull pieces sweep v continuously, so the bands found are usage
   clusters. A made part carried on from a piece should take the piece's own v from its section, not a catalogue
   band.

## Left undone

- **A2 for the building families.** The script reads them once their maps and family patterns are named.
- **A finer band split**, at the dips of each material's density profile: the band measurer's work.
- **The open-edge finder** lives in the kits script; it belongs in `kit.py` as `edges`, with which neighbour closes
  each loop (the plan's section 7.2).
- **A5, A7, A8**: not in this work order.
