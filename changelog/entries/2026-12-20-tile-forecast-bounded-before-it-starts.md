### A model's tile forecast is bounded before it makes a tile

Fixes KB-163. A placed model's tile forecast ([model_tiles.py](../../tools/bake/model_tiles.py) `forecast`) worked
out its region from the solids and then listed and swept every tile of it, so a collision box of the user's own a
hundred thousand units a side (which the store takes) asked for 1,712,291,540 tiles: the asset view, `mapmaker asset
show` and a compile stalled or ran out of memory. It now works the region out first (`region`, from the solids'
corners alone) and refuses one of more than `TILES` (131,072 tiles) with `ForecastLimit`, a
`made_model.ModelBuildError` of code `limit-forecast-tiles` whose words give the region's tiles and levels, both
numbers and what to check (the boxes' units, the model's size, another collision mode). The bound holds for any mode,
boxes written by hand included: it is on the solids as placed.

Measured on this branch: before, a box 200 tiles a side forecast 504,300 tiles in 5.8 s and answered 408,040 rows; a
region of 114,075 tiles takes 1.3 s, so the bound keeps a forecast near a second and a half. After, both the
200-tile box and the review's box are refused in under a millisecond. A map holds at most 256 by 256 tiles and 36
levels; a model's own region at the bound is, for example, 64 by 64 tiles and 32 levels.

Where it is refused: the asset view's Tiles route answers 422 with the words (the view already shows a refused
forecast: "Tiles and cover could not be worked out: ..."); `mapmaker asset show`, `asset set` and `asset check` give
it as an error finding, as a collision that can't be made already was; the compile notes it on the placement and
builds the placement as any ([model_edits.py](../../tools/editor/model_edits.py) `cover_gaps` and
[model_breaking.py](../../tools/editor/model_breaking.py) `tiles`, which called the forecast outside any catch);
`mapmaker check project` skips that placement's forecast as `model-forecast`, saying why
([project_checks.py](../../tools/mapmaking/project_checks.py) `check_models`). The contracts (26.3 and 27d) and the
skill's [models reference](../../tools/mapmaking/skill/references/models.md) say so.

Checked by tests that failed before the fix: [test_model_review_cases.py](../../tools/bake/tests/test_model_review_cases.py)
`ForecastBound` (at the bound and one over, with the tile emulation's first step made to fail so nothing past the
check runs; the 200-tile box; the review's box; a box of the model's own through `of_asset`),
[test_compiler_model_review.py](../../tools/editor/tests/test_compiler_model_review.py) (a compile with the review's
box: ok, noted, no `cover-gap`), [test_asset_review_cases.py](../../tools/mapmaking/tests/test_asset_review_cases.py)
(`asset set --solids` and `asset show` with it, and `check_models` skipping it) and
[test_asset_review_routes.py](../../tools/viewer/tests/test_asset_review_routes.py) (the Tiles route, unturned and
turned). The targeted bake, viewer, editor and mapmaking selections round the forecast pass.

**Agent use.** An agent meets it through `mapmaker asset set <id> --solids <file>`, `asset show` and `asset check`
(the `limit-forecast-tiles` finding, at once) and `mapmaker check project <key>` (`model-forecast` skipped with the
reason); the skill's collision section names the code and the remedy. No version is raised: nothing written or cached
changes for a forecast within the bound.
