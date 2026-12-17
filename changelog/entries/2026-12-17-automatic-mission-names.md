### Remove Map title and generate mission names automatically

[New map](../../tools/viewer/web/new_map.js) and
[Map settings](../../tools/viewer/web/identity_settings.js) no longer ask for a title.
The preview uses the project's mission records. Older independent projects keep the title
already embedded in their record names when changing other settings. [Reset all](../../tools/viewer/web/delete_reset.js)
also keeps it on New maps. Switching to Variant still restores the source naming rules.
The [guide](../../tools/release/guide/guide.html#map-identity) distinguishes mission names from
the LWR loadout description.

Agents can inspect generated names with [mapmaker blank](../../tools/mapmaking/blank_maps.py)
or [mapmaker settings identity](../../tools/mapmaking/identity_settings.py) and `--preview`.
The [shipped skill](../../tools/mapmaking/skill/references/base-map.md) uses automatic names.
Existing scripts can still pass the old options, which are hidden from normal help.

The [browser check](../../tools/viewer/tests/browser_new_map.py) checked both dialogs, new
project creation, editing previously titled projects, reset, undo, Save as and reopening.
The [command tests](../../tools/mapmaking/tests/test_identity_settings.py) checked help,
previews and edits to a generator's saved identity. Also checked the editor API names,
JavaScript bindings, project state and record compatibility. No game files were changed.
