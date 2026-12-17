### Checked repeated imports and warned when a map cannot identify removed objects

[Import](../../tools/viewer/map_import.py) now warns when it cannot read the level's active
object list. Removed pieces or lights can then reappear. An empty, readable list stays valid.
[Imported map metadata](../../tools/viewer/map_sources.py) keeps the warning for
[mapmaker prepare](../../tools/mapmaking/game_scene.py). Imports made before this check
have no warning flag. This change leaves their files alone.

Added a [pre-release check](../../tools/mapmaking/tests/test_import_roundtrip.py) using a temporary
workspace and the installed mapmaker commands. A Quick Build of Bar moves one planter, replaces
another and a light, and removes a building. The test imports that build under a free name, makes a
new project on the imported layout, moves the replacement, bakes it and imports it again. It checks
the level slots, hidden components, materials, lighting, mission streams and landing records. It also
runs Clear map on the imported base with the outside kept, checking each removed piece by identity.

The [guide](../../tools/release/guide/guide.html#import-map) and
[agent instructions](../../tools/mapmaking/skill/references/published-projects.md) distinguish an
editable checkpoint from an imported layout. The test uses `mapmaker variant` and `diff` for the
checkpoint and `prepare`, `scene pieces --each`, `scene buildings` and `new --keep-layout` on the
import. It exercises version 60 caches through both the agent and the page, a failed prepare and
retry, preservation of an unmatched edit on save and the original project's files.

Checked with `python -B tools/run_tests.py mapmaking --pre-release -k test_import_roundtrip`,
targeted [import](../../tools/viewer/tests/test_map_import.py), catalogue,
[mapmaker](../../tools/mapmaking/tests/test_game_scene.py) and guide tests and the repository
suite. Checked the warning with the [empty level fixture](../../tools/viewer/tests/viewer_fixtures.py)
and a temporary copy of a real build with an invalid actor-list owner. Both imports had
1,077 components, 256 lights and six buildings. The separate clear left all 746 removed scenery
actors out of the live layout. This covered one local install and its Abduction mission without
starting a game. Other mission types and a map with multiple native landings remain unchecked.
