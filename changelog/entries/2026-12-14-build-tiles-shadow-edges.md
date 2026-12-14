### Group tile queries and reduce shadow edge searches

[Large tile rebuilds](../../tools/bake/start_tiles.py) batch independent [box and floor checks](../../tools/bake/tile_batch.py)
per solid and keep [tile order](../../tools/bake/tile_build.py) for standing room and cover. Ties, steep
surfaces, triangles in floor traces and possible ramp rejections keep the ordered tests.
[Neighbouring marks](../../tools/bake/diagonal_keep.py) share first-pass results. [Still boxes](../../tools/bake/tile_world.py)
need no entry time. [Lighting](../../tools/bake/relight.py) stops testing distances once all samples are in reach.
[Shadow edges](../../tools/bake/shadowmaps.py) use a nearest neighbour only when unambiguous and in range,
otherwise comparing candidates inside the original window in raster order.

Checked 53 bake tests including [grouped against individual queries](../../tools/bake/tests/test_tile_rule.py)
and [shadow ties and seams](../../tools/bake/tests/test_shadowmaps.py). The before and after tile plans for a
123,816-tile grid matched. Repository checks run, no in-game check. Agents use the same `mapmaker build`
command and verify with `mapmaker check build`. No option or discovery change.
