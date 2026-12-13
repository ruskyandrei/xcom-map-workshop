# EXP-145 · Movement links at mission startup

13 December 2026, Enemy Within with Long War Rebalance v3. The same 60 × 48 × 16 project on a cleared
Trainyard grid was used throughout. Its ground, bridges, roofs and seven ladders were all added by the project.

## What happens before turn one

In Data Recovery the log showed a walk target at the middle soldier's start, then eight rejected positions.
In Abduction this happened twice, for sixteen positions in total. In each set the first eight attempts failed
and the spawn picker switched off its route test. Both missions populated anyway. After the intro a soldier
could walk straight up one lane of a four-tile stair and back down the other. The visible route on turn one
says nothing about which routes the spawn picker could use earlier.

[The mission read](../exalt-missions-reads.md#a-r7-long-war-v3-beta-22) identified the route test. The v3 function
`XComSpawnMutator.CanWalkToXCOM` asks for a path to the squad point nearest the mean of the starts.
It checks the end of the returned path against the target. These calls come before the battle rebuilds
the movement data. [The initial floor and cover pass](../../tools/bake/start_tiles.py) already supplied
floor heights, standing room and cover for this early phase. New floor records carried empty neighbour lists.

## Reproduce

1. Clear pieces on a map and lay new walkable ground. Add a landing on it, with the chosen spawn areas a
   walk away. Build and start the map with Long War Rebalance. Keep the lines containing `walk test`.
2. Read the cooked map with [tile_links.Map](../../tools/bake/tile_links.py). Look at the floor records
   whose static flags include `0x2000`. Check stored links before running a predictor.
3. Convert the logged start and destination positions with `Map.at`. Compare connectivity over the stored
   links with the same search over `Predictor.tile` followed by `Predictor.ladders`. For this walking check
   require links in both directions and leave out jumps, wall climbs and drops.
4. Rebuild the same project with the new link pass. Repeat the package checks and both mission starts.

## Package results

| Check | Before | After |
| --- | ---: | ---: |
| Floor tiles with the floor flag | 2,850 | 2,850 |
| Stored directed links, all movement types | 0 | 18,205 |
| Standing destinations connected to the middle start, including itself | 1 | 2,790 |
| Rejected Data Recovery positions connected to the start | 0 of 8 | 8 of 8 |
| Rejected Abduction positions connected to the start | 0 of 16 | 16 of 16 |

The walking check used the landing tile (55,23,3). Its longest path from the rejected positions took 53
links, the shortest 31. The generated lists have 17,624 plain links, 36 vaults, 14 ladder links, 190 drops,
144 wall climbs and 197 jumps. Recomputing all lists from the finished package matched the encoded costs,
targets, actions, positions and path objects. No link named an actor outside the live level. Removing just
the new links in memory and encoding the world data again reproduced the original world data byte for byte.

The [regression test](../../tools/bake/tests/test_start_tiles.py) uses a different map. A raised nine-tile
patch on the Bar had no links from its centre before the fix. It now has all four straight and four diagonal
steps at their normal costs, with the reverse edges too. A separate test removes a neighbour in the same
pass, checks that nothing routes to it and checks that existing lists survive intact.

## Battle results

Both starts kept the test on. Both used target (55,23,3) and neither logged a rejected route.

- Data Recovery ran the check once and reported five locations, one on a roof. Four groups of three
  deployed. The operative used two ordinary moves on turn one, six tiles from the channel to the top of
  the stairs and seven more to cover inside the encoder zone. Both counters showed three.
- Abduction ran the check twice and returned four positions each time, all on the first try. Two were
  down in the channel. Nine enemies deployed in four groups.
- Reading the unit positions back and checking them on the stored graph gave 19 distinct reachable
  starts in Data Recovery, including the operative, and 15 in Abduction. The six soldier starts were
  the same in both missions.

The two builds use the same authored placements. The game can choose different points on successive rolls.
The candidate comparison above reuses the exact coordinates rejected in the first runs.

## Scope

[The native build](../../tools/bake/native_copy.py) requests this pass when the project clears pieces.
The pass overlays all changed floors and obstacles before asking the existing movement predictor for the
missing links. It only fills empty lists on rewritten floor tiles. A later pass still drops references to
removed actors, and the battle still rebuilds its own movement data. This test makes no claim about other
mods, individual spawn choices or the safety of an encounter.
