### A labelled soldier for scale in the material and model previews

The [shared stage](../../tools/viewer/web/asset_view.js) now shows a [helmeted figure](../../tools/viewer/web/asset_scale_guide.js)
on the old scale ring. Its “Soldier · 1.8 m” [label](../../tools/viewer/web/rework_draw.js) stays the same size on screen
and moves beside the helmet near the top edge. The [stage](../../ARCHITECTURE.md) reuses the guide as documents
change. It takes no clicks, casts no shadow and stays out of saved assets and builds.

The existing `mapmaker shots asset <id>` uses the same stage. No command, editing behaviour or discovery path changed.
The [browser check](../../tools/viewer/tests/browser_material_view.py) checks the height and caption in both views.
Checked a material in wide and narrow windows and a small model with the helmet near the top, plus the targeted
Node tests and repository checks.
