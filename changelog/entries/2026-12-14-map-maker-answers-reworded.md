### The map maker's answers: both ways to paste a prefab, the project's own pieces in a diff, the project's grid, where a building prefab stood

Four answers that trial agents found misleading or short:

- `mapmaker prefab fetch` named only the generator's `ctx.paste(...)` as its next step, though a map fetched from or
  published to the user's editor is changed by change lists and never by a generator. Its next step, and
  `mapmaker prefab from-building`'s, now name both, each for its case: `ctx.paste(...)` in a generator on a map made
  here, a change list's `{"op": "paste", ...}` on a fetched or published map
  ([page_steps.py](../../tools/mapmaking/page_steps.py) `paste_words`, used by
  [editor_reads.py](../../tools/mapmaking/editor_reads.py)); the fetch's description says so too.
- `mapmaker diff` and `mapmaker put` said a piece of the project's own that was taken out as "[added] added piece X
  removed (was at ...)", which reads as both added and removed: the project's `added` list's name was said as a verb.
  Its lines now say once what happened: "the project's piece X removed (was at ...)", "a new light X at ...", "the
  project's piece X moved by ..." ([patch_ops.py](../../tools/mapmaking/patch_ops.py) `RECORD_WORDS`). The other
  lists' lines are as they were. The depot-gate example's quoted diff and put answers
  ([README.md](../../tools/mapmaking/examples/depot-gate/README.md)) are updated with them.
- `mapmaker shots top` said "the whole grid (28 by 40 tiles)" on a project whose own grid (a stage's) is smaller than
  its base map's 28 by 55, which `prepare` had reported. The overhead now says it is the project's grid and, where
  they differ, names the base map's: "the project's whole grid (28 by 40 tiles; its base map's is 28 by 55)"
  ([map_pictures.py](../../tools/mapmaking/map_pictures.py) `top_shots`, `other_grid`).
- `mapmaker prefab from-building` did not say where the prefab stood in its source map. Its answer now gives the tile
  of its corner on the map's grid and the level of its height 0 (`data.corner`: `at`, the world point, `tile`,
  `level`), and its next step the paste that puts it back where the game has it, by a generator or a change list
  ([page_steps.py](../../tools/mapmaking/page_steps.py) `taken_from`). Where the map's export is not at hand it says
  nothing of it.

Skill pages: [prefabs.md](../../tools/mapmaking/skill/references/prefabs.md) and
[published-projects.md](../../tools/mapmaking/skill/references/published-projects.md) say how a fetched prefab is
pasted on each kind of map, and what from-building's answer gives.

Checked: [test_editor_reads.py](../../tools/mapmaking/tests/test_editor_reads.py) (a fetch's next step names both
pastes), [test_page_steps.py](../../tools/mapmaking/tests/test_page_steps.py)
`test_prefab_from_building_and_list` (both pastes, `data.corner` at tile 13.5, 2, level 0 on the made-up map, the
paste that puts it back), [test_patch_ops.py](../../tools/mapmaking/tests/test_patch_ops.py)
`test_each_line_of_the_projects_own_things_says_once_what_happened` (before: "added piece ... removed"),
[test_example_existing_project.py](../../tools/mapmaking/tests/test_example_existing_project.py) (the example's
quoted answers equal the commands'), and [test_map_pictures.py](../../tools/mapmaking/tests/test_map_pictures.py)
`test_the_overhead_says_the_projects_grid_and_its_base_maps_where_they_differ` (a project of a stage's 8 by 6 grid on
a 12 by 10 map; before, the overhead said "the whole grid (8 by 6 tiles)" alone).

Agent use: the answers of `mapmaker prefab fetch`, `prefab from-building`, `diff`, `put` and `shots top` say these
things themselves; the skill's prefab pages say how a fetched prefab is pasted and what from-building gives.

Known gaps: the diff's one-line count ("added 3 added; overrides 1 deleted") still names each list by its key.
