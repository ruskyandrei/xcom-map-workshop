# Made shells: the game's high ground as shapes, and its paint (audits A7 and A8)

Date: **4 December 2026**. Status: **read offline; nothing built, nothing tried in the game.** Two of the audits the
made shells plan (kept private) asks for before its ground role is built (stage S6): A7 reads the game's high ground
as shapes, the plan's `land` reader run by hand; A8 reads how each material instance on it mixes its layers by the
painted vertex colour, which gives the first paint catalogue,
[tools/bake/looks/paint.json](../tools/bake/looks/paint.json).

## How they were read

- **A7**: [made-shells-high-ground.py](evidence/made-shells-high-ground.py), output
  [made-shells-high-ground-2026-12-04.json](evidence/made-shells-high-ground-2026-12-04.json). It opens every base
  map of the install (97; 28 place the pieces) and reads, for every listed actor whose static mesh is a high-ground
  piece, the mesh (LOD 0), its collision (its BodySetup's elements), the actor's and component's flags, the map's baked
  tiles (floors, flags, cover, links) and every other piece standing near it. 1,903 placings of 31 meshes, 85 mesh and
  scale pairs. The script's docstring says how each number is made.
- **A8**: [made-shells-paint.py](evidence/made-shells-paint.py), output
  [made-shells-paint-2026-12-04.json](evidence/made-shells-paint-2026-12-04.json) and the catalogue. For each of the 15
  material instances the pieces draw with, and `RocksRiver_VertPaint` (F-167's, named by experiment E12), it takes the
  compiled colour program from the editor's cache of exports (the likeness export's, exports 50 to 53) or, where the
  cache has none, slices it from the install's shader cache as the export does; reads the program as a formula (which
  textures are its layers, in which order, by what weight); checks the formula on numbers (each texture's colour set to
  0 and to 1 with tools/viewer/shader_eval.py); and weighs each layer on the painted colours A7 found on the game's own
  pieces, by slope.
- Commands (placeholders: `<repo>`):
  `python -B <repo>/research/evidence/made-shells-high-ground.py --output <file>` (about three minutes), then
  `python -B <repo>/research/evidence/made-shells-paint.py --output <file> --catalogue <repo>/tools/bake/looks/paint.json`.
- Families by mesh name: **plateau** (`RockPlateaus.Meshes.RockPlateau_Piece01` to `10`), **mud** (`MudPlateaus`
  `RockPlateauMud_Piece01` to `12`), **stone** (`StoneyPlateaus.StoneyPlateau_Piece02`, `05`), **tall**
  (`RockPlateau_TallPiece01`, `02` and their mud twins), **blocking** (`rockBlockingPlateform1` to `3`), **ramp**
  (`BranchRamp_A`, `B`, `C`). The mud and stone pieces are the plateau meshes' twins: the same outlines and heights
  (Piece03 and RockPlateauMud_Piece03 measure the same to the unit), other materials, a few with UVs of their own.

## A7: the game's high ground as shapes

### What is placed where

| Family | Placings | Maps | Classes | In the tile grid: whole / part / outside | Floor role on | Paint |
|---|---|---|---|---|---|---|
| plateau | 968 | 22 | XComLevelActor 892, StaticMeshActor 76 | 365 / 254 / 349 | 824 | painted 433, mesh's colours 535 |
| mud | 344 | 7 | XComLevelActor 292, StaticMeshActor 52 | 101 / 107 / 136 | 252 | painted 214, mesh's 109, none 21 |
| stone | 9 | 2 | XComLevelActor 9 | 0 / 1 / 8 | 9 | painted 2, mesh's 7 |
| tall | 52 | 8 | XComLevelActor 39, StaticMeshActor 13 | 0 / 0 / 52 | 17 | mesh's 43, none 9 |
| blocking | 117 | 8 | XComLevelActor 108, StaticMeshActor 9 | 0 / 1 / 116 | 30 | none 117 |
| ramp | 413 | 25 | XComLevelActor 411 | 403 / 5 / 5 | 411 | none 411 |

