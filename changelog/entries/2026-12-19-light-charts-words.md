### The light charts' reason in the light chip's tip, a thin unwrap auto keeps said, and own boxes read back as written

The asset library's stage C1, after its kit check.

- The asset view's light chip's tip now carries the light charts' line beside the Light section's: the bake module's
  `now()` gives it ([asset_view.js](../../tools/viewer/web/asset_view.js), [asset_bake.js](../../tools/viewer/web/asset_bake.js)).
  The line says why the Build laid them out itself (`, since ...`), or, where it keeps the file's own, why they may
  light unevenly ([asset_view_rules.js](../../tools/viewer/web/asset_view_rules.js) `chartsLine`).
- `auto` keeping a file's own unwrap that is too thin to light, where its texture's islands are as thin, now says so
  (`light-charts-thin`: its baked light may show blotches; a higher light density lights it more evenly), and the
  shares read "..., its texture's islands N%" ([model_charts.py](../../tools/bake/model_charts.py)). A kit's palm
  showed it: 91% of its surface thin by its own unwrap, 87% by its texture's islands (F-822).
- The asset-boxes browser check reads the built boxes as the Build writes every box, a convex element of its eight
  corners ([browser_asset_boxes.py](../../tools/viewer/tests/browser_asset_boxes.py)); contracts section 26.3 says so.

Checked by [test_model_light_charts.py](../../tools/bake/tests/test_model_light_charts.py) (a square in small pieces
whose texture is in the same pieces: kept, said), [asset_view_test.mjs](../../tools/viewer/tests/asset_view_test.mjs)
(the three lines), and on a test server over a scratch library of the kit: the Light section and the chip's tip of a
model laid out anew and of one kept thin. For agents: `mapmaker asset show <id>` gives the note among its findings.
