# EXP-126: a covert extraction with everything a project can change in it, triggers cleared (the EXALT missions plan, combined run)

Date: 5 December 2026. Status: **played to the win** on the LWR v3 lab copy (passed). Plan:
`private/plans/todo/exalt-missions-plan.md`, section 10. This one session takes in run R3 (EXP-124's moved array and
operative), R4's moved landing with the triggers cleared (Part B, and F-330's fix in the game), R5's moved reinforcement
set (Part D) and R7's added and deleted arrays (Part F).

## What is built (offline)

[exp126_project.py](../../tools/editor/examples/exp126_project.py) makes project `00000000-0000-4000-8000-000000000126`
("EXP-126 covert extraction"), built quick as `URB_Liquor_X126` into the scratch store `<lab>\scratch\exalt-runs`. Its one
mission is URB_LiquorStore's covert extraction (record 1, streaming `URB_LiquorStore_CovExt`), the map's triggers cleared
(`cleared: {triggers: {}}`). It compiles with no warning. Notes: `mission-evac`, `talk-cleared` (2 voice lines, 1 touch
trigger) and `talk-left` (12 voice lines). The Build's first try failed in `native_copy.py` on the added array; that is
fixed on this branch (ledger entry 2026-12-05-added-and-deleted-arrays-tiles).

Each edit stands in its own part of the map:

| Where | Edit |
| --- | --- |
| south-east | the landing and the evac |
| east | array 4 moved |
| west of the middle | the operative's point |
| north-east | array 1's reinforcement points |
| south-west | array 3 deleted, a fifth array added |

**The landing (south-east).** The level brings no landing, so the squad lands at the map's one landing and leaves from
the evac beside it. A zone marked Plain EW moves that landing from its frame at (1875, -1776), facing east, to
(1295, -1777, 48), facing north: six tiles west and a quarter turn.
- The script picked the nearest such place whose soldier points' and evac box's tiles are free floor with nothing over
  them, and whose grounded Skyranger, carried with it, stays off the grid. 48 is the height of Long War's own lines for
  the map.
- The native edit moves the landing's ten actors and the Skyranger, to (233, -2990), off the grid. The drop-ship
  intro's flight place moves with it (`SeqAct_SetLocation_21`, from (3088, -2838)).
- The evac follows, turned a quarter about the frame:
  - the floor marker `XComLevelActor_5` to (1295, -1782); `pisEvac` and the icon emitter over it;
  - the evac-sized `TriggerVolume_0`, now about x 1055 to 1535, y -1918 to -1630;
  - the reinforcements volume `TriggerVolume_1`, now about x 671 to 3839, y -2398 to -8: the south-east quarter, where
    it covered the east half;
  - read back from the built copy.
- **The clear.** It takes the reminder volume `TriggerVolume_2` out of the level, so it is not moved. It switches off
  three events (`SeqEvent_RemoteEvent_0`, `_14`, `SeqEvent_Touch_2`) and no longer the four `Array<N>Proximity`
  listeners: before F-330's fix it switched off seven, and no array called its reinforcements.
- The compiler's `mission-evac` note counts six parts, the reminder volume among them: a wording gap, the copy is right.

**Array 4 and the operative (east; west of the middle)**, by EXP-124's rule:
- array 4 (`XComRadarArrayActor_2`) five tiles north, from (1200, -48) to (1200, 432), at -32. The base map's tiles are
  rebuilt where it stood and seeded (48) where it stands;
- the operative's point from its roof (-336, 1584, 531) to the ground at (-528, 912, 1).

**Array 1's set moved (north-east).** Array 1 (`XComRadarArrayActor_3`) stays at (48, 1680). Its set
`SpawnArray1Reinforcements` has five points north-east of it, x 237 to 987, y 1781 to 2358. They move to the open
street east of there, x 1103 to 1775, y 1295 to 1871:

| Point | From | To | Tiles from array 1 |
| --- | --- | --- | --- |
| `XComSpawnPoint_Alien_12` | (238, 2358) | (1103, 1871) | 11.2 |
| `XComSpawnPoint_Alien_17` | (340, 2258) | (1199, 1775) | 12.0 |
| `XComSpawnPoint_Alien_14` | (649, 1953) | (1487, 1487) | 15.1 |
| `XComSpawnPoint_Alien_13` | (340, 1781) | (1199, 1295) | 12.6 |
| `XComSpawnPoint_Alien_15` | (987, 1849) | (1775, 1391) | 18.2 |

They share no tile with the old points or with any other set's (one tile round each), and stand on free ground with
nothing over them. Each keeps its height over its floor and its turn.

**Array 3 deleted, a fifth array added (south-west).**
- Array 3 (`XComRadarArrayActor_1`, at (-816, -336)) leaves the level's list. The base map's tile column under it,
  saved as filled, is rebuilt without it.
