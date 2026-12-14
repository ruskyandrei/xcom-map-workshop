### Check half and full cover along rock faces

The [map-making skill](../../tools/mapmaking/skill/references/cover-audit.md) now checks the shield
grade across a soldier's width and along a continuous face. A tall outcrop can give half cover where
the middle of a tile misses its upper slope. The two private Red Cut Quarry projects use taller
collision on those faces and retain the low shelves, drawing and footprint.

Agents can find `shell-collision` in `mapmaker patch apply --help` and the
[change list example](../../tools/mapmaking/skill/references/editing-a-project.md). The
[operation](../../tools/mapmaking/change_lists.py) replaces the collision record of an existing
made shape. It [checks the complete shape](../../tools/mapmaking/change_things.py) before saving.
The [command tests](../../tools/mapmaking/tests/test_project_edits.py) check preservation of
unrelated fields and refusal of a bad solid or a target of the wrong kind.

Compared directional cover, movement, sight and roof access on quick builds of both missions.
The wider checks still flag existing prop overlaps, support, stairs and machinery, a Scout floor
listing and a pit-side ladder descent. Lighting and the in-game shield display still need a game check.
