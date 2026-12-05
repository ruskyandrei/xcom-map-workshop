# EXP-127: data recovery and covert extraction added to a generated map (the EXALT missions plan, combined run)

Date: 5 December 2026. Status: **played** to the key points on the LWR v3 lab copy (passed). Plan:
`private/plans/todo/exalt-missions-plan.md`, section 10, run R6 (Part E), in one session that plays each added kind to
its key points, not to the win.

## What is built (offline)

[exp127_project.py](../../tools/editor/examples/exp127_project.py) makes project `00000000-0000-4000-8000-000000000127`
("EXP-127 EXALT kinds added"), built quick as `Whiteout_X127` into the scratch store `<lab>\scratch\exalt-runs`.

**The map.** The project copies one of the editor's generated maps: a snow office park on a cleared URB_OfficePaper,
with 1,258 added pieces and five landing zones. The copy has a new id and output names in the scratch store; the
user's project is only read.
- URB_OfficePaper's one record is an abduction, so the map has neither kind.
- This is not the large generated snow map of T-53.
- The copy's own 234 warnings stay as they are (made walls' windows and doorways, pieces off the grid); the run adds
  none.
- The map was exported at 54 with this branch's exporter, so that `donors` holds both EXALT kinds. An export 54 made
  before Part E has only the bomb's donor.

**The missions.** The abduction (record 0), `{kind: CaptureAndHold}` and `{kind: CovertOpsExtraction}`: three records in
the build.
- The data recovery streams the drop-ship intro's copy and `URB_PoliceStation_CNH_Whiteout_X127`; its display name ends
  "Data recovery".
- The covert extraction streams the same intro and `URB_ResearchOutpost_CovExt_Whiteout_X127`; its name ends "Covert
  extraction".
- No record streams a patch level: the copy clears them.

**How the donors are placed** (the script's own records: stream overrides of the donor levels' objects, and zones):
- **The landings.** Each donor's landing gets a zone with `mission: <donor level>` where the map's own landing stands:
  start-1's place, (1679, -1969, 64), facing east. The two kinds never stream together, so both landings share the
  place, and both pass the compiler's landing checks.
  - The Build tags the map's own landing and its grounded Skyranger `deleteme` (15 actors). Each EXALT level removes
    them as it loads, so the donor's landing is the one that plays.
  - Each evac follows its donor's landing and stands on it: the marker at (1680, -1970), with its point and icon.
  - The covert extraction's evac-sized trigger volume is now about x 1534 to 1823, y -2209 to -1729. Its
    reinforcements volume is about x -481 to 1823, y -4229 to 960 (part of it off the grid).
