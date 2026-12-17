### Keep mission levels and landing intros when a map omits the quotes

The [map record reader](../../tools/viewer/mapsini.py) reads, replaces and removes
quoted and bare stream names in the same record. [Import](../../tools/viewer/map_import.py),
[Build](../../tools/editor/build.py), [Play](../../tools/viewer/installs.py) and
[pack export](../../tools/viewer/manager.py) use it, as do the lab's
[test slot](../../tools/bake/deploy_fixture.py) and [installer](../../tools/lab/lab_install.py).
The [map list](../../tools/viewer/maplist.py) and [pack installer](../../tools/viewer/pack_scripts.py)
also recognise bare map names in Enemy Within. Newly visible records follow existing
ones so projects keep their mission numbers. Affected builds require
[export 60](../../tools/viewer/export.py). Prepare the map again, rebuild the variant
and export a fresh pack. An existing ZIP keeps its old intro.

Removed KB-102 from [known bugs](../../KNOWN-BUGS.md). See F-415 in the
[findings register](../../research/findings-register.md) and
[EXP-168](../../research/experiments/EXP-168-research-outpost-extraction.md).
Checked all 514 live records across two game configurations and four packs against
the pack reader. The [script check](../../tools/viewer/tests/test_kismet_talk.py)
now covers 48 mission levels, including Research Outpost's extraction by name.
In the isolated game a replacement pack built by the editor played
the Research Outpost extraction intro, completed the tactical autosave and reached
turn one with the edited radar in place. Other maps were checked offline.

Agents can check which original missions use an EXALT level in `baseMissions` with
`mapmaker features <key> exalt --json`. The [command help](../../tools/mapmaking/map_features.py)
and [mission guide](../../tools/mapmaking/skill/references/missions.md) describe it.
The [command test](../../tools/mapmaking/tests/test_project_edits.py) distinguishes
a kept extraction level from a donor. Targeted viewer, editor, mapmaking, bake and
repository tests cover the change.
