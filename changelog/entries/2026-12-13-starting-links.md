### Give new floors their movement links before Long War places enemies

On a map with cleared pieces, Long War Rebalance could reject reachable spawn positions and turn off its
route check. [The Build](../../tools/bake/native_copy.py) now asks the [starting tile pass](../../tools/bake/start_tiles.py)
to fill empty neighbour lists on the new floors, including stair and ladder routes. Existing lists stay intact.

[Tests](../../tools/bake/tests/test_start_tiles.py) check both directions across a new deck, a removed tile
and a kept neighbour. [EXP-145](../../research/experiments/EXP-145-starting-links.md) compares the packages
and the Data Recovery and Abduction starts. Other edits that leave the base map's pieces in place are unchanged.
