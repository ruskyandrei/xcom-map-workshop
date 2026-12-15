### Verify original maps and prefab stages and capture the displayed shot

[The preview reader](../../tools/viewer/tactical_source.py) verifies untouched originals and rechecks
the saved prefab against the private stage. [Prepare quick stage](../../tools/viewer/web/tactical_wiring.js)
leaves launch to the user. Ctrl+wheel steps through the floors under the pointer. The [guide](../../tools/release/guide/guide.html#tactical)
covers both tasks. The [shipped skill](../../tools/mapmaking/skill/SKILL.md) and check help lead to
[mapmaker tactical](../../tools/mapmaking/tactical_commands.py). Use --overlay on tile or pair for
an explicit workspace capture. A pair capture compares the displayed answer with the command.

Checked the staged launcher on a fresh workspace and an update, an original map, a real saved
project and a quick prefab test. Browser checks covered the views and API, no automatic launch
on preview preparation, repeated switches, the bridge, a scan and both route directions.
At widths 800, 1024 and 1280 the choices remained accessible. Page names, targeted suites,
repo and release checks passed. A quick and baked build of identical saved bytes gave the same
grid, floors, links, flags and cover. One quick build took 1.33 s to prepare locally and a warm
pair took 17.4 ms at the 95th percentile over 24 service calls. The warm level took 15 ms
including JSON encoding. These measurements exclude rendering. A newer saved revision than
the available baked package was refused. See [battle limits](../../research/experiments/EXP-166-tactical-preview.md).
