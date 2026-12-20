### Made shapes hide with the building floors their own meshes touch

Fixed KB-201 and removed it from [Known bugs](../../KNOWN-BUGS.md). Each structure in an original, edited or new
building now takes its own bounds and collision into the [Build](../../tools/bake/native_copy.py). The
[building editor](../../tools/bake/buildings.py) leaves the donor's saved floor choice on the donor. A ground-role
shape stays off all floor lists. The [cutaway](../../tools/viewer/web/floor_listings.js) and
[Flags panel](../../tools/viewer/web/flags_panel.js) use the [same eligibility rule](../../tools/viewer/web/floors.js).
The [compiler](../../tools/editor/compiler.py) checks a structure's own collision for its warning and passes an
explicit request to hide to every mesh of a split shape.

An agent can find `hides=True` for a structure without collision in `mapmaker api shell`, the
[shapes reference](../../tools/mapmaking/skill/references/shapes.md) and the [floor check](../../tools/mapmaking/build_checks.py).
[Map generators](../../tools/mapmaking/map_doc.py) now accept the same keyword as prefabs. Verify with
`mapmaker check build <key> --only floors`.

The [package test](../../tools/bake/tests/test_shell_build.py) read back the Bar's edited building. A plate that
inherited floor 2 now gets floor 1, and a non-colliding plate outside another building no longer hides with it.
The [page test](../../tools/viewer/tests/floor_listings_test.mjs) reproduced the wrong floor before the fix too.
[Compiler](../../tools/editor/tests/test_compiler_generated.py), [generator](../../tools/mapmaking/tests/test_map_doc.py)
and [advice tests](../../tools/mapmaking/tests/test_build_checks.py) cover the flag from record to native copy.
Focused checks passed in bake, editor, mapmaking and Node. The game's cutaway was not exercised.
