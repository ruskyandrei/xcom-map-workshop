### A false compile note about pieces in an added building is registered (KB-52, F-290)

Found while a prefab with a building of its own was pasted into a cleared map and built: the compiler notes of every
copy inside a building the project adds that it "stands in no building floor, so no cutaway hides it", and the built
map lists each of them on that building's floors. The note comes from
[floor_edits.py](../../tools/editor/floor_edits.py) (`floor_note`, `floor_at`: the map's own buildings only); the
Build's lists are [buildings.py](../../tools/bake/buildings.py)'s. Nothing is fixed: the bug is entered in
[KNOWN-BUGS.md](../../KNOWN-BUGS.md) as KB-52 and in the
[findings register](../../research/findings-register.md) as F-290, with the fix to make.

Checked: the compile report of the pasted project (78 notes for two copies of the prefab) against the built map's
floors read back with `tools/bake/buildings.py` (rooms' floor and roof's floor of each made building, alike at three
turns); the `repo` suite.
