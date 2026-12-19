# EXP-181 · Sight along a flight and past its sides

19 December 2026 · Workshop 0.11.1 · LWR 3.00.01 · [F-428 and F-429](../findings-register.md#tiles-cover-and-placement)

## Reproduction

On a map based on `LLrgScout_CreepyForest`, check an ordinary unit on the lower
industrial stair (`ResOutpostStairLower`). It can walk a straight step from
(57,68,2) to (58,68,3). On the original map the upper unit could not target the
lower one. The shot between (57,68,2) and (61,68,5) failed in both directions.

Leave the existing flight, floor and walking settings in place. Switch off only
Blocks sight on the flight. Put four high cover blocks inside it with Y 2976–3168.
These limits are specific to this placement.

| World X | Bottom Z | Top Z |
| --- | ---: | ---: |
| 5591–5663 | 118 | 152 |
| 5687–5759 | 196 | 216 |
| 5783–5855 | 196 | 280 |
| 5823–5855 | 244 | 295 |

In an isolated battle the trial offered a standard shot in both directions on
both lines. The clear control from (56,68,2) to (60,68,5) remained clear.
The targets under the landing at (62,68,2) from (61,68,5) and at (61,68,2)
from (58,68,3) stayed hidden. Straight and diagonal moves uphill each cost
one tile in the log. These checks tested targeting and walking. The other
placements and the separate roof edits were checked offline.

## Walking and sight

The [sight walk](../../tools/bake/tile_sight.py) checks both faces of a crossed
tile edge. Reversing the shot can change which edges it crosses. A clear line
at the two standing positions can therefore coexist with a blocked shot in one
direction. A walking link by itself says nothing about sight.

Use [the ramp scan](../../tools/mapmaking/tactical_ramps.py) on a fresh build.
Compare the two [pair verdicts](../../tools/bake/tile_pair.py) on straight and
diagonal rising walks including both landings. Require a reciprocal plain link at
each step and stops at the two ends. Some wooden and industrial flights mark
the intermediate steps fully occupied. Skipping those steps missed all 112 walks
on one build. A drop of up to ten units at a roof seam can still be part of a
longer ascent.

In a twelve-map survey, review the first blocked edge, its contributing actors
and a narrow sweep at 80 and 112 units above the two floors. The sweep is a
screen for an unobstructed line. It cannot predict a lean or prove a shot.
Among 352 pairs with clear sweeps and a slope contributing to the blockage,
609 directions were blocked. The edited quick builds restored all 609.
Compare every formerly clear direction on the original walks as well. A change
can remove a link and make a failed case disappear from a fresh scan.

Use separate checks for views from beside the flight. Some rays that look open
share a required edge with shots through solid steps. Opening the middle vertical
edges of one concrete stair restored five side pairs and also opened four
directions straight through the steps. A narrower change protected the underside
and restored one pair. Check longer shots beyond the flight, across and along
the roof, ladders, stops, cover words, direct steps and costs. Rebuilding a
previously untouched hull can reclassify a transit tile even where a replay of
the original collision gives exactly the same surface as the new one.

## Grown grids

Two versions of a map based on `LSmallScout_River` extended a 74 × 55 grid
to 86 × 60. Each unedited quick build had 126 tiles carrying a floor bit without
a floor record, all in the extension. The [initial link pass](../../tools/bake/start_tiles.py)
already ignored these bits locally. A later check of the saved package could
reject it or fail on a diagonal sweep with no floor height.

The [writer](../../tools/upk/world_grid.py) now drops the inherited floor bit
and sets the rebuild seed on new air tiles. It keeps the rest of their flags,
including sight. Rebuilding the original and edited projects left zero such
tiles. Both edited variants passed the play and build checks. Every old
destination remained accessible within its original connected area.
