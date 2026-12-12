### The kept pieces' key names atomic_files.py

[texture.py](../../tools/viewer/texture.py) loads [atomic_files.py](../../tools/viewer/atomic_files.py) since a donor
map's library pieces keep their folder's files (the entry of the same day), so the relight loads it too, and the list
of the code a kept piece's images depend on ([relight.py](../../tools/bake/relight.py) `TOOL_FILES`) did not name it:
the bake suite's `test_faster_bake.py` `test_the_key_follows_the_code_the_images_depend_on_and_the_release` failed.
The list names it now. A project's kept pieces are worked out again at its next baked Build, as after any change to
the files of that list (the same day's change to export.py, texture.py and mesh.py asks for that already).

Checked: `test_faster_bake.py` in the bake suite (it failed before), and the repo suite.
