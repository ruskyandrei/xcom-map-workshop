### Restore ground, split blockers and copy mission reinforcements

[Map generators](../../tools/mapmaking/map_doc.py) can restore selected base pieces.
[Change lists](../../tools/mapmaking/change_lists.py) gain cover-split and exalt-copy.
[Prefab generators](../../tools/mapmaking/prefab_doc.py) validate cover before adding a piece.
See mapmaker api restore_base, mapmaker patch apply --help and the shipped
[editing](../../tools/mapmaking/skill/references/editing-a-project.md) and
[mission](../../tools/mapmaking/skill/references/features.md) examples.

Checked fractional and snapped cuts, rejected changes, mission templates, restored pieces,
map and prefab cover, skill examples and the repository suite. The browser and change lists
share [pod cases](../../tools/mapmaking/tests/pod_copy_cases.json). Mission events still need a battle.