- A copy of array 1 is added, numbered 3 (`values: {array: 3}`) at (-1489, -721, -32), turned as array 1 (-16384). It
  carries `Array3Hacked` and `Array3Proximity`, so it calls the deleted array's set (`SpawnArray3Reinforcements`), which
  no other array calls. It stands three tiles from the middle of that set's five points and eight from the deleted
  array's place.
- In the level the clone is named `XComRadarArrayActor_4` (the project calls it `XComRadarArrayActor_3_copy1`). The
  base map's tiles are seeded (46) and rebuilt where it stands.
- Four arrays are left: 2 at (-816, 816), 4 at (1200, 432), 1 at (48, 1680), and the copy as 3 at (-1489, -721). Each set
  is called by one array, so Long War can switch three on.

## What to look at

A hidden run on the LWR v3 lab copy (`--game lab3`), as EXP-123 played: Play in game of the project's covert
extraction, on a test server started with `--dry-play --install <the LWR v3 lab copy>` and the scratch store's
`--projects` and `--builds`. The operative's hack is a click on an array (the game-test skill's method), and
`killaliens 1` brings the late waves (F-338).
1. **The landing.** The squad lands round (1295, -1777) facing north, and no one is at the old place round (1540,
   -1776). The intro's Skyranger comes down off the south edge, round (233, -2990), not on the map.
2. **The operative** starts on the ground at (-528, 912), not on the roof.
3. **The arrays.** Say which three Long War switches on. The copy stands at (-1489, -721), turned as array 1. Nothing
   stands at (-816, -336), and that tile can be walked. Array 4 stands at (1200, 432); nothing stands at (1200, -48).
4. **The hacks.** Hack the copy, if it is on: "Hack in progress", then the result next turn, and the objective counts it.
   The same for array 4 at its new place.
5. **The reinforcements with the triggers cleared** (F-330 in the game). The arrays' sets still come: set 3 at its own
   points in the south-west, once the operative has been near the copy; set 1 at its moved points in the north-east,
   x 1103 to 1775, and none at the old ones; set 4 at its own points.
6. **The evac.** No reminder line, since the clear took the reminder volume. The reinforcements volume's line, if any,
   comes from the turned volume (x 671 to 2496 on the grid, y -2398 to -8). The arrow and the marker show the evac round
   (1295, -1782). The operative leaves the battlefield there, and the soldiers in it end the battle.
7. Anything odd: a crash, an objective missing, a hang.

## Result

**Passed** (5 December 2026, one hidden session on the LWR v3 lab copy, build `URB_Liquor_X126`, saving on, played to
the win; out folder `<lab>\hidden-runs\exp126-b`, shots checked by the coordinator).
1. **The landing: passed.** The squad stood at the moved points round (1295, -1489), the dropship volume at
   (1295, -1824); no one at the old place. A grounded Skyranger shows past the evac's south side: the map's own, moved
   with the landing to (235, -2990). Its mesh is 1,900 units long and reaches the grid's edge by the evac, as the map's
   own does by its evac (its box reaches tile row 2 there, the moved one's row 1): the game's look, not a fault.
2. **The operative: passed,** on the ground at (-528, 912).
3. **The arrays: passed.** Long War switched on array 4 (`XComRadarArrayActor_2`, at its new place (1199, 431)),
   array 1 and the copy (`_4` at (-1489, -721), turned as array 1); array 2 stayed off. The old tiles of array 3 and
   array 4 can be walked. Array 4's mesh at its new place is not clear in the shots.
4. **The hacks: passed.** The copy, hacked on turn 1: "Data Acquired" on turn 2. Array 4, turn 3: "No Data Found".
   Array 1, turn 10: "Data Acquired".
5. **The reinforcements with the triggers cleared: passed** (F-330 in the game). The operative near them fired
   `SpawnArray3`, `SpawnArray1` and `SpawnArray4`; set 4 came at the end of turn 6, set 3 at the end of turn 9 and set 1
   at the end of turn 15 at its moved points in the north-east, none at the old ones (`killaliens 1` on turns 3 and 10
   to make room under the cap, F-338).
6. **The evac: passed.** The marker at (1295, -1782); the operative left the battlefield there; the soldiers went in,
   the extract dialog came up and the mission ended Mission Completed in 16 turns, rated Excellent.
7. `getall TriggerVolume` still lists the reminder volume `TriggerVolume_2` at its old place (1920, -1776). The copy
   took it out of the level's actor list and switched off the touch event that named it, so it is an object loaded
   by that event, not an actor of the level. The build's manifest listed it among the moved actors as well; it now
   leaves out what the clear takes. Voice lines were not checked.
