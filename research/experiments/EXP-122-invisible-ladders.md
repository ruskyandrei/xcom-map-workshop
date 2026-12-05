# EXP-122: invisible ladders climbed (the invisible ladder plan, stage L5)

Date: 5 December 2026. Status: **passed**: every one of the eleven invisible ladders took a soldier to its top,
again after a load, and a shot across one was not stopped. The climbs themselves and the lift's beam were not caught
in a picture. Hidden runs by the game-test skill, out folders `<lab>\hidden-runs\exp122-run1` and `-run2`; marked
editor shots `private/shots/EXP-122-street.png` and `EXP-122-wall.png`.

## The question

The Build makes an invisible ladder: a hidden `XComLadder` with its collision off on a box mesh of its height, its
type the climb's animation, its loops from its climb (a storey more where either of the game's lines at the top
meets a parapet), its foot tile queued and its top tile rebuilt first ([hidden_ladders.py](../../tools/bake/hidden_ladders.py)).
Offline the bake's predictor finds both links, no trace meets it, and the parapet lines meet URB_Bar's roof edge
where its own ladder's do. The run asks what only the game shows: that each type climbs, at heights the game's own
ladders have and others, over a parapet, onto invisible floors, off its tile's middle and turned an eighth, down
again, after a load, and with a shot across it.

## The map

[exp122_project.py](../../tools/editor/examples/exp122_project.py) on URB_Bar, built quick and staged in the LWR 2.x
lab copy with `lab_install.py`. On the open street south of the bar (its ground at 0), invisible floors as platforms
with their tops at 1, 2, 3, 5 and 10 storeys; along the bar's west wall (the pavement at 16, the roof at 402 behind
its parapet), where its own `XComLadder_3` climbs, three more ladders. The Build's manifest, read back:

| Ladder | Type | Height | Climb (storeys) | Parapet line (up) | Loops |
| --- | --- | --- | --- | --- | --- |
| L1 | ladder | 192 | 3, onto P3 | nothing | 0 |
| L2 | drain pipe | 384 | 6, onto the roof | the roof edge (`XComFracLevelActor_18`) | 4 |
| L3 | drain pipe | 448 (a storey over the roof) | 6 | the roof edge | 4 |
| L4 | alien lift | 192 | 3, onto P3 | nothing | 0 |
| L5 | alien lift | 384 | 6, onto the roof | the roof edge (a lift takes no parapet get-off) | 3 |
| L6 | ladder | 128 | 2, onto P2 | nothing | 0 |
| L7 | ladder | 300 | 5, onto P5 | nothing | 2 |
| L8 | ladder | 64 | 1, onto P1 | nothing | 0 |
| L9 | ladder | 640 | 10, onto P10 | nothing | 7 |
| L10 | ladder, its place at its foot tile's edge | 192 | 3, onto P3 | nothing | 0 |
| L11 | ladder, turned an eighth | 192 | 3, onto P3 | nothing | 0 |

## The runs (LWR 2.x lab copy)

Two hidden runs of the same build, with `--saving` and the default LWR squad, fog off and the squad invincible. Run 1
ended at its time limit after three ladders, most of it spent finding how to order a move (below); run 2 did the rest.
A soldier was put at a ladder's foot with `TeleportToCursor` and sent to the top tile with `goto`, the cursor's storey
set as high as the platform or roof needed (URB_Bar counts storeys to 3, which picks the roof, P5 and P10 alike).
Where he ended is the game's own readback of his place; "moved N tiles" is the combat log's.

