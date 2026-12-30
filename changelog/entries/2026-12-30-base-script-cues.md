### Move a base mission's triggers and sight points with its scenery

Use [mapmaker cues](../../tools/mapmaking/cue_commands.py) on a retained
map to inspect original poses, bounds and direct Kismet references.
[The generator](../../tools/mapmaking/map_doc.py) accepts the original
row through `d.move_cue`. The [compiler](../../tools/editor/mission_edits.py)
and [packager](../../tools/editor/build.py) reject a stale or unsupported move.
[The writer](../../tools/bake/base_cues.py) reuses the in-place pose writer
and verifies brush content, actor identity, links and rotation. Run
`mapmaker cues <key> --built --json` for the compressed map's readback.
See [the shipped guide](../../tools/mapmaking/skill/references/missions.md#base-script-cues)
and [EXP-264](../../research/experiments/EXP-264-base-script-cues.md).

The [page](../../tools/viewer/web/document_state.js) retains script
translations and deletions of actors that only have hidden components.
[Import notes](../../tools/viewer/web/document_session.js) distinguishes
cue records from other edits outside the view. Independent review found
five lost helper deletions and unclear wording for a mixed project. The
revised fixture kept all 1,017 original overrides through Save, Save As
and reopening. The notes panel, copying, keyboard controls and dismissal
were checked at 1280, 1024 and 800 pixels including a short window.

The [project browser check](../../tools/viewer/tests/browser_projects.py),
[generator and command tests](../../tools/mapmaking/tests/test_cue_commands.py),
[compiler tests](../../tools/editor/tests/test_cue_compiler.py),
[package test](../../tools/bake/tests/test_base_cues.py), focused build,
skill, page and release checks and the repo suite passed. Only the three
named classes on the persistent level can move this way. Linked props,
patches and the live effects of a script need separate checks.
