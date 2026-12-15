### Planned Tactical Preview and a two-tile sight and flank check

Prepared a private implementation plan and four offline mockups for the editor's
[Views list](../../tools/viewer/web/views.js). The proposed first release pairs directional cover
with a check from one tile to another. It separates the [tile sight walk](../../tools/bake/tile_sight.py),
each unit's permitted leans and the [flanking rules](../../research/native/line-of-sight.md).
Later stages cover routes, exposed areas, bottlenecks and changes between builds.

Checked two saved packages against the bridge examples, the illustrated sight paths for 42 ordered
pairs and the mock interactions at four window widths. The [existing play checks](../../tools/mapmaking/play_checks_map.py)
retain their straight-line layout check. The plan specifies shared queries, help, skill discovery and
behaviour tests for the new work. Planning changes no installed functionality or agent commands.
The layout choice and battle verification of the predicted results remain open.
