### A piece's size in the project: `sizeBy`, project schema 14 and prefab schema 7

The first step of the size tool plan (a Size tool and a Mirror command for normal pieces): the record that carries a
piece's size and its mirror, with nothing yet writing or building it.

- `sizeBy: [x, y, z]` on an override of one of the map's pieces (with a pose or alone) or on an added copy of a piece:
  a multiplier over the actor's own scale in its own axes, none zero, a negative value mirroring that axis. Any mirror
  of a piece is a pose and one axis negated, so the pose stays a rotation and no mirror needs shear. The contract is
  section 19 of the [editor contracts](../../research/editor-contracts.md), with a line in its section 3 (transforms)
  and the `overrides` and `added` rows.
- The project's schema is 14 ([projects.py](../../tools/viewer/projects.py),
  [compiler.py](../../tools/editor/compiler.py), [project.js](../../tools/viewer/web/project.js)) and a prefab's 7
  ([prefabs.py](../../tools/viewer/prefabs.py), [prefabs.js](../../tools/viewer/web/prefabs.js)), so an editor of
  before them refuses a sized project or prefab rather than build the old size. 1 to 13 (and 1 to 6) are read as
  they are.
- The page's validators take it on a piece and never with a light, effect, sound, spawn point, box, cover block or
  made numbers (project.js `validSize`, `validOverride`, `validAdded`); prefabs.py checks a prefab piece's.

Checked with the node suite and the viewer's `test_projects`, `test_prefabs` and `test_twin_constants`, the editor's
`test_compiler_effects` and `test_prefab_stage`. The compiler does not read the field yet.
