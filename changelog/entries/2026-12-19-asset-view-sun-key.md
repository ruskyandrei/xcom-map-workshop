### The asset view's T picks the stage's sun

- The Light section's line and the Stage button's tip said "Sun (T)", but no key did it. T now picks the stage's sun
  and shows its rings ([`asset_stage_light.js`](../../tools/viewer/web/asset_stage_light.js) `pickSun`,
  [`asset_view.js`](../../tools/viewer/web/asset_view.js)), as a click on its marker does; Esc lets it go. Under As
  in map the sun is the map's, and T says so.
- **Checked:** [`browser_assets.py`](../../tools/viewer/tests/browser_assets.py) `check_asset_light` presses T and Esc.
  `browser_smoke.py --all --runs assets,asset-light` passed on test ports 8792 and 8793 with a scratch cache, after
  the merge of the asset library: one each ran, none skipped, the Bake preview's part included. `node` passed.
- **For agents:** the key is for people. The test hooks' `viewer.assetView.stageLight.pickSun()` does the same.
