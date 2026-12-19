### A placed model's sun shadow kept within each light chart, and a file's unwrap too thin to light passed over (KB-139)

The asset library's stage C1, item 5. KB-139 (a model on its own second unwrap showed dark smudges at its edges in the
baked light, F-745) was traced on the stage L1d trial's own package (F-821): the Build's sun shadow field for a
placed model searched for the shadow's edge in a window of the lightmap that reached into the chart packed beside a
texel's own, wherever the two charts' points lay near in the world (a box's faces across an edge), so lit faces took
dark dips that moved with the packing. The file's unwrap packed the box's faces otherwise than the Build's charts and
showed them larger; the Build's own charts had them too. The band along the foot of the second box's sunlit faces is
a building's shadow edge, not a bug.

- A placed model's fresh shadow map is searched within each chart of its lightmap alone
  ([shadowmaps.py](../../tools/bake/shadowmaps.py) `chart_labels`, `charted_distance`, `fresh_shadow_map(charts=)`;
  the relight's `--charted-copy` in [relight.py](../../tools/bake/relight.py), given for a model's section by
  [native_copy.py](../../tools/bake/native_copy.py) `relight_command`). A map's own pieces and the other made pieces
  keep the whole window: a project without models builds the same bytes.
- `auto` light charts pass over a file's second texture coordinates where more than a quarter of the surface lies in
  charts under 2 texels across at the light density and the texture's islands leave at least 10 points less so,
  saying both shares (`light-charts-thin`); `second` asked for is kept and the same said
  ([model_charts.py](../../tools/bake/model_charts.py) `thin_share`; F-822: a kit's tree had 88% of its surface so).
- The asset view's Light section and its light chip's tip say which charts the Build lays the lightmap on and why
  ([asset_view.js](../../tools/viewer/web/asset_view.js), [asset_view_rules.js](../../tools/viewer/web/asset_view_rules.js)
  `chartsLine`, [asset_bake.js](../../tools/viewer/web/asset_bake.js)), from the page's light layout record's new
  `chartsWhy` ([model_light.py](../../tools/viewer/model_light.py), VERSION 3).
- KB-139 is taken out of [KNOWN-BUGS.md](../../KNOWN-BUGS.md); F-745 is fixed offline, F-821 and F-822 written;
  contracts section 26.5; the [architecture](../../ARCHITECTURE.md) row.

Checked by [test_model_light_charts.py](../../tools/bake/tests/test_model_light_charts.py) (the trial's box on its
own unwrap and on the Build's charts, rasterised as the relight does: every texel of its sunlit faces 1.0 and of its
shaded faces 0 with the charts searched alone, the whole window below 0.9 on a sunlit face; a square in many small
pieces passed over by auto and kept when asked for, served at a density where its pieces are wide; the relight told
which fresh copies are models), the page's layout record in [test_model_light.py](../../tools/viewer/tests/test_model_light.py),
the charts' line in [asset_view_test.mjs](../../tools/viewer/tests/asset_view_test.mjs), and on the trial's package:
both boxes' fields made again by the Build's code matched the stored to 0.002, and with the charts searched alone
every whole texel of their sunlit tops and sides read 1.000 (but the building's shadow at the second box's foot).
Not seen in the game: no game run in this stage.

For agents: `mapmaker asset show <id>` says the method that served and, where `auto` passed over the file's own
unwrap, why (`light-charts-tried`, `data.mesh.tried`).
