### Keep the red playable boundary on built maps

The [compiler](../../tools/editor/build.py) now [bakes the perimeter](../../tools/bake/playable_border.py)
with the [startup tile and link rules](../../tools/bake/start_tiles.py)
and [fits the startup volumes](../../tools/bake/border_volumes.py) around it.
Resized grids lose stale marks at their former edges. Removed KB-228 from
the [bug register](../../KNOWN-BUGS.md) and updated [F-1058](../../research/findings-register.md#tiles-cover-and-placement).

The [mapmaking guide](../../tools/mapmaking/skill/references/base-map.md)
and [command help](../../tools/mapmaking/build_checks.py) cover
`mapmaker build <key>` and `mapmaker check build <key> --only start --json`.
Read `data.coverage.tiles.border` for the predicted marks by layer.
Special interactions and ladder endpoints can still need the battle's
rebuild. Streamed levels and later game events can queue additional tiles.

[EXP-245](../../research/experiments/EXP-245-keep-playable-boundary.md)
verified stripes in a baked farm battle, the movement into half cover
and back out, and the turn-one tile records. The existing cover audit
reported the same 90 issues on both packages of the matching revision.
Targeted bake, editor, mapmaking, release and repo tests covered the
volume fit, grid resize, door, ladder, cover, movement, command output
and shipped files. The editor controls and map document are unchanged.
