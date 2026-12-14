### Reuse collision geometry when building gameplay tiles

[The collision world](../../tools/bake/tile_world.py) prepares convex axes and projection bounds once
per transformed element for each query type. It checks height first within each grid column.
[Tile blocking](../../tools/bake/tile_build.py) shares each box sweep between pathing and sight while
keeping their flags and ramp exceptions separate. Both modes use this through the usual Build commands.
For optional diagnostic counts, set `XCOM_COUNT_SWEEPS=1` before the build and read the
[phase report](../../tools/bake/profile_build.py).

The tile, ladder and native world checks passed, including [comparisons with separate queries and
fresh projections](../../tools/bake/tests/test_tile_rule.py). A sample of 1,536 positions gave the same
floor positions, flags and cover flags as the original code. The sample measures just the two tile passes.
