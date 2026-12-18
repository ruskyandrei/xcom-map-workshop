### Drop a selection to first contact

In the map editor and prefab builder, choose [Align → Drop to surface](../../tools/viewer/web/align.js)
or press **End**. The selection moves straight down together, keeping its angles, spacing and horizontal
position. This explicit alignment stops between Snap steps and takes one undo. If already touching or
intersecting a surface, or over empty space, it stays put. The [guide](../../tools/release/guide/guide.html#align-to)
shows both controls.

[Scene meshes](../../tools/viewer/web/drop_mesh.js) supply the whole moving shape and the visible portions of
other pieces. A [continuous triangle test](../../tools/viewer/web/surface_drop.js) finds the shortest drop,
including contact between edges. The grid, invisible helpers and hidden pieces give no support. The result
follows the drawn geometry, including open bottoms. Game collision can differ. Nothing tips or rolls.

Agents can find [the command](../../tools/mapmaking/surface_drop.py) through `mapmaker drop --help` and
[the placement skill](../../tools/mapmaking/skill/references/placement.md#what-holds-it-up). Use
`mapmaker drop <key> <piece> --dry-run --json` or `mapmaker drop --prefab <name> <actor> --dry-run --json`
to check the selection and distance. Omit `--dry-run` to apply the move to the workspace copy.

Checked [triangle contacts](../../tools/viewer/tests/surface_drop_test.mjs), [the button, End, cutaways and
undo on both pages](../../tools/viewer/tests/browser_drop_surface.py), and tilted props on a sedan. The
[command tests](../../tools/mapmaking/tests/test_surface_drop.py) cover draft and group protection.
[The headless editor check](../../tools/mapmaking/tests/test_page_steps.py) drops a locked pair onto a
ledge on a saved map and prefab, verifies the saved heights, and checks that preview and a second drop
leave the revision alone. Also checked the page API, Align, the shipped guide, command discovery and
repository rules. No game run.
