# EXP-180 · Sight across and along the Wildfire cargo roof

19 December 2026 · Workshop 0.11.1 · LWR 3.00.01 · [F-425 and F-426](../findings-register.md#tiles-cover-and-placement)

## Setup

Keep the layout of `CSupplyShip_Wildfire`. Disable Blocks sight on the east cargo panels
`XComLevelActor_621`, `_624` and `_625`. Leave walking alone. Place a stepped assembly of
22 high cover blocks at world (192, 384, 360), zero rotation. The source used local offsets,
so the starting height is a reconstruction. Compare the original map, the assembly there,
the assembly four units higher and the final quick build. No change to the opposite roof.

## The long side and the ends

The [sight walk](../../tools/bake/tile_sight.py) uses tile edges. A horizontal check at
world Z 415 passed over a strip ending at 410.927. Its half-unit vertical extent still left
about 3.57 units of clearance. A step out could expose a target through that edge even when
the direct line was closed. The upper strip ended at 538.953, just below another check at
543. Raising both by four intercepted both checks. The upper one matters to uphill sight
and movement.

Use [tactical pairs](../../tools/bake/tile_pair.py) in both directions on the intact packages
with ordinary units, default sight and no occupied lean tiles. The first sample used wall stops
at X 52–54, level 3, and upper stops at X 42–48, level 9. Keep Y 51–71 and horizontal distance
at most 16 tiles. Of 6,107 pairs, 1,202 blocked both ways on the original map gained a shot
with the assembly at 360. Of those, 1,186 opened both ways and 16 one way.

Extend Y to 48–74, take every roof destination at X 42–51 and level 6 or above, and remove
the distance filter. The first sample is included. Count only pairs blocked both ways on the
original map that become clear in at least one direction.

| Sample | Pairs | At 360 | At 364 | Final |
| --- | ---: | ---: | ---: | ---: |
| First sample | 6,107 | 1,202 | 0 | 0 |
| All 66 wall stops × 227 roof stops | 14,982 | 3,050 | 30 | 0 |

Raising just the long outer strip's top to 415 closed the first sample. Raising the two
end strips from 394.680 to 415 caught the remaining corner shots. In the final comparison
all 29,964 directional verdicts, standing visibility, lean, firing tile and effective cover
matched the original. These include 4,624 directions outside range and 68 unknowns. Another
138 pairs vertically aligned between interior and roof were blocked both ways.

## Protecting uphill movement and sight

Compare all 25,651 pairs between the 227 roof stops in both directions. Lifting the whole
assembly from 360 to 364 changed 3,620 clear directions to blocked and four to unknown.
Within those stops it also lost 21 straight uphill steps and 88 directed diagonal steps.
One example goes from (50,61,7) to (49,61,8). The destination remained reachable by a detour.

Keep the assembly at 360. The final world heights below are specific to this placement.
The numbers identify the `CoverBlock_copy` suffixes in the tested assembly.

| Blocks | Top Z | Reason |
| --- | ---: | --- |
| 7, 13, 22 | 415 | Close the low edges on the ends and long side |
| 1 | 570 | Keep the cap below the floor check |
| 2, 8 | 460 | Clear diagonal moves |
| 3, 9 | 476 | Clear diagonal moves |
| 12, 14, 16 | 454, 461, 537 respectively | Preserve movement and uphill sight |

Shorten the second local dimension of block 21 by four to preserve drops and jumps. Keep
the bottoms fixed. The final roof verdicts, standing visibility, lean and effective cover
matched the assembly at 360 in all 51,302 directions, including 62 unknowns. Of these
directions, 5,698 were blocked on the original map and clear on the final roof.

Running the [movement predictor](../../tools/bake/tile_links.py) over every floor of both
packages gave the same 57,164 directed links including endpoints, types and costs, the same
2×2 standing check, 8,754 floors, 8,453 destinations and their cover flags. A battle only
rebuilds part of the map, so compare the stored links too.

## Rebuild order

Check build predicted lost downward links at `XComLadder_10` and `_25`. Explicitly moving
them to the centres of the same tiles exposed `_27` and `_33` on the next build. A long
block can extend a rebuild beyond the flag edit boxes. Read the order on the written package
and check each ladder's foot and top as in [the build check](../../tools/mapmaking/build_checks.py).
With all four moved less than 0.15 units each, all 19 predicted climbs survived both ways.
This is a workaround for [KB-105](../../KNOWN-BUGS.md).

## Before and after the battle rebuild

The original package stores 57,226 links. The variant stores 24 fewer, including links at
the two roof ladder exits. Before the rebuild, the spawn check's walking rules cut off 229
destinations from ground access, including all 227 roof stops. This can matter when choosing
pod locations before the battle starts.

Use the package's links except at tiles in the main map's rebuild queue, where the predictor
supplies the links. Compare endpoints and traversal types in each direction. No difference
touched the 227 roof stops. Away from the roof this gave 16 fewer diagonal steps and six new
ones. From (44,47,0) and (50,61,7) the same 8,389 destinations remained reachable both ways
under soldier rules, and the same 8,042 under the stricter two-way walking rules. These are
estimates for the main package. Streamed levels and dynamic changes can affect a battle.

## In game

Three fresh lab battles used two soldiers and one test Sectoid. Position the units, cycle
selection, check actual locations and visibility on both units and open Standard Shot.
For movement, order a move and read back the settled location. The game streamed the map's
normal ship patch. All three sessions ended with the previous test slot and files restored.

| Tiles | Result |
| --- | --- |
| (53,57,3) and (46,68,9) | Neither unit saw the other. Swapping positions still offered no shot. |
| (48,51,9) to (53,48,3) | Before raising the end strips, the game offered 60%. Afterwards neither saw the other and there was no target. |
| (50,61,7) to (46,61,9) | Mutual visibility and a 100% uphill shot. The original map and the four-unit lift predicted blocked here. |
| (50,61,7) to (49,61,8) and (49,62,8) | Each order moved one tile uphill, gaining about 57 world units. |
| (32,48,7) to (32,47,0) | A soldier reached the ground on the penultimate build. The log cannot distinguish climbing from dropping. |

The first corner retest reported an invalid spawn location. Repeating with the same placement
method as the earlier battle reproduced both cover flag values (0 and 17412) and confirmed
the blocked shot. No shots were fired. The sweep is offline. Destruction, occupied lean tiles
and other game versions were not tested. Check play passed the routes and tactical pairs.
Project and cover checks flag all 22 off-grid blocks. Four overlap breakable pieces. Check
build also reports four original pieces assigned to two floors, present on the source map.

For a fourth launch, let the game generate Sectoid pods on the final build. The log requested
four pods, accepted six candidate locations on the first try and started a tactical skirmish.
This checks direct startup. It cannot establish which roof tiles a campaign pod can use.

## Mirroring to the west cargo roof

The second trial started from the east-only project in a fresh Workshop library. With
world axes and Snap off, find `CoverBlock_copy1` in the locked group and use Shift+Alt+X.
[Mirror X](../../tools/viewer/web/mirror.js) copies around the selection's pivot. With
the copied first block still active, set its position X to −1131.1491. The ship centre
is X −144. For a block spanning X from a to b the copy spans −288 − b to −288 − a.
All 22 extents agreed within 0.00005 units. Clear Blocks sight on the three west panels
`XComLevelActor_626`, `_628` and `_629`. The original six panel meshes stay in place.

Check build on the first mirrored copy predicted a lost descent on `XComLadder_31`.
Centring it at (−1776,2160,0) moved it by 0.1423 units on the same tile. On the next
quick build the predicted order kept all 19 ladders linked both ways. The startup check
still found 457 destinations cut off on stored links before the rebuild (F-426).
After the predicted rebuild the same 8,389 stops were reachable in both directions as on
the original map. No link touching either roof changed. Away from the roofs the partial
rebuild lost 25 directed links and gained six in the prediction.

For tile comparisons use west X index 76 − east X index. The grid's centre tile is at
world X −145. Include the two extra west roof stops (29,70,9) and (31,70,9). Against
the original map all 15,114 west and 14,982 east wall-to-roof pairs matched both ways,
including 68 unknown directions per side. Across both full roof footprints 344 vertically
aligned pairs to levels 0–2 stayed blocked both ways. No clear west roof direction was
lost. The east roof kept the earlier variant's verdicts.

In a fresh battle the wall and roof at (23,57,3) and (30,68,9) had no shot either way.
The corner from (28,51,9) to (23,48,3) was blocked. The east long side stayed blocked in
both directions too. The game offered 100% from (26,61,7) to (30,61,9). From the same
start it moved the soldier one tile to (27,61,8) and, after resetting, one tile to
(27,62,8). Rebuilding the saved project in a separate workspace reproduced both package
hashes. The project opened with both groups before importing either separate prefab.

## Pod placement on the mirrored build

A second direct launch with the same package asked for four pods and reached turn one.
There were nine hostile Sectoids in eight positions, none on either cargo roof. At 117.70
and 138.11 seconds, units 4 and 6 had the same location (1039,−49,250.15). Both belonged
to the hostile player and the same squad. Their pawns agreed with the units. An invalid
location message at tile (21,97,0) concerned the animal player's two units elsewhere.

The overlapping hostiles were at (50,42,3), outside the edited roofs. In the 156 cells at
X 49–51, Y 41–44 and levels 0–12 the original, east-only and mirrored packages had the same
tile flags, stored link destinations and traversal types. The same pod placement has not
been repeated on stock. The reason for the overlap is unknown (F-427).