- **The tall and blocking pieces stand outside the playable grid.** Every tall piece and all but one blocking piece
  lie wholly outside the map's tile grid: they are the scenery round its edge, which is why nobody stands on them,
  not their flags (floor is on for 30 blocking pieces, and their roles vary: walking off on 53, cover off on 73). A
  third of the plateau and mud placings are outside it too, the same pieces used as distant ground. What follows
  about tiles counts only placings inside the grid.
- Scale: 864 of the 968 plateau placings stand at scale 1, the rest at 1.25 to 3 (mud up to 4); none is stretched
  unevenly; one placing in all is tilted (more than a degree). Ramps are never scaled.
- Plateau flags, as resolved (tools/viewer/piece_flags.py): an XComLevelActor with walking, cover, sight, floor and
  mouse on (855 of 892), `bCanStepUpOn` true (944 of 968), `bCanClimbOnto` true (every XComLevelActor placing of the
  plateau, mud, stone and ramp families; false on 41 blocking pieces), `bCanClimbOver` not set, colliding (843; the
  125 that don't have their component's `CollideActors` off). The mud, stone and ramp pieces are the same.

### Levels

- **The tops stand on whole levels.** A plateau's own tops are at 63.8, 125 to 128 and 188 to 194 over its pivot (one,
  two and three levels less 0 to 4 units), and its pivot is placed on a level line: the main top's height over the
  map's tile corner is within 3 units of a whole number of levels on 769 of 968 placings (752 of the 864 at scale 1);
  most of the rest are scaled pieces (at 1.25 a one-level top stands 80 up) or stand on maps whose levels start off a
  whole 64 (below).
- **Over the ground at its foot** (the highest baked floor below the top in the tile columns round it): one level on
  490 of 678 plateau placings read, two on 83, three on 56; mud one level on 163 of 235. The median top is 63.8 over
  its ground.
- **A map's level line** (its tile corner, and its commonest floor on the bottom level over it; the output's `maps`):
  on 21 of the 28 maps the ground lies 1 over the corner (on 17 the corner at -1 and the ground at 0; on the Barrens
  and Badlands scout maps the ground at 192, on CSmallScout_DirtRoad at -64, on CSmallScout_Roadhouse at -128). On the
  others the levels start off it: DLC2_3_Furies's ground is 17 over its corner, URB_StreetOverpass_EWI's 13,
  LSmallScout_River's 3, LAbductor_WindingStream's 2, and on three maps the ground lies 61 over the corner, 3 under a
  level line (CAbductor_ScorchedEarth and URB_HighwayConstruction_EWI: ground at -4, corner at -65;
  COverseer_ForestTrench: -68 and -129). A made top is set over the map's own ground and line, not over 0.

### Faces

