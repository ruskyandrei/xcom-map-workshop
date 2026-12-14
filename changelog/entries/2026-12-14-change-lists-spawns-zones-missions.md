### Change lists move and copy spawn points, place landing zones and set the missions a map serves

- [change_missions.py](../../tools/mapmaking/change_missions.py), new operations of `mapmaker patch apply`
  ([change_lists.py](../../tools/mapmaking/change_lists.py) holds their fields and help):
  - `spawn` copies one of the map's pods or Meld points, as the Spawns view copies one: on the tile asked, by whole
    tiles from its template, at the template's height above its own floor, named `<its actor>_copy<n>`; a pod that is
    not plain (the commander's place, a secondary pod, of a forced type, linked) is refused with the page's reason
    (`copy_template_why`, the twin of spawns_view.js `copyTemplateWhy`), and a tile that is not whole numbers is
    refused (`per-tile`).
  - `volume` adds a no-spawn volume over a box (a copy of one of the map's or a new one), `box` sets one's box (the
    project's, or an override's for one of the map's); a volume moves by its box, freely, and does not turn.
  - `values` takes spawn points too: a pod's, a Meld point's or a volume's values held to the compiler's own rule
    (`spawn_edits.SpawnEdits.spawn_values`: each kind's keys and values; a value the map has already is no override's).
  - `zone` adds a landing zone and `zone-set` sets its fields, held to `spawns.valid_zone` (the page's
    validLandingZone, both held to tests/zone_cases.json) and to one zone at most for a mission level; `move` moves a
    zone freely, `rotate` turns it by quarter turns (its direction), `delete` takes it out.
  - `missions` sets the missions the map serves (no list: every one of the base map's), or adds and drops entries,
    each held to `missions.valid_entry` (one of the base map's records, or an added kind with its ship).
- [change_ops.py](../../tools/mapmaking/change_ops.py): a no-spawn volume is no longer moved by whole tiles (the page
  moves it freely); one of the map's volumes moves by its override's box, as the compiler reads it, and a turn of one
  is refused.
- `paste` ([change_things.py](../../tools/mapmaking/change_things.py)): the real page's save after a paste writes the
  disposable copy's other records as the page tidies them, which refused every paste of the real page as changing
  other records. Only what the paste made is taken (the candidate's other records stay as they were), a record the
  page wrote otherwise is said in a warning, and a save that lost records of the project still refuses the list.
- [the skill's page](../../tools/mapmaking/skill/references/editing-a-project.md) names the operations;
  [editor-contracts.md](../../research/editor-contracts.md) section 23 says how a paste's disposable copy is made and
  taken away, and which records the mission operations write.

Checked: [test_project_edit_missions.py](../../tools/mapmaking/tests/test_project_edit_missions.py), through
`mapmaker.main` on the made-up depot with a spawn kit ([edit_fixtures.py](../../tools/mapmaking/tests/edit_fixtures.py):
pods with their values, the second the commander's place, a Meld point and a no-spawn volume). `Acceptance7c`, the
plan's case: two alien pods moved (one by an amount, one to a place a level up), the first mission entry dropped, and
the unrelated one (an added TerrorSite) kept byte for byte with every other record; inspect reads the pods moved on
their tiles. A pod moved by 100 units is refused with the reason; a volume moved by 10.5 is kept as given.
`EachMissionOperation` saves a valid change of each operation with the rest as it was and refuses an invalid one (a
copy on half a tile, a box inside out, a box set on a pod, a zone of a kind that does not exist, a zone facing up, a
mission record the map lacks); spawn values by the compiler's rule (a pod's difficulty and a Meld point's turn 150
refused, a value the map has already dropped from the override); a commander's pod refused as a template; zones
turned by a quarter turn (45 degrees refused), moved, ticked twice (refused) and deleted; the missions list set to
every mission, listed twice (refused) and given both a whole list and additions (a usage error). `RealGame`
(`XCOM_INSTALL_TESTS`, `run_tests.py mapmaking --install -k test_fence_gate_lights_prefab_and_pods_on_a_real_map`)
runs a project of a real map kept with its own pieces on a workspace's test server: a fence section replaced by the
map's own gate with a group of off-grid copies left as it was, two lights and a prefab from numbers pasted by the real
page on a disposable copy (none left after), a pod moved a tile (the compile hands the Build that pod at its new
place), then `review`, a quick build, and its build and play checks. The `mapmaking`, `repo` and `release` suites pass.

Agent use: `mapmaker patch apply --help` lists `spawn`, `volume`, `box`, `zone`, `zone-set` and `missions` with their
fields, and says which operations take spawn points and zones; `mapmaker inspect <key> --kind spawn`, `--kind zone`
and `--kind mission` give their targets; the skill's page says what each does.

Known gaps: a drop-in point, a mission level's own objects and an EXALT level's arrays are not operations of a change
list (the focused commands and the editor's Spawns view place them). A copy of a pod takes its template's turn unless
`deg` gives one; the compiler checks the rest of a copy (its template's links) when the change is compiled.
