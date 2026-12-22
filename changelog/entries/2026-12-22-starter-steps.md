### Reconnect isolated starter tiles before the spawn check

[Build](../../tools/editor/build.py) now calls [starter routes](../../tools/bake/starter_routes.py)
on the staged New map before compression. Only ordinary two-way steps touching an isolated original
stop can be appended. The [tile writer](../../tools/bake/start_tiles.py) leaves all other fields alone.
Removed KB-209 from the [open register](../../KNOWN-BUGS.md).

The [ground reference](../../tools/mapmaking/skill/references/ground.md) points to
`mapmaker check build <key> --only start`. Verified with [tile tests](../../tools/bake/tests/test_start_tiles.py)
and [workspace tests](../../tools/mapmaking/tests/test_blank_workspace.py) on untouched and replaced
ground. Reopened Quick and baked packages. The 45 × 54 grid gained 214 steps in 52 records,
a crop through the affected tiles gained 40 in 12, and repeat passes wrote none. All stops
were reachable on five sizes. This verifies stored routes only. Deployment remains a battle check.
