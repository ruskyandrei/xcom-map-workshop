# EXP-120: a made floor broken by a rocket (KB-54), and the floors that hold and the posts that fix it

Date: 4 December 2026. Status: **runs A and B played**: the report reproduced (run A), and the fix passed (run B):
a made floor that holds took two rockets and a 1000-point hit unbroken, one with Breaks in battle broke with its
tiles open, and the posts at made walls' joints stood (F-294 verified, F-324). The holding floors and joint posts plan's A1, A2 and its game check (the plan is private). Played unattended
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

The builds of the holding floors branch: `EXP120HoldingFloors` with `--breaking` (room A's floor and roof hold: no
damage columns; room B's break in battle: their columns kept, the keep-whole setting off; every room wall with posts
at its corners) and `EXP120JointPosts`. Each rocket test from a fresh start of the map (the rocket's cooldown allows
one a battle); the same readings as run A. No log line of any session names a column ("ColumnIdx >=
FragmentColumns.Num", "REBUILD PATHING", "FragIndex >= ChunkHealth").

| Test | Outcome | What showed it |
| --- | --- | --- |
| F1. Room A, a rocket fired up at its floor | **passed: not broken** | 10 fracturing pieces took 35; from above the floor drawn whole over the shooter; every tile of the room kept its floor in the save; a soldier walked onto the hit tile and stood on the drawn floor at 278; the tile (-1584, -816) that read the ground after every hit in run A read the floor |
| F2. Room A, a rocket fired down onto it | **passed** | the floor drawn whole; a soldier walked onto the hit tile and stood on it |
| F3. Room A, `ExplodeIt 480 10 1000` on its floor (a hit of 1000) | **passed** | 10 pieces took 1000; the floor drawn whole, its tiles read the floor, a soldier beside the burst still on it |
| F4. Room B (Breaks in battle), a rocket fired up at its floor | **passed: broken, tiles open** | 12 pieces took 35; the cursor over the room read the ground (64); the room's floor tiles went from 12 to 0 in the save; from above no floor drawn, the shooter seen on the asphalt; no upper-storey tile could be ordered |
| F5. A quicksave in room A loaded | unclear | the load list showed only the copy's old Ironman save; nothing was loaded |
| P1. The L: `ExplodeIt 192 10 1000` at its corner | **passed** | the ground storey broken round the corner; a narrow post standing the ground storey's full height at the corner; the upper storey whole over the gap, on the post and the walls' unbroken ends |
| P2. The T: the same at the stem's end | passed, with a doubt | the stem's ground storey broken, its upper storey held at the joint by a post from the ground to the top; the pictures do not tell the stem's strip from the through wall's |
| P3. The crossing: the same in one of its corners | **passed** | a post standing at the crossing from the ground to the top, the ground storey broken round it with nothing left between the hole and the post's own strip; its foot a little ragged |
| P4. Beside a standing post | read | a soldier on the tile touching the L's post had high cover toward it (30); ordered one tile across the old wall line beside the post, he walked there (whether that cover is the post's or the wall's tiles' was not told apart) |

Rooms A and B after their rockets: their walls gone on both storeys but for the corner posts, standing their full
height; room A's floor and roof stand over them, as the game has no rule of support (the plan's P9). In room B one
slanted slab of wall stayed up between two posts.
