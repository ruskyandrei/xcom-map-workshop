### Enter exact size factors and save a selection at ground level

The [Size section](../../tools/viewer/web/size_tool.js) takes positive factors of a single piece's
original dimensions, through the same pivot, Snap and Link axes as typed lengths. Mirrors stay.
[Save as prefab](../../tools/viewer/web/prefab_place.js) optionally places the lowest selected
point at Z = 0 for the saved copy. The source selection and ordinary Save keep their heights.
See the [guide](../../tools/release/guide/guide.html).

[Browser checks](../../tools/viewer/tests/browser_size.py) cover linked and mirrored factors, Escape
and vertical snapping. The [prefab check](../../tools/viewer/tests/browser_smoke.py) reads back the saved
positions and floor boxes and checks the map is unchanged. Also checked size rules, guide, repo and
skill texts. Agents use [resize](../../tools/mapmaking/skill/references/pieces.md) with signed sizeBy
or [prefab from-building](../../tools/mapmaking/page_steps.py) with --ground-bottom, covered by the
[command test](../../tools/mapmaking/tests/test_page_steps.py) and [reference](../../tools/mapmaking/skill/references/prefabs.md).
The original ground choice stays the default. No game run needed.
