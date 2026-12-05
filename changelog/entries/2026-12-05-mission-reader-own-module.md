### The mission reader in a module of its own

A mission level's objects and the bomb's donor level are read by
[mission_metadata.py](../../tools/viewer/mission_metadata.py) (`mission_objects`, `donor_objects`, the classes and
parts they know), moved out of [scene_metadata.py](../../tools/viewer/scene_metadata.py), which keeps the spawn
reader they build on (`SpawnReader`, the unit types). The EXALT missions plan adds to the mission reader, and
scene_metadata.py was near its guideline size. [export.py](../../tools/viewer/export.py) and the tests import it from
there; [ARCHITECTURE.md](../../ARCHITECTURE.md) names it. Nothing else changed.

Checked: `tools/repo/moved_code.py` finds both functions the same as before; the viewer tests of the mission objects
and streams (`test_spawn_metadata.py`, `test_streams.py`) and the bake test of the stream copy pass.
