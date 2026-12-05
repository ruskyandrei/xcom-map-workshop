# EXP-125: a data recovery with everything a project can change in it (the EXALT missions plan, combined run)

Date: 5 December 2026. Status: **played** on the LWR v3 lab copy (passed, but for the order: F-339). Plan:
`private/plans/todo/exalt-missions-plan.md`, section 10. This one session takes in run R2 (EXP-55's moved capture point),
R4's moved level landing (Part B), R5's resized hold area (Part C) and R7's hold area values (Part F).

## What is built (offline)

[exp125_project.py](../../tools/editor/examples/exp125_project.py) makes project `00000000-0000-4000-8000-000000000125`
("EXP-125 data recovery"), built quick as `URB_PoliceS_X125` into the scratch store `<lab>\scratch\exalt-runs` (its
`projects` and `builds`). Its one mission is URB_PoliceStation's data recovery (record 2, streaming
`URB_PoliceStation_CNH`). It compiles with no warning; one note, `mission-evac`. The packages it copies are byte for
byte the LWR v3 lab copy's.

**Hold area 1 moved, then sized.** Hold area 1 is the transmitter's: volume `XComCapturePointVolume_1`, encoder
`XComCapturePointActor_0`, camera point `PointInSpace_4`.
- **Moved** by EXP-55's rule: one tile along x and nine along y, as one group at the same height. The encoder goes from
  (-96, -1536, 80) to (0, -672, 80), and the camera point from (-48, -1584, 160) to (48, -720, 160). The 7 by 6 box
  would stand at x -384 to 288, y -960 to -384: in the police station (`XComBuildingVolume_2`), on its raised floor at 80.
- **Sized** by a stream override's `box` round the encoder at its new place: 9 tiles along x by 4 along y, x -480 to 384,
  y -864 to -480, z 76 to 256. All 36 tiles have floor at 80, none taken by a piece. The level's copy writes the
  volume's location as (-27, -971, 200) and stretches it about 1.29 by 0.67 by 1, unturned.
- **Tiles that tell the two sizes apart:**
  - in the sized box only (eight): x -432 and 336, at y -816, -720, -624 and -528;
  - in the moved 7 by 6 box only (fourteen): y -912 and -432, at x -336 to 240.
- **The encoder's tiles.** The base map's tiles are rebuilt where the encoder stood and seeded (16) and rebuilt where it
  stands.

**The level's own landing moved.** A zone with `mission: URB_PoliceStation_CNH` moves the level's landing from its frame
(`XComLevelActor_5`) at (2352, -44), facing east, to (2351, -1009, 64), still facing east: ten tiles south.
- The script picked the nearest place at least ten tiles off whose soldier points' and evac box's tiles are free floor
  with nothing over them, clear of both hold areas, the arrays and the operative's point.
- The soldier points `XComSpawnPoint_19` to `_24` go to (1967, -817), (1871, -1009), (2159, -817), (2063, -1009),
  (1967, -1201) and (2159, -1201), at 48.
- The evac follows: marker `XComLevelActor_3`, `pisEvac` `PointInSpace_2` and icon `Emitter_3`, from (2352, -48) to
  (2351, -1013).
- The fast-rope intro's copy (`CIN_FastropeIntros_URB_PoliceS_X125`, `SeqAct_SetLocation_18`) flies to (2383, -993)
  instead of (2384, -28): the Build's `levelLandings`.

**The hold areas' values** (the stream copy's `valued`):

| Hold area | Its event | Turns to capture | Order |
| --- | --- | --- | --- |
| 0, `XComCapturePointVolume_0`, the data relay at (-1632, 1632) | DataRelayViolated | 2 (its class's) to **3** | second to **first** |
| 1, `XComCapturePointVolume_1`, the transmitter, moved and sized | TransmitterViolated | 3, kept | first to **second** |

## What to look at

A hidden run on the LWR v3 lab copy (`--game lab3`), as EXP-123 played: Play in game of the project's data recovery, on a
test server started with `--dry-play --install <the LWR v3 lab copy>` and the scratch store's `--projects` and
`--builds`. `killaliens 1` brings the late waves (F-338).
1. **The intro and the landing.** The fast-rope intro flies to the moved landing round (2351, -1009). The squad stands at
   the six moved points; no one is at the old landing round (2000, -50).
(EXALT takes a hold area by standing in it with no XCOM unit there, and a soldier in it blocks the hack: F-334, seen
in EXP-55. `console DropSectoid` inside an area starts a hack; walk units in and out with `goto`, since a teleport does
not change the area's count.)
2. **The order.** The first active area is hold area 0 (outside the station in the north-west), not hold area 1; say
   what the objectives call each.
3. **Three turns.** EXALT takes hold area 0 after three turns of hacking, not two.
4. **Hold area 1 at its new place.** Second, it is in the station round the encoder at (0, -672). Its border is drawn
   at the sized box: 9 tiles along x by 4 along y.
5. **Counted by its sized box.** A Sectoid on a tile of the sized box only (x -432 or 336) starts the hack, and a
   soldier walked onto such a tile blocks it. A unit on a tile of the old 7 by 6 box only (y -912 or -432) counts for
   nothing. This is Part C's question: whether the stretched volume is touched at its new size.
6. **The old room** (-96, -1536) has nothing to capture, and the encoder's old tile can be walked.
7. **The waves** come by turns and after EXALT takes the first area, as the script has them. Say when each came now
   that the order is swapped.
8. **The evac,** if the mission gets there: the arrow and the marker show it round (2351, -1013). Not needed for a
   pass; the run stops at the key points.
9. Anything odd: a crash, an objective missing, a hang.

## Result

**Passed, but for the order** (5 December 2026, one hidden session on the LWR v3 lab copy, build `URB_PoliceS_X125`,
saving on; out folder `<lab>\hidden-runs\exp125-a`, shots checked by the coordinator).
1. **The landing: passed.** The squad stood at the five moved points round (1967, -1009), the dropship volume at
   (2398, -1009). The intro's shots were taken once the battle had begun, so the fast-rope flight was not seen; its copy
   was streamed.
2. **The order: as built.** Hold area 0 (the data relay, outside) was active first and the objectives called it
   "Encoder"; hold area 1 came second, "Transmitter". The objectives name the areas by their order.
3. **Three turns: passed.** EXALT took hold area 0 after three turns of hacking ("Hack Complete" on its third turn).
4. **Hold area 1 at its new place: passed** round the encoder at (0, -672, 80). Its border was not seen: by then the
   mission was on its lost path (point 9).
5. **Counted by its sized box: passed** (Part C's question). With units walked by `goto`: a Sectoid on a tile of the
   old box only and a soldier walked onto a tile of the sized box only, the area uncontested; a Sectoid on a sized-only
   tile and the soldier on an old-only tile, the area in danger; a soldier walked onto a sized-only tile, the area held
   with "Transmitter Hack Blocked" on the HUD. The game counts the stretched volume at its new size (F-334).
6. **The old room: passed.** Nothing to capture there; two of its tiles walked.
7. **The waves.** The set by turns came at the end of turn 2. Set 1 (started by `TransmitterCaptured`, stopped by
   `DataRelayCaptured`) was stopped without coming, the data relay having been taken first.
8. **The evac: passed.** Its point stood at (2351, -1013) with the marker on it.
9. **The order swapped loses the mission.** When EXALT took the area opened first, both "Protect" objectives were
   failed and the objective became "Get to the EVAC zone", the mission's lost path: the script ties its events to each
   area, not to the order (F-339). The editor no longer offers the order; a project that sets it is warned
   (`mission-hold-order`).

No crash, no hang.
