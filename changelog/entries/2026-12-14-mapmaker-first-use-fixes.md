### Map maker: what the worked example's making found

The freight yard was made by an agent with only the shipped workspace and skill. What it had to work round, or was
told wrongly, is fixed in the commands and said in the skill; the example's helpers that did the tools' work are gone.

- [map_doc.py](../../tools/mapmaking/map_doc.py): `d.like` (a copy standing as its map has it, moved by any amount),
  `d.move_base` (one of the base map's own things moved instead of deleted, as the editor's move records it) and
  `d.spawns`. `mapmaker scene left` ([scene_study.py](../../tools/mapmaking/scene_study.py)) lists the base's pods,
  Meld and drop-in points as kept, moved or deleted, with their tiles; the compile's summary counts the base's
  records the project changes ([map_runs.py](../../tools/mapmaking/map_runs.py)).
- [page_steps.py](../../tools/mapmaking/page_steps.py), [prefab_commands.py](../../tools/mapmaking/prefab_commands.py):
  - `prefab from-building` puts height 0 at the building's own ground, the level most of the map's floor tiles round
    it are on, so a paste on a map's ground stands on it (`--keep-height` for the grid bottom, as before); `--cursor`
    makes its floors the cursor's; `--replace` saves over the prefab of that name; `prefab delete` takes one out of
    the workspace's library.
  - `prefab list` and the answers count pieces and lights apart and give the revision. A command's Next line quotes
    a name with a space.
  - `prefab check` notes in one line the pieces whose feet go a little under the prefab's ground, as the game's
    walls and crates stand, where it listed each to judge.
- [map_settings.py](../../tools/mapmaking/map_settings.py): `settings time` and `settings sound` write what they set
  into the map's base as well, so every later generation keeps it, and that save is no change by hand.
- [map_runs.py](../../tools/mapmaking/map_runs.py): a run a generation did not write (a setting, a paste) reads the
  tags, boxes and intent of the newest generation before it; the project and play checks use it.
- [map_pictures.py](../../tools/mapmaking/map_pictures.py): the overview's markers stand where the project moved
  the base's spawn points, and leave out the deleted ones.
- [piece_sources.py](../../tools/mapmaking/piece_sources.py): a piece taken from another map than the one preferred
  is said (`sources resolve --prefer`, and a note on the generation).
- [cover_checks.py](../../tools/mapmaking/cover_checks.py): built pieces are matched to their records by place, whole
  turn and mesh, so pieces sharing a pivot are told apart (a door and its frame); a side tile counts only where the
  piece stands before it; `check cover --prefab` reads the prefab's own pieces and names them as the prefab does; on
  a map, a pasted prefab's pieces are left to the prefab's own audit, which the answer names.
- [project_checks.py](../../tools/mapmaking/project_checks.py): a floating piece that came with a pasted prefab is
  to judge, not a fault; groups are listed only when they are not one thing.
- [shape_commands.py](../../tools/mapmaking/shape_commands.py): `shapes check --deck` takes the project's names and
  finds the built ones.
- [prefab_stage.py](../../tools/editor/prefab_stage.py): the prefab test's stage keeps a building's cursor floors
  (it dropped them, so a prefab that had them was still warned of `building-cursor` in its own check and test).
- [test_skill_texts.py](../../tools/mapmaking/tests/test_skill_texts.py) refuses a `|` inside a quoted word of a
  shown command (the launcher can't pass one);
  [test_workspace.py](../../tools/mapmaking/tests/test_workspace.py) holds the examples a workspace gets.
- The skill ([SKILL.md](../../tools/mapmaking/skill/SKILL.md), [prefabs](../../tools/mapmaking/skill/references/prefabs.md),
  [placement](../../tools/mapmaking/skill/references/placement.md),
  [buildings](../../tools/mapmaking/skill/references/buildings.md)) and the example
  ([README](../../tools/mapmaking/examples/freight-yard/README.md)) say all of this as built.

Checked: the example's walk-through run again from a fresh workspace, every command as written (about ten minutes):
the compile, the quick and the baked build, and the project, build, cover, play and size checks all pass, both
prefabs' own checks and cover audits pass, and the settings survive both generations. Only the shape check still
ends as failed, on the game boxcar's own roof, which the walk-through answers. A second capture (a pier's site
office) stood on its ground with its roof reached. The `mapmaking`, `repo` and `release` suites, and the `editor`
suite's prefab stage tests.

Known gaps: not seen in the game.
