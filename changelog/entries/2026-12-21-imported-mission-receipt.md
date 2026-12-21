### Match prepared imports to the records and files that produced them

Removed KB-221 ([F-1031](../../research/findings-register.md#toolchain)). The
[exporter](../../tools/viewer/export.py) now verifies ordered mission lines, streamed packages
and adjacent texture caches before publishing a receipt alongside an imported scene. The
[catalogue](../../tools/viewer/catalogue.py), [running editor](../../tools/viewer/exports.py)
and [compiler](../../tools/editor/compiler.py) check the receipt alongside the package and
exporter version. Original maps and New map recipes keep their existing selection rules.

An older import without a receipt needs preparation once. Agents can check `mapmaker maps`
and run `mapmaker prepare <map>` as described in the [installed skill](../../tools/mapmaking/skill/references/published-projects.md).
[Viewer checks](../../tools/viewer/tests/test_export_freshness.py) cover reimport, changed
records and companions, publication, unchanged reuse and reopening the catalogue.
[Agent checks](../../tools/mapmaking/tests/test_game_scene.py) cover the direct and project-bound
readers. Checked offline with synthetic maps, without launching the game.
