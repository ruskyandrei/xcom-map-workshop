### See the actor type and what remains after destruction before placing a piece

The Add panel shows the exact actor class beneath each piece name in
[This map and This prefab](../../tools/viewer/web/pieces.js) and
[All maps](../../tools/viewer/web/library.js), in the list and on expanded cards.
[Filters & sort](../../tools/viewer/web/index.html) can narrow results by class and by what
remains when the main prop is destroyed. A replacement mesh reads **Leaves wreckage**,
a hidden prop **Disappears**, and an unresolved result **Unknown**. These describe the
main actor's appearance. Flying particles, collision and cover are separate.

The [library scan](../../tools/viewer/library_scan.py) reads the
[destroyed state](../../tools/viewer/prop_looks.py) of the [chosen source](../../tools/viewer/library_index.py).
Older indexes still work and offer Refresh. A scan across 156 maps succeeded and retained
every previous recipe key. The live filters matched the refreshed index and an older index
showed uncertain results until refresh.

Agents can find `--actor-class` and `--after-destruction wreckage|gone|unknown` through
[`mapmaker library --help`](../../tools/mapmaking/game_scene.py),
[`mapmaker scene pieces --help`](../../tools/mapmaking/scene_study.py) and the
[shipped piece guide](../../tools/mapmaking/skill/references/pieces.md).
`mapmaker prepare --refresh-library` updates older workspace indexes.
[Library](../../tools/mapmaking/tests/test_game_scene.py) and
[scene](../../tools/mapmaking/tests/test_scene_study.py) command tests checked filtering and JSON.

Independent review covered map and prefab lists, cards, matching and empty results,
keyboard and pointer use, chip removal, placement and scrolling at widths of 1280, 1024
and 800 pixels. Rechecked wider class fields, compact summaries, visible remove buttons
and keyboard focus above the footer in a short window. Before and after pictures stay private.
The [browser checks](../../tools/viewer/tests/browser_library.py) exercise both filters,
placement, saving, reopening and quick builds. They now measure row heights, open the
relevant folds and read prefab contents from the tooltip. Targeted viewer, mapmaking,
JavaScript, release and repository checks passed. No battle rules changed.
