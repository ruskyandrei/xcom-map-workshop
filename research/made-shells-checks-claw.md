# The shape checks on the two Claw prefabs (made-shells stage S2)

Date: **4 December 2026**. Status: **run offline on quick prefab test builds; nothing checked in the game**. Plan:
made-shells plan, stage S2 (run the checks on the two Claw prefabs as they are; the report should list what was
seen by eye, and more). Tools: [`check.py`](../tools/shapes/check.py), [`play_checks.py`](../tools/shapes/play_checks.py),
[`sheets.py`](../tools/shapes/sheets.py).

## How they were run

Both prefabs as saved ("Small UFO Claw", the gate version, and "Small UFO Claw Bow"), each built as a quick prefab
test on a test server with scratch folders (about fifteen seconds a build), then
`check.py <builds>\.prefab-tests\<test> <prefab>.json --shots <shots folder>` (about twenty-five seconds a prefab).
The pictures, one a finding and a sheet a list, and each report's table are kept with the private shots, not here.
P7 was run on the Bow (`check.py turns`): four more builds, at the four quarter turns.

## Counts

| Check | Bow: must be none | Bow: to judge | Gate: must be none | Gate: to judge |
|---|---|---|---|---|
| G1 leaks | 4 | 6 | 0 | 0 |
| G2 seen backs | 11 | 1 | 2 | 0 |
| G3 open edges | 0 | 20 | 0 | 11 |
| G4 seams | | 160 (of 323 measured) | | 102 (of 242) |
| G5 through walls | 1 | 18 | 0 | 16 |
| G6 flicker | 33 | | 22 | |
| G7 facets | | 78 | | 58 |
| G8 bad triangles | 6 | 20 | 5 | 18 |
| P1 floors | 1 | 2 | 1 | 0 |
| P2 cover | | 14 | | 10 |
| P4 collision | | 22 | | 20 |
| P5 floor lists | 0 | 9 | 0 | 9 |
| **All** | **56** | **350** | **30** | **244** |

The Bow: 96 drawn pieces of its own (18 made), 42,528 triangles, 284 seeds in five rooms. The gate: 74 pieces (16
made), 36,029 triangles, 222 seeds in five rooms. G1 sampled 2,000 directions a seed: on the Bow any hole wider than
113 anywhere on the hull would have been met, and wider than 24 on the nearest nine tenths of it; on the gate 63 and
24.

## What was seen by eye, and what the checks say about it

- **The flat plates standing in for the bow's roof.** G2 finds all six of the abductor's deck plates seen from
  inside by their backs (two to five thousand rays each): they are one-sided, facing up, so from under them the game
  draws nothing, and the bow's roof is see-through from inside. G6 adds that they lie over one another in pairs,
  most of a plate each (32,761 square units twice), and in one plane with the made walls' tops where they rest on
  them; G3 lists their open edges as seen. New beyond the eye: the backs and the overlaps.
- **The blisters are open shells that the scout's dome closes.** G1 finds the two holes this leaves: between each
  blister's rim and the plates over it, a gap about 165 across with sky through it from inside (the pieces round
  each: the blister and its plate). The battle camera sees floor tiles behind the field with the roof on (three
  tiles in two groups, must be none), and two tiles at the field, at three of its turns each, from a point off their
  middles only (to judge).
- **The blisters' outer ends run into the arms' court walls.** G4 lists those three seams: the blister entering a
  made wall 14 to 16 units at 45 degrees.
- **Each blister's tip coming through the arm's wall into the hall, under a pilaster.** Not found, rightly: the
  pilaster hides it, and the checks report only what shows.
- **The roof's two inside corners, where two edges' hatches cross in the valley.** G6 finds both, on each prefab:
  two roof edges in one plane over one another (345 square units a corner), and G4 the edges entering each other.
- **Cover: the court tiles before the blisters read none, the field gives none.** P2 still finds two tile sides
  beside the bow's inner blister lining that read no cover, and fourteen beside the field (as the game has it).
- **No roof drawn in the hidden run's shots, the cursor resting at z 356.** P5 finds the roof pieces on the top
  floor's list alone (no roof on two lists), so the cutaway is not the cause. P1 finds why the cursor rests up
  there: the roof tops are floor tiles (326 on the Bow, 252 on the gate), reached by no soldier but by an alien
  that jumps (a JumpUp link from a ground tile beside the hull).

## Found and not seen by eye

- **The navigation consoles.** G2: their backs are seen from inside the nav pods on both prefabs (a one-sided shell
  open where its own map stands it against a wall); G3 to judge: 37 and 38 runs of open edges each; G5 to judge:
  they stand 29 into the pods' tiles.
- **The bow's floor and shells below it.** G2: the scout's exterior floor (`SSExtFloor`) shows its back to the
  battle camera at the bow's front under the floor's level, and so do the blister shells at their feet (a few
  dozen pixels in all); G3: the floor's rim, 1,780 long, open and seen.
- **Made walls at corners.** G6: where two made walls meet, one's end lies flush in the other's face, the two in one
  plane (3,740 square units at each of four outer corners on each prefab), and their tops and feet overlap there;
  made walls and door frames lie in one plane by the doors (1,720 a door). G8: two to six slivers in several made
  walls (corners under half a degree).
- **The gate's two three-wide door frames** overlap each other in one plane where they meet (3,867 square units).
- **The power core** is on both floors' lists (P5, to judge: it spans the storeys).
- **Roof collision.** P4 to judge: about half the rays from inside meet no collision behind the abductor roof edges'
  drawn faces.
- **One must-be-none that is not a fault:** G5 on the Bow names the scout's inner wall (`SScoutWall_Crnr`) 96 into
  the room the bow and the core room make together: its portal's frame and sill stand in the opening the two join
  through, so the check takes it for a piece through a wall (a known limit of reading rooms as tiles).

## Four turns (P7, the Bow)

The four builds differ: the battle camera's leaks (6, 4, 13 and 4 groups), the seen backs (12, 11, 11, 11), the
floor tiles in the building (612, 620, 620, 612) and those reached (286, 294, 294, 286), one tile not reached at
the second turn, the cover counts and the pairs across the hull. Part of this is the sampling (the leak rays'
directions and the battle camera's eight turns stay put while the building turns), part the game's tiles read on a
turned building; to judge, and the first thing to look at in the game if the Bow is placed turned.

## Limits of this run

- Offline only: what the game draws, lights and lets a soldier do was not looked at.
- The pictures are drawn by rays with the materials' sides, not their textures; a finding's picture is aimed from
  where it was seen.
- G4 and G7 list many things worth only a look (160 and 78 on the Bow); the counts are kept so a change shows.
