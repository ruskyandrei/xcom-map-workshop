### Check the map source before making an export available

The [export runner](../../tools/viewer/exports.py) checks the package and imported mission records
again after preparation. If the package changed, the map uses a matching cached generation or
needs preparation again. Refreshing the map list retries a temporary read failure. Cancelled and
superseded jobs cannot replace the selected map or prune it. Removed KB-216
([F-1026](../../research/findings-register.md#toolchain)).

The command and package now come from [one source lookup](../../tools/viewer/map_sources.py).
Starting an imported map in a simulated job read its library entry once, down from four times.
The [CLI](../../tools/viewer/viewer.py) supplies the records file so the
[exporter](../../tools/viewer/export.py) can check it before publishing the generation on disk.
This protects preparation. The cache format is unchanged and does not monitor later edits to
the records file alone.

The [freshness tests](../../tools/viewer/tests/test_export_freshness.py) used temporary files,
controlled job completion and a synthetic map export reopened from cache. Checked 61 viewer
tests including pruning, cancellation and imported maps. Agents still use `mapmaker maps` and
`mapmaker prepare <map>`. The 30 [mapmaking checks](../../tools/mapmaking/tests/test_game_scene.py)
included both commands against a stand-in editor.
