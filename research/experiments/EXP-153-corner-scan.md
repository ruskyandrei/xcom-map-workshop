# EXP-153 · Corner leans across the active projects

14 December 2026 · Offline follow-up to [EXP-152](EXP-152-snow-outpost-lean.md)

## What counts as a match

Read the cover flags and collision of each package with
[Loaded](../../tools/bake/diagonal_keep.py). Match the saved project to the manifest
and check the package hash. For each straight high-cover direction missing a step-out,
check each missing side separately. Keep the cases with a floor in the next tile at
the same level, less than 20 units of height difference and an open sight edge ahead
of the adjacent eye tile.

Repeat [the cover test](../../tools/bake/tile_rule.py) from the cover point for that
face. Require both lateral lines clear, a valid floor under the lean and a blocked
forward check 68 units to the side that clears by 96. Try whole-unit offsets from 69
through 96 to measure the obstruction. A clearance of two means the probe still hit
at 69 and cleared at 70. It does not mean the wall should move exactly two units.

For each candidate, sample up to six target eye tiles straight ahead of the step-out,
stopping at the first closed sight edge. Compare the [viewer words](../native/line-of-sight.md)
with the original flags and with just the missing lean enabled in memory. Count only
newly visible targets. This tests whether the missing lean matters. It cannot tell
whether it was intended, whether another unit occupies the lane or what happens after
destruction. Never write the hypothetical flag into a map.

## Snow Outpost changes

Use [the garage comparison](EXP-152-snow-outpost-lean.md) as a positive control.
The scan found both ends in both original builds. A garage-only Quick Build gave both
leans back with no other cover flags changed. In the first wider trial the server hall
wall moved too far from two props. This cost (52,85,2) and (52,89,2) their high cover.
The final trial kept both by setting the wall centre at X 5271.5. Its face at 5259.5
clears the corner check at 5259 and stays within the height sweeps from X 5135.

| Building | Restored tiles on level 2 | Adjustment |
| --- | --- | --- |
| Garage | (11,36), (18,36) | Bring the side walls to X 1152 and 1920. Shorten the window wall and align the door, frame and lamp. |
| Server hall | (54,83), (65,83), (54,90), (65,90) | Bring the side walls to X 5271.5 and 6432. Match the ends of both adjoining walls. |
| Pump house | (10,92), also (15,92) on landed | Set the wall centres to X 1052 and 1636. Match both end walls and carry the window with its wall. |
| Guard booth | (44,38), (44,43) | Shift the whole placed booth and its building volume 0.75 toward −X. Keep the shared prefab unchanged. |

On the crash map (16,92,2) is occupied by a blocker beside the pump house. Keep that
side closed. Both layouts also have a sloping terrain piece by a one-tile opening at
(43,33,0) which clears 23 units farther out. Leave it alone.

For the final trial, test six positions along each restored lane on each of levels 3,
4 and 5. The number visible from the corner rose from 15 to 180 out of 180 on landed
and from 12 to 162 out of 162 on crash. Across both packages the only cover flag changes
were the 19 new step-outs. Floor locations, sight bits, interaction records and both
directions through the garage door were preserved. One partial occupancy mark changed
at (65,85,3). Neither layout lost movement links. Each gained 12 directed links
compared with the garage-only build. Comparing crash directly to the earlier full
package also counts thousands of links the current compiler fills on existing floors.

Neither build omitted a piece. The previous off-grid door warning disappeared, with
no new warnings. Checked the saved projects against the trial inputs apart from their
revision and timestamp. Landed went from 15 to 16 and crash from 17 to 18. Repeating
the scan found no remaining wall matches in either project. These are project saves
and offline Quick Builds. The installed maps and packs still need rebuilding and a
fresh battle to check the leans in play.

## Other maps with the same wall problem

The eight locations below have straight, made walls blocking their own lean, with an
open lane for at least six tiles. Each row lists zero-based standing tiles and the
side the soldier would step toward. The gain is the number of newly visible targets
out of six for each tile. Only the sight model changed for these checks.

| Project | Standing tiles | Side | First clear offset | Gain |
| --- | --- | --- | --- | --- |
| Atrium Mall, revision 42 | (20,13,9), (23,13,9) | +Y | 74 | 5, 5 |
| Atrium Mall | (11,52,9), (14,52,9) | −Y | 72 | 6, 5 |
| Whiteout Office Park, revision 25 | (9,23,6), (9,27,6) | −Y, +Y | 72, 74 | 5, 5 |
| Whiteout Office Park | (11,42,9), (11,48,9) | −Y, +Y | 72, 74 | 5, 5 |

The mall walls are copies 613, 615, 609 and 607 in table order. Both ends of
copy 173 and of copy 102 account for Whiteout. Check the joins and doorways before
changing those walls. Neither project was edited.

## Other obstacles

Forest Railway has a close match at (42,19,1) on the −X side of the Scout column.
The crash also has it on the +X side there and on the +X side at (27,19,1) and
(27,20,1). Clearance takes two to four extra units. All three standing tiles already
lack the step-outs on the original `LSmallScout_River` at the same world positions.
The Scout corner and wing are shaped pieces. Moving them could split the hull.

Frostbite Cove has a dumpster by the guest house at (22,8,6) and (22,11,6) that
needs another 24 units. The farm has a short lane by the farmhouse and four wider
obstructions around the ship. These are weaker matches for a slightly overlong wall.
Lantern Market, Waterworks and the Fast Food test project returned no candidates.

The landed Red Cut Quarry has two close matches on opposite sides of a Scout column,
(25,24,1) and (26,24,1). Both face a corner panel when leaning toward +Y. The check
clears five units farther out and five more target tiles would be visible on each side.
The rest of the quarry candidates involve shaped terrain or wider ship obstructions.
The quarry crash has no comparable straight wall end.

## Coverage

The scan examined 10,015 straight high-cover directions across 13 project snapshots,
7,731 of them outside Snow Outpost. The first two columns below count directions
and missing leans meeting the geometric test, including intentional obstructions.
The last counts those that gained at least one target in the sight comparison.
These are counts of sides, not counts of bugs.

| Project before edits | High-cover directions | Candidates | Gained sight |
| --- | ---: | ---: | ---: |
| Atrium Mall | 1061 | 4 | 4 |
| Forest Railway | 719 | 4 | 4 |
| Forest Railway Crash | 697 | 6 | 6 |
| Frostbite Cove | 821 | 2 | 2 |
| Lantern Market | 456 | 0 | 0 |
| New Farm | 526 | 5 | 5 |
| Red Cut Quarry | 787 | 74 | 50 |
| Red Cut Quarry Crash | 747 | 71 | 46 |
| Snow Outpost | 1157 | 11 | 11 |
| Snow Outpost Crash | 1127 | 10 | 10 |
| Fast Food test | 185 | 0 | 0 |
| Waterworks | 455 | 0 | 0 |
| Whiteout Office Park | 1277 | 4 | 4 |

The landed quarry required a separate Quick Build of its saved revision. All other
projects already had matching builds. This check excludes low and diagonal cover,
sideways collisions, missing floors and large height changes. Confirm a proposed
wall edit by reading the stored cover with `mapmaker cover why` on a fresh build,
checking the neighbouring cover and routes, and trying the corner in play.
