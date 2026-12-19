### Bake preview names the game's packages folder through the settings

- [`bake_preview.py`](../../tools/viewer/bake_preview.py) spelt the game's packages folder itself in three places,
  which the `viewer` suite's one-spelling check refuses. It now takes `settings.COOKED`, as every other module does.
- [`asset_lightmap_view.js`](../../tools/viewer/web/asset_lightmap_view.js) loses a test whose two answers were the
  same. Nothing changes in what it draws.
- **Checked:** `viewer -k test_only_settings_spells` and `viewer -k bake_preview`. `browser_smoke.py --all --runs
  asset-light` on test ports with a scratch cache passed: one ran, none skipped.
- **For agents:** nothing changes in what an agent does or finds.
