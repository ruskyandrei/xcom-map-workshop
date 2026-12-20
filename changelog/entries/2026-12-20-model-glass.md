### Imported glass now builds translucent

The [material table](../../tools/bake/material_bases.py) enables `PROP_Glass` after
[EXP-209](../../research/experiments/EXP-209-glass-under-matched-light.md) showed the same faint veil on
shaded stock and imported panes. This removes the asset library's KB-108 from [Known bugs](../../KNOWN-BUGS.md).
The [writer](../../tools/bake/material_make.py) and [slot notes](../../tools/bake/model_slots.py) use the same
single tint, including averaged vertex colours. The [compiler](../../tools/editor/model_edits.py) warns that
opacity is fixed at 0.1 and that picture detail, variable alpha, normals, highlights and glow are lost. The
original file stays intact.

The [asset page](../../tools/viewer/asset_page.py) passes the tint and the same fixed opacity to the
[plain preview](../../tools/viewer/web/scene_pieces.js). Glass uses its authored faces and any explicit backs.
The [model](../../tools/viewer/web/asset_view.js) and [wreck](../../tools/viewer/web/asset_wreck_view.js)
previews no longer cast a solid live shadow from a transparent pane.

The [asset commands](../../tools/mapmaking/asset_commands.py) and [models reference](../../tools/mapmaking/skill/references/models.md)
explain the approximation. `mapmaker asset show <id>` gives the slot's read and built modes.
`mapmaker asset check <id>` warns with `slot-glass`. Binding a material from pictures makes the pane opaque.
Selecting the file again restores glass.

Checked the game trial, read back a separate baked build without trial switches and compared two glass panes
and an opaque control in a headless editor. Focused bake, viewer, compiler, mapmaking and Node tests passed.
The game check covered a baked Long War Rebalance map. Plain Enemy Within and quick lighting remain untested.