- **The rest.** Each donor's layout is moved as one onto the middle of the grid. Then each object goes to the nearest
  free floor tile on the map's ground level, three tiles clear of the landing, each on a tile of its own:
  - a hold area as a group (volume, captured actor, camera point by one offset; the actor on a free block of three by
    three tiles; at least half the volume's tiles floored);
  - an array on a free block of three by three tiles with nothing over it, five tiles from the others;
  - the operative's point, every reinforcement point (24 and 19) and the donor's two pods.
  Each keeps its turn and its height over its floor on the donor's map, held within the two levels the compiler finds
  its floor in.
- **The donors' rebuild volumes** are out of their copies: two in `URB_PoliceStation_CNH`, one in
  `URB_ResearchOutpost_CovExt` (E3).
- **The clear of the triggers** (the copy's own) takes what only speaks in each donor level. In the covert level that
  is its reminder volume (`TriggerVolume_1`), with three events, the arrays' listeners kept (F-330).

Where the objectives stand (tiles from the landing at (1679, -1969)):

| Mission | Object | Place | Tiles |
| --- | --- | --- | --- |
| Data recovery | hold area 1 (transmitter, first): encoder | (-337, -1681) | 21 |
| | hold area 1's volume | 42 tiles, 35 with floor | |
| | hold area 0 (data relay, second): captured actor | (-1969, 1487) | 52 |
| | hold area 0's volume | 30 tiles, all with floor | |
| | arrays (jammers) | (-1585, -2449), (623, -1201), (911, 1199), (-913, -145) | 14 to 34 |
| | operative's point | (431, -1969) | 13 |
| Covert extraction | array 2 (`XComRadarArrayActor_0`) | (47, -1393) | 18 |
| | array 4 (`_1`) | (-433, -145) | 29 |
| | array 1 (`_2`) | (-2161, -1105) | 41 |
| | array 3 (`_3`) | (1199, -337) | 18 |
| | operative's point | (-1873, 143) | 43 |

**The compile** has no warning of its own: no `mission-donor-place`, and no `mission-donor-points` note. Notes:
`mission-evac` for each kind, `mission-donor-landing` (15 actors), and `talk-cleared` and `talk-left` for each donor.

**The build** took 77 seconds. The base map's tiles are seeded and rebuilt where each hold area's actor and each array
stands. The native edit's `retagged` lists the 15 actors. The drop-ship intro's flight place is not moved: the map's
landing stands where it was, and the donors' landings stand there too.

## What to look at

A hidden run on the LWR v3 lab copy (`--game lab3`): Play in game of each added mission in turn, on a test server
started with `--dry-play --install <the LWR v3 lab copy>` and the scratch store's `--projects` and `--builds`. Pick Data
recovery or Covert extraction in the header before Play in game. Each is played to its key points only, not to the win.
The operative's hack is a click on an array (the game-test skill's method).

For each added kind:
1. **The start.** The battle loads and the intro ends (T-53 not met).
2. **The intro.** The drop-ship intro flies to the map's landing place.
3. **The landing.** The squad lands at the donor's landing there. No grounded Skyranger, and no second set of soldier
   points from the map's own landing.
4. **The objectives** stand where the table says, on floor, and the objective markers point at them.

Data recovery:
5. **The first hold area works** at its new place round (-337, -1681): a Sectoid dropped in it with no soldier there
   hacks it turn by turn until EXALT takes it, and the objective moves on to the second (EXALT takes a hold area, a
   soldier in it blocks: F-334).

Covert extraction:
6. **An array hacked** at its new place (one Long War switched on): "Hack in progress", then the result next turn.
7. **The operative out at the evac:** once free to go, the arrow and the marker show the evac at the landing round
   (1680, -1970), and the operative leaves the battlefield there.

Both:
8. **EXALT's units** keep near the objectives' new places (A-R7: Long War's AI keeps them within 12 tiles of the active
   hold area or the switched-on arrays): say what they do.
9. Anything odd: a crash, an objective missing, a hang, a pod or a point in a wall.

## Result

**Passed** (5 December 2026, one hidden session per mission on the LWR v3 lab copy, build `Whiteout_X127`, saving on;
out folders `<lab>\hidden-runs\exp127-c-dr` and `exp127-c-ce`, shots checked by the coordinator). Played to the key
points, not to the win.

Data recovery (added):
1. **The start: passed.** The intro ended at 17 seconds (T-53 not met).
2. **The intro** plays (inside the drop ship); where it lands was not judged.
3. **The landing: passed.** The squad stood at the donor's points round (1295, -1969), the dropship volume at
   (1726, -1969). A grounded Skyranger stands beside the landing: the drop-ship intro's own, which stays where its
   flight ends (F-287), at the map's landing 1, where the donor's landing was put. The map's own soldier points were
   gone (point 3 of the covert extraction).
4. **The objectives: passed.** The encoder at (-337, -1681), the data relay's actor at (-1969, 1487), the four arrays
   and the operative where the table has them; the encoder's border drawn in its office.
5. **The first hold area: passed.** Two Sectoids standing in it at (-337, -1873) and (-241, -1873): in danger, the
   hack to 3 and "Hack Complete"; on turn 6 "Encoder Lost", the objective "Protect the backup capture area" and
   "Transmitter Secure". (A first Sectoid made one turn of progress, then walked out.)
8. **EXALT's units** stayed by the switched-on arrays, some 20 tiles from hold area 1; reinforcements came in the
   west round (-1495, -145).

Covert extraction (added):
1. **The start: passed** (21 seconds).
2. **The intro** plays; where it lands was not judged.
3. **The landing: passed.** The squad at the donor's points as above; the level holds only the donor's soldier points
   (`XComSpawnPoint_1` to `_6`), none from the map's landing, which the Build tagged `deleteme`. The same grounded
   Skyranger, the intro's, beside it.
4. **The objectives: passed.** The arrays where the table has them, Long War switching on `_0`, `_1` and `_3`; the
   operative (`XGUnit_19`) at (-1873, 143); "Data Required (2 from 3 Arrays)".
6. **The arrays hacked: passed.** `_1` on turn 1, "Data Acquired" on turn 2; `_0` on turn 3, "No Data Found"; `_3` on
   turn 5, "Data Acquired" on turn 6.
7. **The operative out at the evac: passed.** On turn 6 "Escort the operative to the EVAC zone", the marker by the
   landing and the evac point at (1679, -1969); the operative there left the battlefield, the escort objective was
   ticked and "Get to the EVAC zone" followed.
8. **EXALT's units** started at the map's own alien points, not the donor's. Long War's array leash held them (11
   lines "21 tiles from a radar array - dashes back"): by turn 7, 10 of 12 were within about 10 tiles of a switched-on
   array, two at 17 and 20. Set 4 was started on turn 6; nothing had come by turn 7 (the script's turns, F-338).
9. On turn 1 a pod reveal held the game 75 seconds (Long War's reveal) before it went on by itself; the array
   proximity events log the game's harmless "failed to find target event". No crash.

The checklist's "no grounded Skyranger" (point 3) was wrong: the added kinds stream the map's drop-ship intro, whose
Skyranger stays where it lands. With the donor's landing put by the map's landing, it stands where a Skyranger stands
on the map as it is.
