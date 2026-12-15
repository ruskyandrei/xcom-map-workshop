# EXP-162 · Floors and steps stored before battle

15 December 2026 · [F-392 and F-393](../findings-register.md) · KB-74 and KB-75

Read the floor flag, floor record and movement destinations from the compressed Quick Build
packages with [tile_links.Map](../../tools/bake/tile_links.py). The game can rebuild tiles after
loading, so this check reads the data available to the initial route search. No battle was run.

## Quarry upper plate

On a copy of the [18-level layout](EXP-160-startup-grid.md), lower the made shells by half a unit.
This places the upper plate exactly at Z 832, ten levels above the grid origin. Use the same
landing for a second copy with just this plate among the added pieces, removing groups and buildings.
Build each with the original tools at `6aa8c8bc` and again with the fix from `d063722f`.
For each soldier check the column containing its predicted start, on level 10.

| Layout | Starts with a floor before | Starts with a floor after | Links per start after |
| --- | --- | --- | --- |
| Plate alone | 0 of 6 | 6 of 6 | 8 |
| Dressed quarry | 6 of 6 | 6 of 6 | 8 |

All six corrected positions had stored height 832. As in [EXP-150](EXP-150-quarry-heights.md),
other edits can cause the initial pass to visit a tile the plate missed. The dressed layout
already had the six starts. Across that whole map, 6,195 positions had a floor record and flag
before the fix and 7,070 afterwards. All 6,195 were retained.

## Forest Railway

Compare the archived landed and crashed [river builds](EXP-148-river-scout-cover.md) with new
Quick Builds of the same projects. On both, (40,5,0) had lost its floor and (40,5,1) had the new
one. Both archived packages still had a plain step from (40,4,1) to the empty tile. Both new
packages had a plain step to (40,5,1) instead, with the reverse step intact. There were no
omitted edits in either rebuild.
