### A model's levels of detail are listed and the finest is built

The asset library's stage L1c, item 3. A file whose drawing nodes are named as levels of detail (`_LOD0`, `_LOD1`,
`.lod1`, `LOD2`, Blender's `.001` left aside) is no longer built with every level one over another:

- [model_detail.py](../../tools/bake/model_detail.py) groups the nodes by level with their triangles (`groups`) and
  picks the triangles of the level an asset builds (`chosen`); nodes of no level are built at every level, and a
  name alone never drops geometry unsaid: the import (`facts.detail`), the asset's notes (`detail-level`, or
  `detail-all` for a record without a level) and `mapmaker asset show` (`data.detail`) list each level and what is
  left out.
- An import takes the finest level into the record's new `detail` (`{level}`, [asset_store.py](../../tools/viewer/asset_store.py));
  a save naming a level the file lacks is refused (422 `detail-level`); a record without it builds every part as
  before.
- Everything made of a model takes the chosen parts: its geometry and both previews, its collision (a helper of a
  level not built is left out, `collision-helper-skipped`), its slot textures' vertex colours
  ([asset_model.py](../../tools/bake/asset_model.py) `detail_of`, `ASSET_MODEL_VERSION` 4;
  [model_writer.py](../../tools/bake/model_writer.py)). Contracts section 24.

**For agents.** `mapmaker asset import` says the levels it found and the one it builds (`detail-levels`); `mapmaker
asset show <id>` gives `data.detail` with the levels, their triangles and the notes. The skill's
[models page](../../tools/mapmaking/skill/references/models.md) says how to read them.

**Checked** by [test_model_detail.py](../../tools/bake/tests/test_model_detail.py) (names with and without a level's
suffix, the groups and their triangles, a level chosen with the parts of no level, every part built and said, a level
the file lacks refused, a level's helper left out, the import's finest level and the store's refusals).

**Gaps.** The command that sets another level comes with this stage's map maker item; the page does not show the
levels yet.
