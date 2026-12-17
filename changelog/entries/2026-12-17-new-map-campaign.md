### New map in an LWR campaign

[EXP-174](../../research/experiments/EXP-174-relay-yard-campaign.md) verified a 63 × 63
Abduction map in rotation, its Rope landing, a turn-two save and reload, continued combat
and a return to HQ with the advertised reward. LWR generated the sites and selected the map.
On a second copy of the save the lab command defeated the aliens to exercise victory and
debrief. An unaided win, other sizes in campaigns and evacuation remain untested.

Removed the blanket experimental warning from [New map](../../tools/viewer/web/index.html),
[Map settings](../../tools/viewer/web/identity_settings.js), [Build](../../tools/viewer/web/build_options.js),
[the manager](../../tools/viewer/manager.py), [build instructions](../../tools/editor/build.py)
and the [guide](../../tools/release/guide/guide.html). Existing name conflicts and older-save
warnings still apply. [Source recovery](../../tools/viewer/new_map.py) recognizes both previous
metadata formats without rewriting them.

Agents can use [the installed skill](../../tools/mapmaking/skill/references/base-map.md) and
[`mapmaker blank --help`](../../tools/mapmaking/blank_maps.py). Preview, creation and resumed
creation report landing guidance as a note. Checked the [CLI and workspace handoff](../../tools/mapmaking/tests/test_blank_workspace.py)
on real local packages, [older source recovery](../../tools/viewer/tests/test_new_map.py),
[build messages](../../tools/viewer/tests/build_options_test.mjs), generated instructions,
project listings, skill examples and packaged help.
