### Check new buildings before reporting a copy outside every floor

[The compiler](../../tools/editor/compiler.py) passes copy labels to the [floor checks](../../tools/editor/floor_edits.py).
The missing-floor note now waits for all accepted project buildings, preserving attribution and order
for real misses. [The writer](../../tools/bake/buildings.py) and diagnostics share
[the floor rules](../../tools/upk/floor_listing.py), including source inclusions and exclusions.
The [buildings reference](../../tools/mapmaking/skill/references/buildings.md) describes how to check the result.

[Compiler tests](../../tools/editor/tests/test_compiler.py) cover moves, copies, invalid boxes, the top
margin, the contact tolerance, forced listings and saved exclusions. The
[mapmaker command test](../../tools/mapmaking/tests/test_map_runs.py) checks the run's compile report.
In a staged workspace, `mapmaker compile <key> --json` kept the outside copy's note and dropped the
inside copy's. The reopened Quick and baked Bar packages listed only the inside copy in the Hut. The floor check also
reported a stock sign listed on two floors, confirmed in the original export.
Removed KB-52 from the [open register](../../KNOWN-BUGS.md). No game was started.
