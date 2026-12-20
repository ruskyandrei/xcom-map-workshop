### Restore omitted walls to a building's cutaway

A copied wall with collision can inherit an empty floor list from its original building.
The [Flags panel](../../tools/viewer/web/flags_panel.js) now offers **Hides with its building's floor**
for those pieces. The [preview](../../tools/viewer/web/floor_listings.js) honours explicit inclusion
like the Build, and the [compiler note](../../tools/editor/floor_edits.py) explains when it helps.

Agents can find `flags.hidesWithFloor` in [patch apply help](../../tools/mapmaking/change_lists.py),
[set or clear it](../../tools/mapmaking/change_ops.py) and [inspect the request](../../tools/mapmaking/project_view.py).
The [building guide](../../tools/mapmaking/skill/references/buildings.md) explains how to verify the floor
in a fresh build. The setting leaves movement, cover and existing floor memberships alone.

Checked the [patch round trip](../../tools/mapmaking/tests/test_project_edits.py), skill, compiler and repository
tests, [browser selection and undo](../../tools/viewer/tests/browser_editing.py), and a copied trailer wall
on two variants. Both quick builds and the reopened preview list it on the intended floor.
The game camera's cutaway was not tested in battle.
