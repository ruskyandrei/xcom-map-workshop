### `mapmaker inspect --target` reads a thing whole, and says why a box is missing

The skill page said `mapmaker inspect <key> --target <target>` reads one thing whole with its record, but a trial
agent got the one-line summary in words, and its entries in `--json` held no record (only a list `data.records` beside
them, and nothing of a base thing's own record in the map's export): a cover block's kind and box, a light's values or
a piece's flags meant opening the baseline by hand. A copy of a map not prepared in the workspace showed no box, with
nothing to say why.

- [project_edits.py](../../tools/mapmaking/project_edits.py): with `--target`, each entry of `data.entries` holds
  `record` (the project's own record of it: an added record, an override, a group, a building, a zone, a mission
  entry; None for a base thing the project leaves as it is) and `export` (a base thing's record in the base map's
  export), and the answer in words says each as JSON after the thing's line, bounded at 1,600 characters with how many
  more `--json` gives (a base thing's export with its mesh by name and without its drawing's matrices and lightmap).
  `data.records` stays as it was.
- [project_view.py](../../tools/mapmaking/project_view.py): an entry with no box says why (`boxWhy` in the data, a
  `no-box` note with `--target`): a copy whose map is not prepared here names the `mapmaker prepare <map>` that gives
  its box; a piece whose mesh has no bounds in the export says so.
- The `--target` help and the skill's editing page
  ([editing-a-project.md](../../tools/mapmaking/skill/references/editing-a-project.md)) say what it gives.

Checked: [test_project_edits.py](../../tools/mapmaking/tests/test_project_edits.py)
`Inspect.test_a_target_is_read_whole_with_its_record_and_why_it_has_no_box`, through `mapmaker inspect` on the
made-up depot: a cover block's record (its `cover` and `template`) in the data and in words, a map light's brightness
from the export, a fence section the project keeps no record of shown from the export with its mesh by name and
without its matrix, a crate copied from a map not prepared here with no box and the `prepare` that gives it, nothing
written, and a record past the bound cut with the count of what is left. Before the change the words held the line
alone and the entries no record.

Agent use: `mapmaker inspect --help` (`--target`) and the skill's editing page say what it gives; the answer's
`record`, `export` and `no-box` notes, and `data.entries[*].record`, `export` and `boxWhy`.

Known gaps: none known.
