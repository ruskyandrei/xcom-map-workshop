# EXP-120: a made floor broken by a rocket (KB-54), and the floors that hold and the posts that fix it

Date: 4 December 2026. Status: **run A played** (the report reproduced; the game's own floors); run B (the fix) to
come. The holding floors and joint posts plan's A1, A2 and its game check (the plan is private). Played unattended
in the LWR v3 lab copy (the game-test skill), checking only what is new. Findings F-294 and the executable's reading,
[frac-hold.md](../native/frac-hold.md).

## The projects

- `EXP-120 holding floors` ([exp120_project.py](../../tools/editor/examples/exp120_project.py)) on URB_Bar's parking
  lot, quick builds (no baked light). Room A: x -1728 to -1344, y -1056 to -768 (tile centres x -1680, -1584, -1488,
  -1392; y -1008, -912, -816), free-form made walls of the research outpost's outside wall in two storeys (0 to 200,
  200 to 392), a doorway at (-1584, -1008); a made floor of the report's look (Core 512 SFloor B, donor
  URB_PoliceStation `XComFracLevelActor_1`, its keep-whole setting copied), its top 208; a made roof at 400. Run B's
  build adds room B (`--breaking`): x 768 to 1152, y -864 to -576, its floor and roof with Breaks in battle.
- `EXP-120 joint posts` ([exp120_posts_project.py](../../tools/editor/examples/exp120_posts_project.py)): an L, a T
  and a crossing of made walls (Wall ExtCROWN 256B), for run B's posts.
- Game tiles count from (-2784, -1920, 0): tile centres at x -2736 + 96 i, y -1872 + 96 j.

## Run A: the report reproduced, and the game's own floors (A1, A2)

The build of room A as the editor made floors before the fix (its floor keeps the keep-whole setting and its columns).
The squad's heavy carries LWR v3's rocket launcher
([squad_lwr3_rocket.txt](../../tools/viewer/tests/squad_lwr3_rocket.txt): `eItem_ExaltRocketLauncher` and the
`ePerk_FireRocket` perk; the default squad's large item 7 is a Gauss autorifle on LWR v3). Each test from a fresh start
of the map (a load from the pause menu took the copy's old Ironman save; the game hung). The floor read from above by
the cursor (`aim --floor 1`), a soldier sent onto the hit tile, the tiles from a quicksave (`save_tiles.py`), and a
picture straight down on a soldier against one taken before the hit (with the camera's look-at, the cutaway hides the
made floor even when it is whole).

| Test | Outcome | What showed it |
| --- | --- | --- |
| 1. A rocket fired up at the floor from the ground storey | **broken, tiles kept** (the report) | 10 fracturing pieces took the rocket's 35; from above, no floor drawn over the room where the tiled floor was before, the ground seen; every tile of the room kept its floor in the save; a soldier walked onto the hit tile and stood at 278, over nothing |
| 2. An HE grenade on the floor (twice) | not broken | 8 fracturing pieces took 35; the floor drawn whole round the burst; a soldier walked onto the burst tile and stood on it |
| 3. A rocket fired down onto the floor | **broken, tiles kept** | as test 1 |
| 4. `ExplodeIt 480 10 35` under the floor, no direct hit | not broken | the burst 136 under the plate: fragments 128 or more over a burst are passed over |
| 5. URB_PoliceStation's own floor `XComFracLevelActor_1` (keep-whole setting on), a rocket up | unclear, leaning broken with tiles kept | its strip's tiles kept their floor and a soldier stood on the hit tile at 344; rubble heaped below him, but no picture showed whether the strip under him was gone |
| 6. URB_Bar's upstairs strip `XComFracLevelActor_17` (no keep-whole setting), a rocket up | **broken, tiles open** | its floor tiles went from 10 to 1 in the save; the cursor over it read the floor below (80; 274 before); the soldier stood on the ground floor among the strip's fragments |

So the keep-whole setting is what kept the tiles: the made floor broke under a rocket as any floor does, and the game
did not work its tiles out again (the executable's reading: [frac-hold.md](../native/frac-hold.md)). A grenade broke
nothing where a rocket broke the floor: by the reading, a slab's columns each list every fragment their cell touches,
and a rocket's blast, twice the grenade's reach, takes its 35 from a fragment once for every damaged column listing it,
past masonry's 80.

Read on the side:
- On LWR v3 the rocket's aim at a storey above the shooter falls first on the shooter's own storey;
  `console Mouse_Scroll_Up` in the rocket's view raises it to the storey above.
- One tile of room A, (-1584, -816) on the upper storey, read the ground with the cursor after the grenade and both
  rockets, where the floor was still drawn; in the save its tile one level up lost its flags. Not followed.
- The police station's `XComFracLevelActor_1` covers a strip of tiles at x 911, y -145 to 335, top 274; the bar's
  `XComFracLevelActor_17` the tiles (13 to 22, 21), top 210.

## Run B: the fix

To come: room A's floor and roof hold (a rocket up, a rocket down, a 1000-point hit), room B's break with their tiles
open, and the posts of the L, the T and the crossing stand when the walls round them are blown.