| Ladder | Ordered | Moved | Stands on (x, y, z) | Result |
| --- | --- | --- | --- | --- |
| L1, ladder, 3 storeys | foot to P3 | 2 | 239, -1585, 259 (P3) | passed |
| L2, drain pipe, 6 storeys | foot to the roof | 4 | -1581, 527, 472 (the roof) | passed |
| L3, drain pipe, a storey over the roof | foot to the roof | 4 | -1581, 719, 472 (the roof) | passed |
| L4, alien lift, 3 storeys | foot to P3 | 2 | 143, -1489, 259 (P3) | passed (twice) |
| L5, alien lift, 6 storeys | foot to the roof | 4 | -1583, 145, 472 (the roof) | passed (twice) |
| L6, ladder, 2 storeys | foot to P2 | 1 | 719, -1297, 195 (P2) | passed |
| L7, ladder 300 high | foot to P5 | 3 | 1103, -1585, 387 (P5) | passed |
| L8, ladder, 1 storey | foot to P1, then back | 1, 1 | 719, -1585, 131 (P1); 623, -1585, 67 (the foot) | passed both ways |
| L9, ladder, 10 storeys | foot to P10 | 6 | 1103, -1297, 707 (P10) | passed |
| L10, ladder at its tile's edge | foot to P3 | 2 | 334, -1489, 259 (P3) | passed |
| L11, ladder turned an eighth | foot to P3 (the tile it faces, diagonally) | 2 | 335, -1393, 259 (P3) | passed |

- **Each by its own column.** The three up the bar's wall stand two tiles either side of the bar's own 6-storey
  ladder, `XComLadder_3`. A soldier sent up that ladder from its foot also "moved 4 tiles", so a 6-storey climb
  counts 4, and a way round by it (two tiles along, the climb, two back) would count more: L2, L3 and L5 were each
  climbed where they stand. The counts grow with the climb's height (1 storey 1, 2 storeys 1, 3 storeys 2, 5 storeys
  3, 6 storeys 4, 10 storeys 6).
- **A roof behind a parapet** (L2, and L3 whose top stands a storey over it): both ended on the roof, the soldier
  standing where the bar's own ladder leaves him. The get-off over the parapet was not seen.
- **One storey (L8)**: up onto P1, and down again to its foot. The way down was not seen, and from P1 a drop reads
  the same.
- **Down**: from P10 back to the ground beside L9's foot, "moved 6 tiles", the count of the climb up. That tells no
  ladder from a drop either: the game's drop search reaches 10 storeys, and P10 is 10 up.
- **A shot across a column**: a soldier on the street shot a Sectoid on P3 along a line through L1's column: 84% to
  hit, its cover 0, "Hit + Crit", 15 damage. Nothing of the ladder stood in the way.
- **Save and load**: quicksaved on turn 2, loaded, and a soldier climbed L1 to P3 again.
- **The lift's beam**: not seen. Each ride was over before the first picture (below), on L4 twice and on L5.
- **Not done**: the run in the LWR v3 lab copy (decision D8; left out for time), what an alien does at one, the
  cover shields on a foot tile.

### How to order a move, learnt here

- `aim` puts the camera back when it ends: a right-click sent in its own `send` after it landed on another tile, and
  four soldiers in run 1 went 15 to 18 tiles the wrong way, waking a pod. A move goes by `goto`, or by the click
  inside `aim`'s own steps.
- A slomo sent in the same moment as the click loses the click; set before it, the click goes through. At any slomo
  tried (0.05 to 0.25) each move was over before the first picture after it, as the game-test skill says of moves.
- A soldier teleported while he is the active one has no path until Tab goes round to him again; one left on a
  ladder's top tile blocks the next climb there.

These are in the game-test skill now.

## What came of it

- [F-326](../findings-register.md): the invisible ladder, a hidden `XComLadder` from a recipe, climbs as the game's
  own in each of its three animations, onto the editor's invisible floors and onto a roof behind a parapet, at 1 to
  10 storeys, off its tile's middle and turned an eighth, after a load, and stops no shot.
- [F-327](../findings-register.md): the one-storey climb, which would have read its foot as its top, climbed up.
- For a roof behind a parapet, L2 and L3 (built with the parapet's storey in their count) ended on the roof. That
  does not show the count right: the game sets the soldier at the link's end whatever the count, and the get-off was
  not seen. The count rests on the exe's read and the census (F-325).
- Left to see by eye: the climbs' animations, the parapet get-off and the lift's beam.
