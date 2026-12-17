### Add UFO and Council bomb missions to New maps and choose the LWR loadout description

- [Missions](../../tools/viewer/web/clear_map.js) now offers all seven Workshop kinds on LWR
  New maps, including existing projects. The [record planner](../../tools/viewer/map_identity.py)
  supplies the ship words and bomb marker. The [compiler](../../tools/editor/mission_edits.py)
  checks for a UFO building inside the grid and the LWR bomb level with its linked actors.
  [Build](../../tools/editor/build.py), [Play and install](../../tools/viewer/installs.py) and
  [packs](../../tools/viewer/manager.py) check the mission records and selected game.
- [Map settings](../../tools/viewer/web/identity_settings.js) previews ten built-in descriptions
  from the [local strategy text](../../tools/viewer/loadout_areas.py) for variants and independent
  maps. Mission default keeps the original names. A chosen area changes the ending of every mission
  name. Use Additional. Replace can keep an original name, and older campaigns may need the old build.
- The [installed guide](../../tools/release/guide/guide.html#map-identity) and
  [skill](../../tools/mapmaking/skill/references/base-map.md) point to
  [mapmaker settings identity](../../tools/mapmaking/identity_settings.py) with
  `--loadout-area railway --preview`, `--loadout-area default`, and
  [the generator API](../../tools/mapmaking/map_doc.py) for `loadoutArea`.
  The [workspace check](../../tools/mapmaking/tests/test_blank_workspace.py) covers generation,
  Quick Build, publish, fetch and put. The [browser check](../../tools/viewer/tests/browser_new_map.py)
  covers placing a UFO building, selecting both ships, the bomb, default and explicit descriptions,
  undo, saving and reopening.
- Checked with targeted viewer, editor, mapmaking and JavaScript tests, mixed Quick Builds and all
  70 combinations in read-only previews. [EXP-176](../../research/experiments/EXP-176-new-map-loadout.md)
  records Railway on the LWR squad screen. The live check covered an Abduction. Other mission types
  were checked outside battle. Story missions still rely on their original scripts.
