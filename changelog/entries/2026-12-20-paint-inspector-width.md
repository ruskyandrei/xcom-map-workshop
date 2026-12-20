### Keep the Paint controls inside the piece inspector

The [Paint fold](../../tools/viewer/web/style.css) now shrinks to the available column width.
Long brush names used to push the entire Ground section to the right and clip Choose,
Smooth, numeric fields and Reset paint. The [inspector](../../tools/viewer/web/index.html)
now [shows a hint](../../tools/viewer/web/ground_paint_wiring.js) when Smooth is selected.
The [guide](../../tools/release/guide/guide.html#ground-paint) explains why separate passes
soften an edge more than repeated movement during one drag.

The [browser check](../../tools/viewer/tests/browser_ground_paint.py) covers a long brush
option at both inspector widths. On a saved 42-page patch, checked Paint and Smooth at
125% display scaling with the texture repeat fields open, applied three separate passes
along a hard edge and undid the last. The blend widened while the texture detail remained.
This changes layout and guidance only. The existing mapmaker smooth operation, its
12-unit default and saved records are unchanged. Checked the [command behaviour](../../tools/mapmaking/tests/test_paint_commands.py)
and [surface sampling](../../tools/bake/tests/test_surface_paint.py).
