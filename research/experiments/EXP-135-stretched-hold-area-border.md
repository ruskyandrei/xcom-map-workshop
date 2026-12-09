# EXP-135: a stretched hold area's border and count, with the stretch on its brush component (F-365)

Date: 9 December 2026. Status: **played**, passed (one hidden session on the LWR v3 lab copy).

## Why

A tester's data recovery on an imported map (two of Police Station's hold areas resized, one to 8 by 21 tiles, the
other to 14 by 4) drew borders in the game far larger than the editor's boxes and off them. The game draws a hold
area's border with a particle component of the volume (`XComCapturePointVolume.InitVisualizationComponent`), sized
and placed in world units from `BrushComponent.Bounds`. The Build stretched the volume by its actor's DrawScale3D, which
that component inherits, so the border took the stretch twice, about the actor's place (F-365). On the tester's boxes
the first area's border would run along y from -1936 to 5008 for a box from -1152 to 864.

The Build now puts the stretch on the volume's brush component (its `Scale3D`), the actor unscaled as the game's own
hold areas are. What is new, and so what this run checks: that the game takes a brush component's scale for the
border's bounds **and** for touching (the count), as it took the actor's (EXP-125 point 5).

## What is built (offline)

[exp135_project.py](../../tools/editor/examples/exp135_project.py) makes project
`00000000-0000-4000-8000-000000000135` ("EXP-135 stretched hold area"), built quick as `URB_PoliceS_X135` into the
scratch store `<lab>\scratch\exalt-runs` (its `projects` and `builds`). Its one mission is URB_PoliceStation's data
recovery (record 2, streaming `URB_PoliceStation_CNH`); it compiles with no warning. The packages it copies are byte for
byte the LWR v3 lab copy's.

**Hold area 1 stretched in place** (`XComCapturePointVolume_1`, the transmitter's, first in the order, round the encoder
`XComCapturePointActor_0` at (-96, -1536, 80) on the station's raised floor at 80): from 7 by 6 tiles (x -480 to 192,
y -1824 to -1248) to 9 by 4 (x -192 to 672, y -1536 to -1152, z 76 to 256). Its group stays where it is. The level's
copy writes the actor unscaled at (260.6, -1642.7, 200) and its brush component's Scale3D (1.2857, 0.6667, 1); read
back, the box is the project's, and the border the game's code works out from it is the box less 16:
**x -176 to 656, y -1520 to -1168**. Built the old way, the border would have run at x -301 to 769, y -1561 to -1326.

Tiles that tell the boxes apart (centres, floor at 80):
- in the new box only (24): y -1200 at x -144 to 624; x 240 to 624 at y -1488 to -1200;
- in the old box only (30): x -432 to -240 at y -1776 to -1296; x -144 to 144 at y -1776 to -1584.

## What to look at

A hidden run on the LWR v3 lab copy (`--game lab3`): Play in game of the project on a test server started with
`--dry-play --install <the LWR v3 lab copy>` and the scratch store's `--projects` and `--builds`, then
`hidden_game.py --play-file`. The capture state reads back as `getall XComCapturePointVolume m_eCaptureState`:
0 uncontested (no alien in it), 1 held (aliens and XCOM in it), 2 in danger (aliens and no XCOM).
1. **The border** of hold area 1 (active first) runs on the new box less 16, 9 tiles along x by 4 along y, not on the
   old 7 by 6 box and not at the old way's x -301 to 769, y -1561 to -1326.
2. **Counted by the new box.** An alien standing on a new-only tile puts the area in danger; a soldier walked onto a
   new-only tile then holds it. An alien standing on an old-only tile alone leaves it uncontested.
3. Anything odd: a crash, the area missing, the objective wrong.

## Result

**Passed** (9 December 2026, one hidden session on the LWR v3 lab copy, build `URB_PoliceS_X135`; out folder
`<lab>\hidden-runs\exp135-a`, shots checked by the coordinator).
1. **The border: passed.** At turn 1 hold area 1's border was one long rectangle round the encoder, which stood just
   inside a corner of it. With the camera put on a point by `ViewLocation` (the point at the screen's middle), the
   border's corners stood at the middle for the box less 16, (656, -1168) and (-176, -1520), and none was near the old
   way's corner (769, -1326), which fell on the pavement outside the station; the old-only tile (-336, -1680) lay
   outside the border.
2. **Counted by the new box: passed.** A Sectoid dropped on a new-only tile (559, -1297), no XCOM unit in the area:
   at the aliens' turn the state read 2 (in danger), the border red, the HUD "Hack in progress". A soldier walked
   by `goto` onto the new-only tile (623, -1489): the state read 1 (held), the border yellow, "ENCODER Hack Blocked".
3. **An old-only tile does not count: passed.** A Sectoid dropped at (-305, -1681), in the old box only: the state
   stayed 0 (uncontested) across the turn change while it stood there.
4. Nothing odd: no crash; the objectives as a data recovery's; the border's colours follow the state as the game's own
   areas' do.
