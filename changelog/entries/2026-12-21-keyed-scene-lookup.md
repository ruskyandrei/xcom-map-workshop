### Open the requested prepared map without reading unrelated layouts

The [workspace reader](../../tools/mapmaking/game_scene.py) and
[compiler](../../tools/editor/compiler.py) share a [catalogue lookup](../../tools/viewer/catalogue.py).
It ranks candidate folders for one map, checks the full digest and receipt, and passes the
selected scene through without parsing it again. Pinned project versions retain their priority.

Agents use the same `mapmaker prepare <map>` and scene commands. This changes read cost
without adding an operation or changing discovery. [Offline tests](../../tools/mapmaking/tests/test_game_scene.py)
checked one target read beside an unrelated malformed layout, hash-prefix collisions, case,
replacement, missing inputs and [project version selection](../../tools/editor/tests/test_compiler.py).
