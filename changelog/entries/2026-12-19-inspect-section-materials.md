### `mapmaker inspect --target` names the materials a piece's sections show

The agents' twin of the editor's material eyedropper (asset library stage M4): what the user takes from a section
clicked, an agent reads from `inspect`.

- `mapmaker inspect <key> --target base:<actor>` says a base thing's sections' materials slot by slot (finding
  `slots`), and `--json` gives them in `data.entries[].slots` as `[{slot, material}]` (`material` null where the
  export's table names none) ([project_edits.py](../../tools/mapmaking/project_edits.py),
  [project_view.py](../../tools/mapmaking/project_view.py) `slot_materials`); its `--target` help says so.
- The shipped skill's materials section ([pieces.md](../../tools/mapmaking/skill/references/pieces.md)) says how to take
  a game piece's material for a made piece's zone (`inspect --target`, then `mapmaker looks material <path> --on wall`)
  and that the user's editor shows the zones an agent names as rows.

Checked: `test_project_edits.py` (a fence's three slots named, one the export's table lacks as none, a light and a
made block with none; the fixture's fence given materials in [edit_fixtures.py](../../tools/mapmaking/tests/edit_fixtures.py)),
`test_skill_texts.py` (the new `mapmaker` lines held to the real commands).

How an agent finds it: `mapmaker inspect --help`, the skill's "Game materials by name"; it verifies with `mapmaker
check project <key>` after setting a zone, as before.
