### Restore a matching import after a restart and refresh changed mission labels

When a map was removed before the editor restarted, [Import](../../tools/viewer/map_import.py) can now recover
its own [cached scene](../../tools/viewer/catalogue.py) on reimport. It checks the package and the full import
receipt and reports an older exporter the same way the map list does. [Source lookup](../../tools/viewer/map_sources.py)
tries the named folder first. [Live checks](../../tools/viewer/exports.py) refresh the missions and groups when
the records change, including while a replacement scene is pending. These checks serve the existing `mapmaker maps`
and `mapmaker prepare` commands, with no new options or recovery steps.

The [freshness tests](../../tools/viewer/tests/test_export_freshness.py) check a restart during removal, reuse of
an earlier matching mission, a display change and replacement of a game-supplied landing stream. The
[import test](../../tools/viewer/tests/test_map_import.py) copies a package from a synthetic game under a free name
without changing the original files. The [prepare command test](../../tools/mapmaking/tests/test_game_scene.py)
checks the actor-list warning on a real library entry and receipt using a stand-in editor client. Targeted
viewer, mapmaking, editor, UPK and repository checks used scratch data. No live server or game check.
