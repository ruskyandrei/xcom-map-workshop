### Align pieces to the floor or ceiling

In maps and prefabs the [piece panel](../../tools/viewer/web/index.html) now has one **Align to** menu.
**Floor** (End) lowers the selection and **Ceiling** raises it. The [move](../../tools/viewer/web/align.js)
keeps angles and spacing, ignores Snap and takes one undo step. The [triangle test](../../tools/viewer/web/surface_drop.js)
uses the first [visible mesh](../../tools/viewer/web/drop_mesh.js) in that direction. Open sky leaves the
selection and history alone. A fixture can lift off a flat floor. If a slope or intersection blocks the
start, move clear first. Light markers alone have no mesh.

Agents can find `mapmaker drop --ceiling` in [drop help](../../tools/mapmaking/surface_drop.py) and the
[placement skill](../../tools/mapmaking/skill/references/placement.md#what-holds-it-up). Preview with
`--dry-run --json` and check the selection, target and distance. [Command tests](../../tools/mapmaking/tests/test_surface_drop.py)
cover stale pages, drafts and groups. The [saved workspace check](../../tools/mapmaking/tests/test_page_steps.py)
verified preview, both moves, repeat and no-hit revisions on a map and a prefab.

Checked [triangle contacts](../../tools/viewer/tests/surface_drop_test.mjs), the page API, Align and
[browser behavior](../../tools/viewer/tests/browser_drop_surface.py), including cutaways, undo and redo.
An independent reviewer compared the panels and tried both editors at widths of 1280, 1024 and 800,
including a short window. Fixed and rechecked [Shift+Tab dismissal](../../tools/viewer/web/popups.js)
and [keyboard tips](../../tools/viewer/web/panel_layout.js) covering the other choice. Refreshed the
[guide](../../tools/release/guide/guide.html#align-to) and its [two numbered panels](../../tools/release/guide/take_shots.py).
The existing release archive is unchanged. Changed page modules passed the names check. The wider check
still flags an existing reference to `innerWidth` in [material preview](../../tools/viewer/web/material_preview.js).
This changes editor placement only. No battle was run.
