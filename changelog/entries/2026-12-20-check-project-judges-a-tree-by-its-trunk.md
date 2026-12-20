### `mapmaker check project` judges a placed tree by its trunk, not its crown

A palm placed a tile in front of a wall, as a courtyard has one, was an `overlap` error: the overlap part measured a
placed model by its drawn box, so a crown three tiles across "stood in" the wall, the plinth under it and the cactus
beside it, though the model collides only with the trunk boxes its asset was given. A model is now judged in that part
by what it collides with (`model_solid_box`: its asset's collision as its mode makes it, at the placement's scale,
place and turn, as the Build places it), and where only its drawn parts reach into another thing it is listed to judge
by eye (`overlap-drawn`), never an error. A model with filled boxes or hulls is judged by them, which fill its drawn
shape as before. [project_checks.py](../../tools/mapmaking/project_checks.py) (`check_overlaps`, `model_solid_box`),
its help.

- **Checked:** the `mapmaking` suite `-k placed_models` (new: a model with a trunk box inside its drawn box beside
  another model is `overlap-drawn` to judge, and an overlap again once the other stands on the trunk; it failed before
  as an `overlap-small`) and `-k project_checks`. On the closing test map the palm, the cacti and the acacia beside the
  walls came to `overlap-drawn` items, no errors.
- **For agents:** `mapmaker check project --help` says the overlap part's rule for models, and the skill's
  [models.md](../../tools/mapmaking/skill/references/models.md) says to look at an `overlap-drawn` item in a picture.
- **Known gaps:** the support and doorway parts still measure a model by its drawn box.
