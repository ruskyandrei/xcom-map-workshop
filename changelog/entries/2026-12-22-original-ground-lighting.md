### Correct lighting on original LWR starter grass

[Build](../../tools/editor/build.py) now gives intact, unassigned starter planes a
[private drawing mesh](../../tools/bake/starter_draw.py) using the same top lightmap inset
as the painted surface. A [fresh bake](../../tools/bake/relight.py) fills the
[sampled border](../../tools/bake/starter_lighting.py) from the top. The
[light export](../../tools/viewer/build_light.py) carries the rounded chart corners to the
[Game view](../../tools/viewer/web/baked_rules.js). Independent review caught stale lighting
on resize. The corrected preview returned to live lighting on crop and to the bake on restore.
Assignment, undo, redo, look changes and Restore original passed at 1280, 1024 and 800 pixels
including a short window.

The [ground reference](../../tools/mapmaking/skill/references/ground.md),
[guide](../../tools/release/guide/guide.html) and [release draft](../../tools/release/notes/1.0.0.md)
cover the corrections and remaining limits. In a staged editor, `mapmaker paint inspect <key> starter:ground --json`
confirmed no assignment. Reopened Quick and midday builds with `mapmaker check build <key> --only start ladders`.
Both reached all 2,430 stops. The [workspace test](../../tools/mapmaking/tests/test_blank_workspace.py)
checks the collision body and unchanged drawing data. The [release check](../../tools/release/tests/test_release.py)
covers the new modules. Focused lighting, preview, paint, skill and repository checks passed.

[EXP-235](../../research/experiments/EXP-235-release-fix-checks.md) records matching unshadowed samples
and unchanged world data. KB-208 remains open for in-game shadow checks and plain EW verification.
No new build was installed in the game.
