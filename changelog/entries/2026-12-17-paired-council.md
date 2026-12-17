### Use a single edited layout for compatible Council missions

[Map → Missions](../../tools/viewer/web/clear_map.js) offers seven optional
Council missions across [five layouts](../../tools/viewer/council_pairs.py).
On Research Outpost Redux choose Rescue Dr. Marazuki and Asset Recovery
without duplicating the map. Prepare again for [export 63](../../tools/viewer/export.py).
Existing projects keep their mission numbers and choices.
[Landing zones](../../tools/viewer/web/zones_wiring.js) separate the rescue
start from its fixed exit. [Build](../../tools/editor/build.py) gives Assault
its own flight when needed and [the compiler](../../tools/editor/stream_edits.py)
keeps a single squad start in each mission. A [tag change](../../tools/bake/native_copy.py)
alone can now build. [Install](../../tools/viewer/installs.py) and
[pack export](../../tools/viewer/manager.py) use Replace and check the
original records. The [classic installer](../../tools/viewer/pack_scripts.py)
switches only the chosen missions on the other map.

Agents can run [`mapmaker features <key> council --json`](../../tools/mapmaking/map_features.py)
and use the [missions operation](../../tools/mapmaking/change_missions.py).
The [shipped skill](../../tools/mapmaking/skill/references/missions.md) and
[guide](../../tools/release/guide/guide.html#missions) describe selection and verification.

Checked the browser on all three Rescue layouts, including landing ticks, undo
and reopening, and read back all seven missions in a combined pack.
[EXP-177](../../research/experiments/EXP-177-paired-council.md) records two
console-assisted LWR campaign victories and a cutaway check on the
[newly editable Outpost building](2026-12-17-outpost-floor-boxes.md).
Targeted editor, viewer, Node, mapmaking, bake, release and repository checks
cover the change. Other layouts and plain Enemy Within were checked offline.
A custom Truck Stop start uses a [separate rope flight](../../tools/editor/rope_intro.py).
