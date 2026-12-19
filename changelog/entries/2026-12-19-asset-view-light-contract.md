### The asset view's light written down, and `shots asset --baked` under a map's light

- [Editor contracts](../../research/editor-contracts.md) section 27f gives the asset view's light and looks (stage
  L3b):
  - the Bake preview's routes, inputs and key, its build and the preview kept;
  - the page's chip and stale rule;
  - Stage and As in map, the sun's and test light's gizmos;
  - Source look and Compare;
  - the Game camera's numbers;
  - the Lightmap view's `?density=` and `counts`;
  - the Notes as conversions;
  - `mapmaker shots asset` and the test hooks.

  Section 26.6 says how a Bake preview's light is a placed model's.
- `mapmaker shots asset --baked` ([asset_pictures.py](../../tools/mapmaking/asset_pictures.py)) now bakes under the
  light chosen. With `--light map` it bakes the map's sun on the blank stage, as the page's Bake preview does under
  As in map, and says what that leaves out. Before, it always switched to the stage's own sun. The skill's
  [models.md](../../tools/mapmaking/skill/references/models.md) says so.
- **Since the merge of the asset library's L1d:**
  - The asset page's `PAGE_VERSION` is 4, so pages cached by either side's version 3 are made again.
  - A slot's base and backs are among a Bake preview's inputs through the saved record's digest.
    [`test_bake_preview.py`](../../tools/viewer/tests/test_bake_preview.py) holds that each changes the key.
  - The Source look draws a file's cut-out, blend and double-sided surfaces as three.js's glTF loader reads them.
- **Checked:** `viewer -k bake_preview`, `viewer -k asset_page`, `mapmaking -k asset_pictures`, `mapmaking -k
  skill_texts` and `repo`.