The faces below every top, sampled outward from the top's edge every 4 units down to the foot or the next terrace
(medians over each family's meshes; per mesh in the output):

| Family | Mean slope (10% to 90% of the drop) | Steepest 16 units | Run 10% to 90% | Lip: drop 16 in | Half down at | Cliffs (60 or more) / banks (under 45) |
|---|---|---|---|---|---|---|
| plateau | 61 (47 to 75) | 75 | 40 | 3.5 | 0.7 | 0.5 / 0.2 |
| mud | 62 | 77 | 44 | 3.5 | 0.7 | 0.5 / 0.2 |
| blocking | 67 | 83 | 103 | 6.6 | 0.7 | 0.6 / 0.2 |

- **A one-level face drops 80% of its height in 12 to 18 units of run.** The one-level pieces (Piece03, 04, 05, 10)
  fall from 10% to 90% of their drop within 12 to 18 units; Piece03 (82 tiles of top) at a mean slope of 78, Piece05
  at 47. The taller pieces take longer: Piece08 (two levels) 28 units at 54, Piece09 (three levels) 32 at 72, Piece01
  48. Every family's face is steepest in its lower part (half its drop is reached 0.7 of the way along): a rounded lip
  of about 3 units in the first 16, then a steep face, then a short foot.
- By area (plateau meshes at scale 1): 31% of the drawn area lies at 0 to 10 degrees (the tops), 15% at 10 to 45, 15%
  at 45 to 75, 9% at 75 to 90, and 31% faces down (overhangs and the pieces' undersides), which a field from above
  can't see.
- Profiles by drop (plateau family): 252 drop one level, 245 a half level (to a terrace), 105 one and a half, 62 two,
  36 two and a half, 25 three.

### Ramps

| Ramp | Placings | Grade | Length | Rise | Clear width | Walkable | Collision |
|---|---|---|---|---|---|---|---|
| BranchRamp_A | 263 | 14.5 degrees (0.26) | 232 | 60 | 185 (1.9 tiles) | 3.9 tiles | 1 hull, drawn 3 over it |
| BranchRamp_B | 22 | 9.5 (0.17) | 571 | 96 | 166 (1.7) | 5.4 | 1 hull, drawn 12 over it |
| BranchRamp_C | 128 | 20.8 (0.38) | 416 | 158 | 203 (2.1) | 5.6 | 1 hull, drawn 6 under it |

- A ramp's tiles are sloped: 78% of its 2,199 floor tiles carry the sloped bit (0x4000), and none has cover (F-81).
  Its top lands one level over its ground on 263 placings, two on 98, three on 18.
- The baked links up onto a ramp's tiles are plain (1,550, rising 24 to 80, median 48, from the ground and the tile
  below); 285 links lead from ramps onto plateau tops.
- A branch ramp's steepest 16-unit stretch is 25 (A), 57 (B) and 80 (C) degrees: the branch's own lumps; the walking
  line is the hull's, not the drawn bark.

### Straightness

- **No straight run longer than about five tiles.** The longest straight stretch of a crest (edge cells within 8 of
  one line, no gap over 16) is 456 units in the median plateau mesh (248 to 656) against a crest 6,600 long: 7%. The
  foot: 440 (336 to 658). Only the mud Piece11 and its cap Piece12 have a long straight edge (1,336 of 3,192), and
  they are a straight-sided step.

### Roughness

Distance from the plane fitted to the surface within each grain (root mean square, medians over the meshes):

| Family | Tops at 8 / 32 / 96 | Faces at 8 / 32 / 96 | Median edge length |
|---|---|---|---|
| plateau | 0.1 / 1.1 / 6.7 | 0.5 / 3.5 / 14.3 | 51 |
| mud | 0.1 / 0.9 / 5.1 | 0.4 / 3.2 / 14.2 | 59 |
| blocking | 0.0 / 1.0 / 5.4 | 0.4 / 2.7 / 13.2 | 102 |
| ramp | 0.9 / 5.2 / 18.6 | 1.0 / 5.5 / 16.9 | 12 |

- The tops are level within a few units: the main top's height spreads by 3 (standard deviation, median; 1 to 7), and
  almost none of its faces read over 10 degrees. The roughness at 8 is the faceting of triangles about 50 across;
  the faces' character is in the 32 and 96 grains (3.5 and 14).

### Paint by slope

On the painted pieces (RockPlateaus_Ground's, 958 placings on 21 maps, weighted by area): the red channel is near 1
on what is level (mean 0.93 at 0 to 10 degrees) and about half on faces (0.55 to 0.56 at 30 to 90); green falls from
0.40 level to 0.33 at 30 to 45 and 0.13 at 75 to 90; blue and alpha stay near 1 (0.81 to 0.94, 0.99). The mud and
stone pieces paint the same way (mud: red 0.98 and green 0.75 level, red 0.62 to 0.69 and green 0.33 to 0.46 on
faces). A8 turns those colours into layers.

### Texture mapping

- **Tops are mapped from above, faces carry their own UVs at the same density.** On Piece02 to 05 76 to 91% of the
  top area maps as one planar projection from above (Piece10 27%; Piece01, 07, 08 and 09 none: their tops were
  unwrapped too); none of the steep faces does, nor as a box, yet their
  density matches the top's (scale 1: Piece03 260 units a repeat on top and 261 on the faces, Piece01 301 and 301)
  with a stretch of 1.1 to 1.2: the faces were unwrapped, not smeared.
- The density varies by piece: 195 to 465 units a repeat at scale 1 (Piece04 195, Piece09 464); a scaled placing
  scales it. One UV channel for the texture, the second for the lightmap.

### Collision against the drawn shape

- **Five convex hulls (3 to 11) a plateau, one a ramp, covering the drawn footprint.** On standable ground (drawn
  slope under 45) collision lies 0.6 over the drawn top (median of medians); at tile middles the median placing's
  90th percentile gap is 4 units, but over all tile middles 37% differ by more than 4 (25% at scale 1, 24% on the mud
  family; by mesh, over all its standable drawn ground every 8 units: Piece08 47%, Piece02 42%, Piece01 27%, Piece03
  3%).
- **The baked floor is the collision**, as F-83 says: the floor record's height minus the collision's top under the
  same tile middle is 0.0 (median), more than 4 on 3.6% of plateau tiles.
- So the game's own ground does not meet the plan's check P10 (feet within 4 units of the drawn ground under every
  tile middle): its pieces are drawn up to about 10 units off their collision at tile middles and nobody notices.
- Every mesh saves both simple-collision switches true.

### Ways up (the baked links)

- **Soldiers' climb links go up one-level faces.** Into the tops of plateau pieces: 4,273 ClimbOnto links rising 44 to
  85 (median 64), 2,266 JumpUp and 2,262 WallClimb rising 79 to 256 (median 128), 702 plain (24 to 94, median 40,
  from ramps and sloped ground). 513 of 968 placings are reached by a typed link. The mud family: 1,506 ClimbOnto
  (46 to 75), 414 JumpUp and WallClimb (96 to 192). So a face one level high is climbed onto where the bake finds room
  at its foot and crest; a face two levels high only by the jumping and wall-climbing links (which units take which is
  not read here).
- Ramps add plain links; 35 ramps carry typed links too.

### What stands at foot and crest

Per placing (plateau, mud):

| Where | Plateau | Mud | Commonest pieces | How far |
|---|---|---|---|---|
| foot (within 128 out) | 7.2 | 6.5 | bushes (Bush_A_B, Bush_A_B_Dry on mud), grass planes, rocks (RocksNoWalk96, 96B), pines, cattails | rocks and bushes 32 to 34 out (median), grass 52 to 62 |
| face | 1.1 | 1.0 | bushes (Bush_A_B), cattails, tree cover, ferns, rock piles | |
| crest (top within 96 of its edge) | 1.9 | 1.7 | bushes, trees (pineTree, TreeCover96), grass | trees 18 in, bushes 48, rocks 51 to 57 |
| top | 1.9 | 2.3 | bushes, pines, ferns, grass patches, rubble | |

- Spacing: about one dressing piece every 520 units of foot (plateau; mud 630) and every 1,100 of crest (mud 1,300):
  feet are dressed, crests lightly, faces with a bush now and then.
- The other pieces at a plateau's foot are often more high ground (799 of the plateau's foot pieces, Piece10, the
  one-tile step, the commonest): the game builds rises of several pieces.

### What it means for the ground role

- **Levels and faces (`plateau`, `cliff`, `bank`):** tops a whole number of levels over the ground, within 3 units;
  a cliff takes the game's profile: a rounded lip of about 3 units in its first 16, 80% of a level's drop in 12 to 18
  units of run (mean 47 to 78 degrees), steepest in its lower part, a short foot; a bank is the same at under 45 (a
  fifth of the game's profiles). Two- and three-level faces are a level face repeated or a steeper one (Piece09: 72
  degrees over 32).
- **`rough`:** layers of about 3.5 at a 32 grain and 14 at 96 on faces; tops within 1 at 32 and 7 at 96 (the main top
  spreading 3); nothing straighter than about 450 units along a crest or a foot.
- **`ramp_along`:** grades of 9.5 to 21 degrees, clear widths of 1.7 to 2.1 tiles, rises of one to two and a half
  levels; tiles on a ramp read sloped and give no cover; plain links lead off its top onto the level.
- **Collision (`land`):** five hulls or so a piece serve the game; the gap to the drawn top under tile middles runs to
  about 10 units on its own pieces, so P10's 4 is stricter than the game; a ramp is one hull.
- **Ways up (P9):** a made top one level high will be climbed onto unless nothing at its foot or crest leaves room:
  the game's own one-level plateaus carry ClimbOnto links everywhere. A top meant to be reached only by its ramp must
  be more than a level up, or stood about with what stops the climb (E11 says which).
- **Dressing (`dress`):** rocks and bushes about 30 out from the foot every 500 or so; a tree or bush 20 to 50 in from
  the crest every 1,100; a bush on a face now and then.

## A8: its paint, by material instance

### The catalogue

| Instance | Master | Mixed by | Layers, base first (the texture this instance gives each), and what brings each | Named, not drawn | UV channels |
|---|---|---|---|---|---|
| RockPlateaus_Ground | ENV_ForestGround (switch Rock_DifNrm off) | vertex colour | **Dirt** (RockA_DIFF, grey rock); **Grass** (Grass_New_DIFF) by saturate(2 R - Dirt.a); **Leaves** (GroundLeaves_DIFF) by saturate(Leaves.a G) | Rock (Rock_B_DIFF) | 1 |
| RockPlateaus_Ground_CherryBlossom | ENV_ForestGround | vertex colour | Dirt (RockA_DIFF); Grass (Grass_New_DIFF) by R; Leaves (GroundLeaves_CherryBlossomDIFF) by G | Rock | 1 |
| StoneyPlateaus_Ground | ENV_ForestGround | vertex colour | Dirt (RockA_DIFF); Grass (Grass_New_DIFF) by R; Leaves (CraterRubble_DIFF) by G | Rock | 1 |
| RockPlateaus_Mud | ENV_ForestGround | vertex colour | Dirt (RockMud_DIFF, brown rock); Grass (GroundForestMudPlateauDirt_DIFF, mud) by R; Leaves (RurUS_GrassDry_DIFF, dry grass) by G | Rock | 1 |
| RocksRiver_VertPaint (F-167) | ENV_ForestGround | vertex colour | Dirt (chasm1_Dif, grey); Grass (GroundForestMudPlateauDirt_DIFF, mud) by R; Leaves (Grass_New_Dark_DIFF, dark grass) by G | Rock | 1 |
| SnowForestGround | SnowGround_VPaint | vertex colour | Botom_Diffuse (Rock_DIF, rock); Mid_Diffuse (SnowForestGround_DIFF) by saturate(2 R - Botom.a); Top_Diffuse (Snow_DIF) by smoothstep(saturate(3.33 (2 G Top.a - 0.7))) | none | 1 |
| GroundForest_Dirt | VP_Terrain_Sharp | vertex colour | Botom_Diffuse (GroundForestDirt_DIFF, dirt); Mid_Diffuse (Grass_New_DIFF) by saturate(2 R - Botom.a); Top_Diffuse (GroundLeaves_DIFF) by smoothstep(saturate(5 (6 G Top.a - 0.8))) | none | 1 |
| rockBlockingPlateform1, 2, 3 | ENV_TerrainCliffKit | a mask texture on UV 1 | Diffuse_Rock (RockA_DIFF); Diffuse_Dirt (Grass_Dry_Lighter_DIFF) by saturate(BlendZ_Mask.r); Diffuse_Grass (Grass_New_DIFF) by that times BlendZ_Mask.g | none | 2 |
| RockPlateauMud_TallPiece_02 | ENV_TerrainCliffKit | mask on UV 1 | Diffuse_Rock (RockMud_DIFF); Diffuse_Dirt (Grass_Dry_Lighter_DIFF); Diffuse_Grass (GroundForestMudPlateauDirt_DIFF) | none | 2 |
| RockC (the branch ramps' rock) | ENV_TerrainCliffKit | mask on UV 1 (DifferenceClouds) | all three layers the same RockC_DIFF | none | 2 |
| TreeBark_A, TreeSplinter_A, GroundForestDirt_A, RiverMud_A_DIF | PROP_ masters | nothing | one texture | none | 1 |

- **A layer's name says nothing of its texture.** ENV_ForestGround's four parameters are Rock, Dirt, Leaves and
  Grass; RockPlateaus_Ground puts a rock texture in Dirt, RocksRiver_VertPaint a mud texture in Grass. The catalogue
  names each layer by its parameter and the texture the instance gives it.
- **No ENV_ForestGround instance draws its Rock parameter** (switch Rock_DifNrm off on every one read), as F-167
  found on RocksRiver_VertPaint; the program and the numbers agree on every instance (the textures whose colour moves
  the result are the formula's layers, and those alone).
- The mixing is a height blend: a layer comes in where the channel is high enough to beat the layer under it's
  alpha (2 R - Dirt.a), so the border follows the texture's own pattern, not a straight line.

### Where each layer is on the game's pieces

The share of the colour each layer gives (by area, from the painted colours, the textures' alpha averaged):

| Instance | Layer | All | 0 to 10 | 10 to 20 | 30 to 45 | 75 to 90 |
|---|---|---|---|---|---|---|
| RockPlateaus_Ground | Dirt (rock) | 0.34 | 0.11 | 0.33 | 0.55 | 0.57 |
| | Grass | 0.57 | 0.77 | 0.53 | 0.34 | 0.38 |
| | Leaves | 0.10 | 0.13 | 0.14 | 0.11 | 0.04 |
| RockPlateaus_Mud | Dirt (rock mud) | 0.16 | 0.03 | 0.18 | 0.39 | 0.39 |
| | Grass (mud) | 0.50 | 0.57 | 0.51 | 0.38 | 0.36 |
| | Leaves (dry grass) | 0.34 | 0.41 | 0.31 | 0.23 | 0.25 |
| StoneyPlateaus_Ground | Dirt (rock) | 0.28 | 0.06 | 0.26 | 0.38 | 0.50 |
| | Grass | 0.48 | 0.60 | 0.42 | 0.41 | 0.41 |
| SnowForestGround | Botom (rock) | 0.13 | 0.02 | 0.10 | 0.23 | 0.31 |
| | Top (snow) | 0.64 | 0.85 | 0.71 | 0.53 | 0.29 |
| RocksRiver_VertPaint | Dirt (grey) | 0.27 | 0.02 | 0.28 | 0.61 | 0.42 |
| | Leaves (dark grass) | 0.55 | 0.92 | 0.55 | 0.29 | 0.44 |
| rockBlockingPlateform1 (mask) | Diffuse_Rock | 0.76 | 0.15 | 0.07 | 0.42 | 0.94 |
| | Diffuse_Grass | 0.22 | 0.78 | 0.92 | 0.55 | 0.05 |

- **Grass on what is level, rock on the faces, with one instance: RockPlateaus_Ground** (and its stone and cherry
  blossom twins). Its base layer is a rock texture, so wherever the red channel is low the face is rock; red high
  brings grass, green leaves. The game paints it softly: rock is a little over half the faces' colour, grass three
  quarters of the tops'. The mud and snow instances do the same with their own rock. **RocksRiver_VertPaint draws no
  rock**: its base is a grey chasm texture (F-167); a map that has only it needs RockPlateaus_Ground brought from a
  map that places it (21 maps: the forest, marsh and farm maps, CLrgScout_DeepWoods, LSupplyShip_ForestGrove and
  others; mud on the Barrens and Badlands maps and CAbductor_Cliffside, snow on DLC2_3_Furies).
- **The cliff kit is no paint.** ENV_TerrainCliffKit lays grass by a mask texture read on UV channel 1, which on the
  game's pieces is their lightmap channel; the blocking pieces' masks were painted for those pieces (rock 94% of
  their faces' colour at 75 to 90 degrees, grass 78 to 92% at 0 to 20). A made mesh's UV 1 is its own lightmap, so
  the mask would land at random: these instances are drawn in their main colour (the fallback).
- **Every painted instance needs one UV channel** (the texture's); the cliff kit needs two.

### What it means for the ground role

- `paint` can draw rock on faces under grass with RockPlateaus_Ground: red 1 (and green low) on what is level, red
  about 0.3 or lower on faces, green for leaves where wanted; RockPlateaus_Mud and SnowForestGround the same in their
  own looks. The border is uneven by the textures' alpha; a seeded wobble in the painted red adds to it.
- The paint has to go to the instance's own channels: Grass is red for all ENV_ForestGround and VP terrain
  instances read here, the top layer green, blue and alpha unused.
- E12's subject stays RocksRiver_VertPaint (no rock) and should add RockPlateaus_Ground (rock on faces), the instance
  a made rise would use.

## Proposed findings

Registered as F-300 to F-306 in the [findings register](findings-register.md), in this order.

1. **The game's tall and blocking rock pieces are scenery outside the tile grid.** All 52 tall pieces and 116 of 117
   blocking pieces lie wholly outside their map's tile grid; a third of the plateau and mud placings too. They are not
   kept from being stood on by their flags. (A7)
2. **The game's one-level plateaus are climbed: the bake links their tops to their feet with ClimbOnto.** 4,273
   ClimbOnto links (rise 44 to 85, median 64) lead onto plateau tops and 1,506 onto mud tops; 2,266 JumpUp and
   WallClimb links (rise 79 to 256, median 128) onto two-level ones. Bears on F-129 and on E11: a made top one level
   high will be climbed onto as the game's are; only higher faces need the ramp, for soldiers. Which unit takes which
   link is not read. (A7)
3. **The game's ground is drawn up to about 10 units off its collision at tile middles.** The baked floor is the
   collision's top (0.0 median, 3.6% over 4), while the drawn top differs from it by more than 4 at 37% of plateau
   tile middles, 25% at scale 1 (median placing: 90th percentile 4; Piece02 on 42% of its standable ground; scaled
   pieces more). The plan's P10 limit of 4 is stricter than the game's own pieces. (A7)
4. **A ramp's drawn bark lies off its single hull by 3 to 12 units.** BranchRamp_A, B and C each collide by one convex
   hull; the drawn walking line is 3 over it (A), 12 over (B), 6 under (C); 78% of their tiles are sloped and none has
   cover. (A7)
5. **The high ground's faces carry their own UVs at the top's density.** Tops map from above (76 to 91% of their area
   on Piece02 to 05), faces neither from above nor as a box, at the same units a repeat (stretch 1.1 to 1.2). (A7)
6. **RockPlateaus_Ground draws rock on faces and grass on tops by red, from one instance; no ENV_ForestGround
   instance draws its Rock parameter.** Its Dirt parameter holds a rock texture (RockA_DIFF); Grass comes in by
   saturate(2 R - Dirt.a), Leaves by saturate(Leaves.a G); Rock_DifNrm is off on all five instances read, so their
   Rock texture is never sampled. A layer's parameter name says nothing of its texture (RocksRiver_VertPaint's Grass
   is mud). Extends F-167. (A8)
7. **ENV_TerrainCliffKit mixes by a mask on the lightmap channel, not by paint.** The blocking pieces, the mud tall
   piece and RockC lay grass by BlendZ_Mask read on UV 1, the lightmap channel on their meshes; a made mesh can't
   reuse it. (A8)

## Left undone

- The face profiles come from a field seen from above: overhangs and undersides (31% of the drawn area) are counted in the slope
  table, not profiled.
- The dressing is classified by mesh name (`DRESS`); a piece whose name says nothing lands in "other" (about 4%).
- Which units take ClimbOnto, JumpUp and WallClimb links is not read; the bake's links are, not the battle's.
- Streamed levels' pieces are not read.
