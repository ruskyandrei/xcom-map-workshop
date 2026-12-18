### Choose durability for a prop, door, wall or floor

The [piece panel](../../tools/viewer/web/durability.js) offers Default with its value, Indestructible and
Custom HP on the selected destructible actors. A wall or floor gets HP per fragment. Fragile or unassigned
fragments start at 1 HP. The [guide](../../tools/release/guide/guide.html#durability) explains why one blast
can hit a fragment several times. [Project schema 22 and prefab schema 10](../../research/editor-contracts.md#4-the-project-document)
keep earlier files readable. Resetting to Default removes the override and restores the previous battle settings.

The [compiler](../../tools/editor/state_edits.py) carries durability through moves, copies and split walls.
[Break together](../../tools/editor/group_edits.py) skips indestructible pieces. The
[writer](../../tools/bake/native_durability.py) gives an edited actor its own toughness or removes a protected
fracturing piece's damage columns and the links to them. It checks the result in the built map.

Agents can find the [durability operation](../../tools/mapmaking/skill/references/features.md#durability-in-battle)
in `mapmaker patch apply --help` and the generator API through `mapmaker api durability`.
[Project edit tests](../../tools/mapmaking/tests/test_project_edits.py) set and reset durability and read the
default and effective values through `mapmaker inspect`.

Checked the [shared defaults](../../tools/editor/tests/durability_cases.json), compiler, map maker, project
and prefab stores, [native package readback](../../tools/bake/tests/test_native_durability.py), release files
and [browser controls](../../tools/viewer/tests/browser_editing.py) including undo, save, reopen and prefab
placement. Read all 11 overrides back from both a quick and a lit, compressed test build. The package files
of three existing fixtures without overrides stayed byte-identical. Their schema, log and manifest records
changed. No battle was played. A script or a vehicle's existing parent link can still change a protected
piece's state.
