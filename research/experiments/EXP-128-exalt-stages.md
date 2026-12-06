# EXP-128: an added EXALT mission's own parts and reinforcement points (the EXALT stages plan)

Date: 5 December 2026. Status: **played** on the LWR v3 lab copy: the covert extraction passed; the data recovery passed
but for its second stage, which never came, nor does it on the stock level: the level's script starts it only on a
capture before turn 4 (F-341). Plan:
`private/plans/todo/exalt-stages-plan.md`, section 5, one session per added kind.

## What is built (offline)

[exp128_project.py](../../tools/editor/examples/exp128_project.py) makes project
`00000000-0000-4000-8000-000000000128` ("EXP-128 EXALT stages"), built quick as `Whiteout_X128` into the scratch
store `<lab>\scratch\exalt-runs`.

**The map** is EXP-127's: a generated snow office park on a cleared URB_OfficePaper, copied under a new id. Its
missions:
- its abduction (record 0);
- `{kind: CaptureAndHold}` from `URB_PoliceStation_CNH`;
- `{kind: CovertOpsExtraction}` from `URB_ResearchOutpost_CovExt`.

Its own 234 warnings stay; the run adds none. The map, Police Station and Research Outpost were exported at 56, for
the waves' units.

**What is placed.** Only the parts the EXALT view's list asks for are placed, each as its place mode places it, and
nothing else of the donors. Each donor's landing gets a zone with `mission` at the map's landing place, (1679, -1969,
64), facing east.

| Mission | Part | Place | Notes |
| --- | --- | --- | --- |
| Data recovery | hold area 1 (`XComCapturePointVolume_1`, opens first) | box x -481 to 191, y -1297 to -721, z 16 to 272 | 7 by 6 tiles, its donor's size, 256 up; all 49 tiles floored |
| | its encoder (`XComCapturePointActor_0`) | (-97, -1009, 20) | moved with the box |
| | hold area 2 (`XComCapturePointVolume_0`) | box x -337 to 47, y -433 to 143, z 16 to 272 | 4 by 6 tiles; all 25 floored |
| | its actor (`XComCapturePointActor_1`) | (-241, -241, 16) | |
| | the operative's start (`XComSpawnPoint_6`) | (-145, -433, 33) | |
| | stage 1, "while EXALT hacks hold area 1" | (143, -145), (-145, 143) | two added points |
| | stage 2, "after EXALT takes hold area 1" | (-433, -145) | one added point |
| Covert extraction | the operative's start (`XComSpawnPoint_0`) | (-145, -145, 55) | |
| | array 1, array 2, array 4 (added copies of `XComRadarArrayActor_0`) | (-433, -145), (431, -145), (143, 431) | numbered by their values |
| | Wave 1 (set 5, array 4's) | (143, -145), (47, -433) | two added points |
| | Wave 2 to Wave 5 (sets 4, 3, 2, 1) | (-145, 47), (-145, -337), (-49, -145), (-241, -145) | one added point each |

**The compile** has no error and adds no warning. Its notes:
- `mission-exalt-unplaced` for each kind: 28 of Police Station's arrays and points, and 23 of Research Outpost's, are
  taken out of their copies;
- `mission-evac` for each kind;
- `mission-donor-landing` (15 actors);
- `mission-donor-points` for Research Outpost's pod, which Long War places itself.

**The build** passed. The point lists it wrote (the stream copies' reports, the clones' names in the built levels):

| Level | Set | Points | Each wave's groups |
| --- | --- | --- | --- |
| Police Station | 1 | `_76`, `_77` | 3 waves of 1 group, each given both |
| | 2 | `_78` | 2 waves of 3 groups: the first given it, the other two none |
| Research Outpost | 1 to 4 | `_37`, `_38`, `_36`, `_41` | each wave's 1 group given its set's point |
| | 5 | `_39`, `_40` | 1 wave of 1 group given both |

Police Station's sets have 3 to 4 units a wave in the first stage and 1 to 2 a group in the second; Research Outpost's
have 2 or 3 units. So a wave should bring at most as many units as its group has points: 2 in stage 1, 1 in stage 2,
and 2 in Wave 1.

## What to look at

A hidden run per kind on the LWR v3 lab copy (`--game lab3`), staged by Play in game on a test server with
`--dry-play --install <the lab copy>` and the scratch store's `--projects` and `--builds`.

Data recovery:
1. The start: the battle loads and the intro ends.
2. The parts stand where the table says, and only the clones are reinforcement points.
3. Stage 1's waves (turns 2, 4 and 6): new units land only on its two points, at most two a wave.
4. Hold area 1 at its default size: a Sectoid in it with no soldier there takes it, and the objective moves on.
5. Stage 2's waves: one unit a wave, on its one point.

Covert extraction:
1. The start, and the three added arrays where the table says; which ones Long War switches on.
2. The operative at its placed start.
3. One switched-on added array hacked.
4. Wave 1 at the end of turn 6 on Classic (difficulty 1): its two units on its two points, nowhere else new.
5. If cheap, Wave 2 at the end of turn 9: one unit at (-145, 47).

## Result

Two hidden sessions on the LWR v3 lab copy, out folders `<lab>\hidden-runs\exp128-dr` and `exp128-ce`, staged by Play
in game on a test server (dry play, the scratch store), each with saving on. The game says **Classic** in both runs:
difficulty 1, which LWR v3 calls Classic (its difficulties are Easy, Classic, Brutal, Impossible and Pain). EXP-126's
log says Classic too, so its turns were Classic's, not Normal's. The coordinator read both reports against their logs.

Data recovery (added):
1. **The start: passed.** Turn 1 with "Encoder Secure 3" and "Transmitter Location Secure 2".
2. **The parts: passed.**
   - The capture actors stand at (-97, -1009, 20) and (-241, -241, 16), and the operative at (-145, -433).
   - The level's alien points are only the three clones, `_76`, `_77` and `_78`, at their places; the rest are the base
     map's own.
   - Hold area 1's marker stands over a box truck of the map, and the encoder itself is not seen in the shot.
3. **Stage 1's waves: passed.** They came at the ends of turns 2, 4 and 6, two units each (`LWREXALT: XGUnit_20/21`,
   `22/23`, `24/25 arrives`), standing exactly on (143, -145) and (-145, 143). Nothing new came anywhere else.
