### The map maker names game materials on made pieces, checks them and reports them

The asset library's stage M2, second half, item 5: what an agent types to name a game material on a zone of a made
wall, floor, roof or ground shape, and how it checks the result.

- **Generators**: `d.wall`, `d.slab` and `d.ground` (a map's [map_doc.py](../../tools/mapmaking/map_doc.py) and a
  prefab's [prefab_doc.py](../../tools/mapmaking/prefab_doc.py)) take `materials={zone: path}`: `A`, `B` (a face's
  surface), `A.band`, `B.band`, `trim`; `top`, `underside`; a ground shape's `top`. A value is a path, `{game,
  mapping}` or a zone. One helper writes them by the record's own rule ([piece_sources.py](../../tools/mapmaking/piece_sources.py)
  `zoned`, on `made_materials.set_zone`); a zone the piece has not is a ValueError naming it.
- **Change lists**: a `material` operation sets or clears one zone (`zone`, `material` or null, `mapping`), and `wall`,
  `slab` and `ground` take `materials` ([change_lists.py](../../tools/mapmaking/change_lists.py),
  [change_things.py](../../tools/mapmaking/change_things.py)); `made` reads a piece with zones as the compiler does,
  and `patch faces` keeps a face's zones when what it shows changes ([patch_ops.py](../../tools/mapmaking/patch_ops.py)).
- **Finding one**: `mapmaker looks material <words> --on wall|floor|ground` answers with the fitness rule the Build
  keeps (each with its evidence and whether it breaks to a twin), beside `--on plain|fracturing`
  ([piece_sources.py](../../tools/mapmaking/piece_sources.py), [material_index.py](../../tools/viewer/material_index.py)
  `search`'s `on`).
- **Checking**: `check project` has a `materials` part that judges each zone as the Build does and warns of one it
  leaves off (`material-refused`, `material-unknown`, `material-missing`, `zone-not-offered`, `zone-empty`,
  `zone-shares-slot`, `materials-not-scanned` with what makes the index) ([project_checks.py](../../tools/mapmaking/project_checks.py));
  `inspect` names a piece's materials by zone ([project_view.py](../../tools/mapmaking/project_view.py)); `needs`
  adds a row per material, present where a map of the install holds it ([project_needs.py](../../tools/mapmaking/project_needs.py),
  [editor_reads.py](../../tools/mapmaking/editor_reads.py)); `build` says what they brought and what was left off,
  and the proof of a build is stale (`stale-materials`) when a map a material came from changed
  ([map_runs.py](../../tools/mapmaking/map_runs.py)).
- **The skill**: [SKILL.md](../../tools/mapmaking/skill/SKILL.md) points at a new section, "Game materials by name",
  in [references/pieces.md](../../tools/mapmaking/skill/references/pieces.md): when to use one, how to find one that
  tiles, a band fitted once, what a break shows, how to check it; its `mapmaker` line, `api` sample and change list
  held by `test_skill_texts.py`.

Checked: `run_tests.py mapmaking -k test_named_materials -k NamedMaterials -k test_each_operation_valid_and_invalid
-k test_made_pieces_name_game_materials -k MaterialsCommand -k test_skill_texts` and the files around them
(`test_project_checks`, `test_project_edits`, `test_editor_reads`, `test_map_runs`, `test_project_needs`,
`test_generator_api`, `test_patch_ops`, `test_weight_checks`, `test_prefab_doc`, `test_map_doc`, `test_piece_sources`,
`test_mapmaker`: 260 tests), `viewer -k test_a_search_by_words`. The behaviour tests run from a fresh workspace with
the editor's stand-in: a change list names a wall's face, its band and its trim, inspect names them, clearing the
face keeps the band, and a trim given a mapping is refused with nothing written.

Known gaps: none of the map maker's own; the picker in the editor is stage M4.

Agent use: `mapmaker looks material <words> --on wall` finds one; `materials=` or the `material` operation names it;
`mapmaker check project <key>` and `mapmaker inspect <key>` check it before a build, `mapmaker check size <key>` and
the build's answer after.
