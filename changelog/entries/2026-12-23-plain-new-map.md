### Start a new map with one untextured ground patch

[New map](../../tools/viewer/new_map.py) uses the [original plane checks](../../tools/bake/starter_surface.py)
to [place one ordinary patch](../../tools/viewer/new_map_ground.py) exactly over the selected grid, with
Floor on and no chosen look. It keeps the landing and sky. Opening a saved map or recovering its source
does not replace existing ground. The normal warning and asphalt fallback apply to builds before Look.
[Map grid](../../tools/viewer/web/map_grid.js), [floor checks](../../tools/editor/floor_edits.py)
and [Build](../../tools/editor/build.py) leave the authored patch alone when the grid changes.
Select it to change its bounds separately.

The [New map dialog](../../tools/viewer/web/index.html) calls the floor an untextured patch.
[Look](../../tools/viewer/web/clipboard.js) keeps the patch's ID. A duplicate gets its own.
The [status](../../tools/viewer/web/piece_status.js) counts the initial replacement as ground.
[Reset all](../../tools/viewer/web/delete_reset.js) restores the original plain patch and supports undo.
Updated the [README](../../README.md), [bundled instructions](../../tools/release/GETTING-STARTED.md),
[guide](../../tools/release/guide/guide.html#new-map) and [release notes](../../tools/release/notes/1.0.0.md).

Agents discover the [patch target](../../tools/mapmaking/blank_maps.py) in `mapmaker blank` and
`mapmaker inspect`. Use `mapmaker paint inspect <key> added:starter-ground` for local coordinates,
`mapmaker api starter_ground` for the [generator helper](../../tools/mapmaking/map_doc.py), or
[patch changes](../../tools/mapmaking/change_things.py) to set a Look and edit the dimensions.
The [shipped ground guide](../../tools/mapmaking/skill/references/ground.md) covers the legacy field too.

The independent [UI review](../../UI-GUIDELINES.md#5-review-every-ui-change) covered four window
sizes. It caught the old plates returning on Reset all, a slight shift after reset and a misleading
count of deleted pieces. Rechecks confirmed the exact initial patch, saved look and paint, a separate
copy, manual handle sizing after growing the grid, scoped undo, a clear extension and the original
controls on a legacy project. The [browser scenario](../../tools/viewer/tests/browser_new_map.py)
also checked shrinking, undo, Save As and reload.

The 871 editor tests, 132 JavaScript files, 40 focused viewer checks and 33 bake checks passed.
All ten [blank workspace cases](../../tools/mapmaking/tests/test_blank_workspace.py) passed across
targeted runs, including a named look with its donor scanned, explicit size changes, initial
movement links, old project recovery and the [skill examples](../../tools/mapmaking/tests/test_skill_texts.py).
See [EXP-240](../../research/experiments/EXP-240-plain-map-ground.md) and
[F-1051](../../research/findings-register.md#toolchain) for the LWR checks.

The following rebuilt 1.0.0 downloads supersede the sizes and checksums in the initial
[release entry](../2026-12.md#release-100-brings-custom-models-breakable-props-ground-paint-and-asset-packs).
Both SHA-256 digests were independently checked.

- `XCOM-Map-Workshop-1.0.0-Setup.exe`, 107,157,365 bytes,
  `cc2f9456d60b8043adae1dfecc09f73814f1e1da4df64ae9953bf30ee1168ed1`
- `XCOM-Map-Workshop-1.0.0.zip`, 164,007,279 bytes,
  `34c3c807940c6f3d63213e9c56a54dcf180f5b06b5c03889ec29b867e4adbcab`

The isolated Inno clean install and upgrade from 0.11.1 matched all 5,741 ZIP files.
The test preserved project and prefab content, history, pictures and both asset locations.
The production installer was built and hashed. The scratch wrappers left out Windows
registration, shortcuts, the shared mutex and launch actions.
All 49 [packaged smoke checks](../../tools/release/smoke_release.py) passed and all 724
tool files compared equal. A fresh installed workspace created a 26 × 34 patch, kept its
size when the grid grew, then explicitly resized it and painted a wood path. The new
29 × 37 build reached all 1,073 destinations in both Quick and baked form. The exported
map deployed six soldiers on the painted patch in LWR 3.00.01.

Not published (ask first).