4. **Hold area 1 at its default size: passed.** Long War's own hacker (a starting pod's unit, `LWRHACK hacker`) walked
   into the box and stood at (-146, -1201) with no soldier inside. The count went 3, 2, 1, then "Hack Complete" in
   EXALT's turn 8, "Encoder Lost" and "Protect the backup capture area".
5. **Stage 2's waves: failed: none came.**
   - In EXALT's turns 9 to 13 nothing came, with `killaliens 1` leaving one EXALT unit alive.
   - Long War's own line read `LWRMISSION ... waves=3/5 owed=0 ... kismetAllWaves=1` every turn from turn 5 on (it read
     `waves=0/5 owed=3` at the start: the level's five waves, three of them owed), and the log has only three SpawnWave
     traces.
   - The point `_78` stands in the level.
   - Offline, the copy keeps the script chain of TransmitterCaptured whole: the two events it starts from
     (`TransmitterCaptured`, `TransmitterDestroyed`) stay on; the clear of the triggers switched off only the level's
     speaking events (the waves' "spawned" lines, the violations, the one-turn-left lines, the arrays' lines).
   - No earlier run reached this: EXP-125 took the lost path, and EXP-127 stopped at turn 6.
   - **The stock level does the same** (out folder `<lab>\hidden-runs\stock-dr`). Police Station's own data recovery,
     unedited but for one prop moved a tile at the far side of the map, was played at Classic:
     - stage 1 came on turns 2, 4 and 6 (3, 4 and 3 units);
     - Long War's hacker took hold area 1 in EXALT's turn 7;
     - no wave came in turns 7 to 12, and the log has only stage 1's ten SpawnWave traces, with Long War's line at
       `waves=3/5 owed=0 ... kismetAllWaves=1`;
     - the last EXALT unit took hold area 2 in turn 11.

     So the build is not at fault. The level's own script starts the second stage only if EXALT takes hold area 1
     before the first stage's turn-4 wave lands: that wave's group sends AllWavesSpawned, which closes the gate
     (F-341, read by the branch's Codex review).

Covert extraction (added):
1. **The start and the arrays: passed.** Only the three clones are arrays: `_4` at (-433, -145) array 1, `_5` at
   (431, -145) array 2, `_6` at (143, 431) array 4. Long War switched all three on: "Data Required (2 from 3 Arrays)".
   Their meshes are not clear in the shots.
2. **The operative: passed,** at (-145, -145).
3. **An array hacked: passed.** Array 1: "Hack in progress", then "Array Hacked: Data Acquired" at turn 2.
4. **Wave 1: passed.** Nothing at the end of turn 5. At the end of turn 6 two units landed exactly on its two points,
   (47, -433) and (143, -145), and nothing else new. The log says "Set Activated: 4", "CurrTurn: 6", "Difficulty: 1".
5. **Wave 2: passed.** At the end of turn 9, one unit at (-145, 47), its one point; Wave 1's set came again at the same
   time on its two points (a set comes again every third turn: F-340).

Seen besides: an EXALT shot killed the data recovery's operative in EXALT's turn 4, and the mission went on. No crash,
no hang, no unit in a wall, and no new unit anywhere but the project's points.

What this changed: the EXALT list said its covert turns were Normal's; they are difficulty 1's, which LWR v3 calls
Classic, so the list now says "on Classic" (F-340 corrected).
