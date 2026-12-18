### A placed model's panel names its collision as boxes, hulls or solids

Found on merging the Assets side with the collision modes: the Model section's line still called every solid a
hull.

- [made_models.js](../../tools/viewer/web/made_models.js) `modelWords`: boxes for filled boxes, hulls for hulls,
  solids where the file gave them, and no collision (scenery) for none.
- [made_models_test.mjs](../../tools/viewer/tests/made_models_test.mjs) holds each.

Checked with the `node` suite and the `models` and `assets` browser checks on the merged tree. Nothing an agent uses
changes: `mapmaker asset show` already names the mode and its pieces.
