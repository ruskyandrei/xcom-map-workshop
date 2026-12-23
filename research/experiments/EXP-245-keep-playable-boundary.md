# EXP-245 · Preserving the playable boundary at battle start

23 December 2026 · LWR 3 lab copy · F-1058 · KB-228

## Comparison

Use the 98 × 51 × 20 farm from [EXP-244](EXP-244-playable-boundary.md).
Compare the old package and turn-one save with a new baked build of the
same project revision. A second build includes later changes to scenery
flags. Keep those changes out of the before-and-after comparison.

The [boundary pass](../../tools/bake/playable_border.py) computes floors,
cover and links against the finished pieces. It leaves the edge cells
out of the [startup volumes](../../tools/bake/border_volumes.py) and
checks the exact interior reach after writing. On both builds, 290 of
1,740 volumes reached protected columns. Reusing 56 of those slots
kept the required reach. The other 1,450 volumes stayed in place.

| Main level measurement | Before | After |
| --- | ---: | ---: |
| Tiles queued at startup | 32,543 | 31,118 |
| Perimeter tiles queued | 1,425 | 0 |
| Ground perimeter marks predicted to survive | 0 | 294 |
| Interior marks predicted to survive | 24 | 0 |

## Offline checks

The mapmaker startup check on the matching revision passed. Its
`data.coverage.tiles.border.keptByLayer` reported 294 tiles on each of
20 layers. Read the directions at corners too. The play check reached
every ground perimeter destination and found a return route. The
[cover audit](../../tools/mapmaking/cover_checks.py) reported 73 blocks
off the tile lines and 17 side-cover issues. Running the same audit on
the original package gave the same 90 errors. Neither audit covers
all donor geometry or pasted prefab members.

## In the battle

In the later build, use the east landing to put the test squad near
the fence. The last startup queue in the game log held 31,118 tiles.
The turn-one save contained all 5,880 directional marks, counting
corners once, and no marks inside the perimeter.

Place the active soldier on open ground at (2447, −1105). Issue an
ordinary move to the last column at (2543, −913), beside the logs.
The soldier walked two tiles. Cover changed from 0 to 30 and the
cover word from zero to `0x1008888`. A second move took the soldier
two tiles back to (2351, −913). Both readings returned to zero.
The same soldier made both moves.

The first view looked along the fence with the cursor in the top
left. The stripes were difficult to distinguish against the dirt.
From the last column, looking the other way, the red bands clearly
crossed the open gap between the logs and the fence. The HUD reported
cursor tile (97, 21, 1) over the active soldier.

Pointing at the fence tile (97, 16, 1) gave a valid path. The red
bands shifted toward the logs, partly outside the frame. The gap
view was the clearest visual check. Setting the manager's hidden
property directly did not remove the existing bands, so that check
was inconclusive. The property was restored before the fence hover.

## Matching revision, turn one

Repeat with all three landing choices and the revision used in EXP-244.
The squad again started at the north landing. Both rebuilt maps kept
the entire perimeter across all 20 layers, with zero interior marks.
Compare the [saved tiles](../../tools/lab/save_tiles.py) with the original
turn-one save. All 1,384 perimeter links matched in destination, cost,
type, order and traversal points. The perimeter had the same floor,
occupancy, path, sight and cover flags. Two additional floor records
inside solid scenery had no walkable floor flag and no outgoing links.
Cover locations differed by less than 0.001 world units.

The battles had different random Meld placements. The original save
had canisters at (10, 5, 0) and (68, 35, 0). The repeat had them at
(18, 44, 4), (27, 40, 0) and (74, 18, 0). Read the coordinates from
the saved actors. All 50 tiles with different outgoing links and all
18 with different cover words were within three tiles in XY of these
positions. The log showed six more tiles queued after the main level's
31,118. Two diagonal marks near (27, 40) were rebuilt. Both packages
had excluded their columns at those levels. This is consistent with
the additional Meld rebuild in `XGBattle.DoWorldDataRebuild` (F-162).
The two saves cannot establish an identical interior with fixed spawns.

Both direct battles used a test squad without aliens. Neither exercised
subsequent destruction or a campaign. The lab inventories matched before
and after each run.
