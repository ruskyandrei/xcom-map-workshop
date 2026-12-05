# EXP-55: a data recovery with a capture point moved

Date: 15 November 2026; brought up to date 5 December 2026 for a hidden run (the EXALT missions plan,
`private/plans/todo/exalt-missions-plan.md`, run R2). Status: **prepared for a hidden run**. The first status (can't
be played under LWR; played by hand with `--try-mission-lines`) is out of date: plays of EXALT kinds have saving on
since EXP-57, which takes them past Long War's start-up reload, and Long War v3 took that reload out (F-247). Plan:
mission-types-plan.md, Part E and section 6 (and the risk under section 7: Part E moves objects the Kismet names).
Finding: F-108 (fixed on the way).

## What it checks

A mission's own objects stream with its record, and Part E lets a project move them: the Build writes a copy of the
stream with the moved actors set in place (`stream_copy.py --moves`). The moved objects keep their names, so the
Kismet's references to them hold. But a script can also hold a place (a vector, a matinee), so this run plays a
mission with objectives and waves:
- does the capture point work at its new place: soldiers in its volume capture it;
- do the waves still come;
- is nothing left at the old place.

The plan has the point moved into a new building. This run moves it within the police station instead, into
another room on the same floor; a building added round it would be a second run.

## What is built (offline)

The project **EXP-55 moved capture point** is built by
`python -B tools/editor/examples/exp55_project.py <scratch folder> --store [--projects <folder> --builds <folder>]`
(the editor's own store, or a scratch store a test server is started with). It is a quick build, about 10 seconds,
giving `URB_PoliceS_X55`, the project's last build in that builds folder. Since 5 December 2026 the script writes the
project at today's schema (15): the store refuses to save the schema 1 it wrote on 15 November.

- **Police Station's data recovery** (its third record, `eMission_CaptureAndHold`, streaming
  `URB_PoliceStation_CNH`) is the project's only mission. The variant's one record streams the variant's own copy of
  that stream.
- **Capture point 1 moved**: its group, the capture volume `XComCapturePointVolume_1` (7 by 6 tiles) and the encoder
  it captures (`XComCapturePointActor_0`), moved together by one tile along x and nine along y, at the same height:
  - the encoder from (-96, -1536, 80) to (0, -672, 80), keeping the quarter turn its archetype gives it;
  - the volume's box from x -480 to 192, y -1824 to -1248 to x -384 to 288, y -960 to -384.
  - The place is the nearest at least six tiles away, clear of the old place and of capture point 0, inside the
    police station (`XComBuildingVolume_2`), with floor at the encoder's floor height (80) under every tile of the
    volume. The old place was a room at a corner of the station; the new box takes in an office and the end of the
    room beside it (an inner wall crosses it).
- **The stream copy** `URB_PoliceStation_CNH_URB_PoliceS_X55`: the two actors moved, nothing taken out, the same 57
  actors listed.
- **The base map's tiles**: rebuilt under the encoder's old place and seeded and rebuilt under its new one (the
  encoder's mesh collides).
- **Unchanged**: capture point 0 (the transmitter, at (-1632, 1632) outside the station), the operative's spawn point, the
  rebuild volume the stream has at the old place, the waves' system, the landing.

Picture `EXP-55-moved.png` (not in the repository): the moved capture point.

Picture `EXP-55-overview.png` (not in the repository): overview.

## What to look at

A hidden run (the game-test skill) on the LWR 2.x lab copy: Play in game of the project's data recovery on a test
server started with `--dry-play --install <the lab copy>` and the scratch store's `--projects` and `--builds`, then
the staged commands file with saving on and the default squad (a soldier first).
1. **The encoder** stands in the office past the room it was in, on the floor, turned as before.
2. **The capture**: soldiers in its volume's box capture it (the objective's counter moves); out of it, they don't.
3. **The waves**: EXALT drops in as the mission goes on (by turns; after the transmitter is captured).
4. **The old room**: nothing to capture there, and no blocked tile where the encoder stood.
5. **Capture point 0** (the transmitter) works as before.
6. Anything odd: a crash on loading, the objective missing, a hang.

Not looked at in this run:
- plain Enemy Within (no squad is set for it yet);
- baked lighting (quick build);
- the rebuild volume left at the old place (it rebuilds tiles where nothing now stands, which should do no harm).

## Result

Not run yet. Folded into [EXP-125](EXP-125-data-recovery-combined.md) (5 December 2026): its one session on the LWR v3
lab copy moves capture point 1 by this run's rule, then sizes its volume, among the data recovery's other edits.
