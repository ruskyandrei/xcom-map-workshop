# EXP-148 · Cover at the river end of a small Scout

13 December 2026, Enemy Within with Long War Rebalance v3. A player marked the two walls on either
side of the window panels by the river. The report showed a full shield on one soldier. It did not
say which action failed. Check cover strength and the ability to step out separately.

## Maps and method

The two variants keep the river and Scout of `LSmallScout_River` on a cleared grid grown from
74 × 55 to 86 × 60. The landed ship has all four corner walls. The crash opens two opposite corners,
including the one in the picture. Match the bush at the foot of the wall, the two panes, the rocks
in the water and the fallen log across the bank. Tile numbers below are zero-based.

1. Read the shipped variants and the original map with
   [diagonal_keep.Loaded](../../tools/bake/diagonal_keep.py). Compare the floor trace at the tile
   centre, the cover location and the step-out tests in [tile_rule.direction](../../tools/bake/tile_rule.py).
2. Start a battle on each variant and save on turn one. Read the static and cover stores with
   [diagonal-cover.py](../evidence/diagonal-cover.py). On the crash, put a soldier on the marked
   positions, reselect and read `Location`, `m_bInCover`, `m_iCurrentCoverValue` and `CurrentCoverPointFlags`.
3. Make Quick Builds of the unchanged projects and copies with the terrain edits below. Start fresh
   battles on the edited copies and repeat the save check. Compare the same positions in each battle.
   Meld locations vary between runs.

## Two different effects

The soldier by the bush stood on (40,5,0), world XY (−913,−721). This tile already gave **50** cover
against the wall. Its flags were `0x4`, with no step-out. The original game map has the same flags.
The rock surface stands at Z 56.97. The cover trace starts inside it at the tile centre and records
Z 29. The clear side reaches ground at 66.18, over 37 units higher than the recorded point.
The step-out test requires a difference below 20. The other side meets the next wall.

Moving the existing rock shelf (`XComLevelActor_268`) from Z −9.0883 to −3 puts the surface at 63.06.
The soldier stands at the same XY on level 1. The cover location now lies at the surface.
The live soldier still got 50, with `0x4004` for the right step-out. No extra cover piece was placed.
The shelf also brings (41,6) up one tile level and raises the floor at (42,6) by about three units.

Along the other wall, (44,10,1) and (45,10,1) gave **zero** cover. On the original game map both
give full cover. A bank ramp reaches 66.30 at their centres, just above the original flat surface
at 65.58. Its upward normal component is 0.820. This sets the ramp flag `0x4000`, so the game skips
the cover check (F-81). The adjacent tile (43,10,1) stands higher on the ship and still gives 50.

Extend the level bank at Z 67 by four units, from Y −240 to −244, just over X −576 to −384.
The landed variant also needs this at X −2400 to −2208. The crash has lost that wing's wall.
Keep the open wreckage free of extra cover. No wall or diagonal mark changes.

## Battle results

These are cover flags in the turn-one saves. The low four bits give directions. A high shield can
have neither, one or both of its step-out bits. The step-out flag alone cannot establish a shot
against a particular enemy.

| Standing tile | Crash before | Crash test | Landed before | Landed test |
| --- | --- | --- | --- | --- |
| (40,5), level 0 then 1 | `0x4` | `0x4004` | `0x4` | `0x4004` |
| (43,10,1), next to the bank | `0x1001` | `0x1001` | `0x1` | `0x1` |
| (44,10,1) | 0 | `0x1` | 0 | `0x1` |
| (45,10,1) | 0 | `0x101` | 0 | `0x101` |
| (25,10,1), opposite wing | 0 | 0 | 0 | `0x1001` |
| (26,10,1), opposite wing | 0 | 0 | 0 | `0x1` |

In the crash test, the soldier got 50 at (44,10,1), walked one tile to (45,10,1) and got 50 there
too. The same two positions originally returned 0. The soldier also walked from (40,4,1) to the
position by the bush in one step and kept 50 with the right step-out. The landed check used the
save only. The eight diagonal marks on the crash and the sixteen on the landed ship kept their
cover flags. These checks used fresh battles. Lighting, shots against an enemy and the effect on a
mission already in progress were not tested.

## Build check

Both first builds stopped in the [movement predictor](../../tools/bake/tile_links.py) while adding
links for the initial spawn check (F-386). [Grid growth](../../tools/upk/world_grid.py) uses the most
common flags at a given level and edge position. On this map even level 1 commonly has a floor.
The new strip inherited 2,039 floor flags without height records before the starting tiles were
written. In the original shipped crash package 139 remained. A diagonal sweep tried to add 24 to
a missing height before the final link filter could reject its destination.

The [starting link pass](../../tools/bake/start_tiles.py) now ignores such floor bits in its private
view after overlaying the edits. This leaves the battle's rebuild queue intact. All four Quick Builds
finished with no pieces left out. The [regression test](../../tools/bake/tests/test_start_tiles.py)
reproduced the exception before the change and checks that a real diagonal remains reachable.

One separate limit remains (KB-74). The stored links of an unchanged floor can still name the old level
of a neighbour. In both edited packages (40,4,1) still lists (40,5,0) before the battle rebuild.
The new floor (40,5,1) lists (40,4,1). The initial route check can therefore see different links in
each direction. No spawn failure was established from this example. The walk in the crash test above
worked after the battle rebuilt the movement data.
