### A piece in an edited map building is listed on maps with no floor entry to copy (KB-29 fixed)

The Build no longer stops with `no floor entry of the right shape to list <n> with` (KB-29, F-234; reports on
Act1_IntroLevel, where a body stood in the bus stop the projects moved). To list a piece in a building floor by the
game editor's rule, the Build copied a floor entry of the map's, from a template building or the edited building's
own entries, and stopped when neither had one of the shape the piece needs. It now writes the entry from its fields:
a building floor's entry is one of two shapes on every installed map (a ResidentActor, and for a piece cut down a
CutdownFloor too), and the written bytes equal every saved entry of the install's maps.

- **The writer**: `floor_entry(g, actor, cut)` beside the entry's reader and copier in native_copy.py; it adds the
  name `CutdownFloor` to a map that saves no cut-down entry (TempleShip and four others).
- **Its callers**: `buildings.edit` (a piece of an edited map building that the rule lists and the map saved no entry
  for) and `native_copy.list_made_walls` (a wall made from numbers in the map's unedited buildings, which no longer
  looks for a template). `buildings.rule_entry` and its error are gone: no piece is left that can't be listed.
  `buildings.edit` looks for its template building only when a new floor needs one, not on every Build that edits a
  building.
- Where: [native_copy.py](../../tools/bake/native_copy.py), [buildings.py](../../tools/bake/buildings.py);
  [KNOWN-BUGS.md](../../KNOWN-BUGS.md) (KB-29 taken out) and
  [findings-register.md](../../research/findings-register.md) (F-234 fixed, with the entry's two shapes).
- Checked: [test_building_edits.py](../../tools/bake/tests/test_building_edits.py): Act1_IntroLevel's bus stop edited
  with a copy of one of the map's colliding pieces in floor 0 builds and reads back listed (it stopped before), the
  large building byte for byte; a made wall in the unedited bus stop is listed; the writer equals every entry of
  URB_Bar's buildings; a cut-down entry on TempleShip reads back; with the install tests, every saved entry of every
  installed map equals the writer's bytes. Both reported projects, with their pieces put back where the reports had
  them, build with `build.py --quick` and list the pieces in the bus stop, where main stops.
- Known gaps: the buildings made from nothing (`buildings.floor_bytes`) still clone the template's entries, which
  every map with a template has. An edited map building that saves no floors would still not be edited, but the
  compiler keeps such a building fixed ("it has no floors"), so no project reaches it.
