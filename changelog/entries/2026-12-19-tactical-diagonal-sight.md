### Tactical Preview checks sight at diagonal cover

The [shot query](../../tools/bake/tile_pair.py) used to return Unknown for both sight and
shot whenever either grounded tile carried the diagonal flag. It now tests the standing
ray and available leans in both directions. A flag with no covered face leaves the tile open.
[Sight](../../tools/bake/tile_sight.py) uses the adjacent eye tile and the face's original
mask. [Flanking](../../tools/bake/tile_flank.py) uses the full lateral vector described in
the [sight notes](../../research/native/line-of-sight.md).

The [command help](../../tools/mapmaking/tactical_commands.py) and shipped
[cover audit](../../tools/mapmaking/skill/references/cover-audit.md) explain how to check a
shot with `mapmaker tactical pair` and `--both-directions`. The
[command test](../../tools/mapmaking/tests/test_build_checks.py),
[pair and scan cases](../../tools/bake/tests/test_tactical_tiles.py) and
[source masks](../../tools/bake/tests/test_tile_sight.py) cover the regression.
On the original Farm and Dirt Road Scout maps, 32 pairs that previously gave Unknown
now gave 18 high cover, 12 flanking and 2 blocked shots towards the diagonal tiles.
These are intact-map predictions. No live battle was run.

The [preview](../../tools/viewer/web/tactical_wiring.js) now requests an original map by
catalogue ID so a difference in package name capitalization no longer triggers a stale
export warning. The [browser check](../../tools/viewer/tests/browser_tactical.py) opens
the Farm original and checks high cover and flanking at the same diagonal tile.
