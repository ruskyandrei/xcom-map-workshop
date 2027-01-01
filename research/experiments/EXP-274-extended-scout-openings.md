# EXP-274 · Small Scout crossings in Extended v8

1 January 2027 · Enemy Within with LWR 3.01.00 · F-1087

## Which maps

Read the pack's mission records for `eShip_UFOSmallScout` and deduplicate
by map name. This gives six maps. The two Forest Railway builds in v8
predate the [door fix](EXP-273-railway-landed-door.md). The old crash
reports three missing floors where the corrected build has three stops.
The other four map packages match their local full builds in both the
standard and Slim archives. Snow Outpost uses the Large Scout.

## The power source

Coordinates are zero-based. The three lanes run in parallel across
the indicated range. Reverse each lane as well. Count the two steps
in each direction separately, giving 12 ordinary links across a clear
opening. A route to the inside that goes around the hull does not count.

| Map | Revision in v8 | Outside → sill → inside | Lanes | Level | Floor under the opening |
| --- | ---: | --- | --- | ---: | --- |
| Farm | 39 | Y 24 → 25 → 26 | X 17–19 | 0 | Broken sill at Z 14.82 |
| Red Cut Quarry Crash | 8 | X 10 → 11 → 12 | Y 30–32 | 1 | Broken sill at Z 270.82 |
| The Crossing | 25 | X 43 → 44 → 45 | Y 25–27 | 2 | Broken sill at Z 142.82 |
| Red Cut Quarry landed | 10 | X 10 → 11 → 12 | Y 30–32 | 1 | Ground at Z 256.5 after damage |

On the three crashes, the wreck is a level actor with Floor on.
The [tactical route query](../../tools/shapes/tactical_queries.py)
with the sill as the required intermediate stop returned two plain
cost-one steps on every lane in each direction, both stored and
predicted. Each predicted path also continued straight two more tiles
into the ship. A separate Quick Build of Farm revision 40 passed the
threshold checks. Its four added pieces affect sight.

## Landed quarry in battle

The first lab launch stopped before turn one. The full pack duplicated
standalone packages already in the lab. After restoration, stage only
the v8 quarry, its intro and the matching map and landing records.
Use a fresh battle on `RedCutQuarry`. The power-source door is
`XComDestructibleActor_2036` at (−8448, 1184, 256).

Save before and after `ExplodeIt 115 0 1000` at the adjacent ground
tile (−8497, 1199). The door dropped from 110 HP to zero and changed
from `SSWingDoorRev_B` to `SSWingDoorRev_B_Destro`. Read the nine tiles
and outgoing links with [save_tiles.py](../../tools/lab/save_tiles.py).
The intact door blocked all three lanes. After the tile rebuild all
12 ordinary links were present. The threshold and exterior both stood
at Z 256.5, with the interior at 267.05. The door has Floor off, as
on the original Railway, but the terrain already supports every lane.

The soldier walked from (10, 31, 1) to the sill and then inside to
(12, 31, 1). Both orders used `XGAbility_Move`, with path lengths 103
and 99 world units. A height check initially flagged the sill because
it assumed the pawn would stand on the ground. Its measured Z of
337.99 matches the wreck top at 270.82 plus the same 67.17 offset as
outside. The picture shows the soldier on the sill. The direct next
step reached the interior at pawn Z 334.22. Only the centre lane of
the landed quarry was walked in this check.

## Other wing panels

For each intact panel, resolve the swap action from its destruction
events and use the wreck mesh at the component's transform, preserving
the actor flags. Recompute the nearby tiles with both passes of
[tile_build](../../tools/bake/tile_build.py) and the ordinary links
with [tile_links](../../tools/bake/tile_links.py). This is an offline
prediction of the mesh swap, excluding damage to neighbouring pieces.

The eight panels away from the power sources each had ground beneath
all three sill tiles. The exterior and sill connected both ways.
An `AlienNav_TableC` occupied the next row inside each opening.
Enabling Floor on the panel raised the standing point but left the
table in the way. Removing just the table in memory restored the
remaining steps with the original floor settings. Substituting the
table's actual wreck, `AlienNav_TableC_DEST`, gave the same result
at all eight openings. No map was edited.
