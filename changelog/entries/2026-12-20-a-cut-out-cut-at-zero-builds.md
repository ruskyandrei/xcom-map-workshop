### A cut-out cut at zero builds, keeping every texel, and one cut below zero is refused at import

Fixes KB-174. A material of alpha mode MASK with `alphaCutoff` 0 passed the import and the slot planner, then failed
the model writer's check of the compiler's request ("cut at a value past 0 and at most 1"), and its picture's cut
(`material_make.cut`) clamped the cutoff to a ten-thousandth, so a texel of no alpha was cut where glTF keeps it. Now
the reader, the planner and the writer take what glTF does:

- a cutoff of 0 keeps every texel (glTF keeps a texel whose alpha is at or past the cutoff), so it is built as a
  cut-out of full coverage; one past 1 keeps none. The cut maps them so
  ([material_make.py](../../tools/bake/material_make.py) `cut`), each mip keeps its coverage as before, and the writer
  ([model_writer.py](../../tools/bake/model_writer.py) `_check_plans`) takes any finite cutoff of 0 or more;
- a cutoff below 0 is no glTF: the reader refuses it at import with the material named and the remedy
  ([model_file.py](../../tools/bake/model_file.py) `_materials`), so nothing that cannot build is taken.

A cutoff from above 0 to 1 is cut and keyed as before: its textures are the same bytes. The textures of a cutoff of 0 or
past 1 change, so their cache key has a mark of its own (`_cut_changed`), and a texture the page's preview made and kept
from the old cut is made again. The skill's [models reference](../../tools/mapmaking/skill/references/models.md) says
what 0, past 1 and below 0 do.

Checked by tests that failed before: [test_model_review_cases.py](../../tools/bake/tests/test_model_review_cases.py)
`CutAtZero` (the cut at 0, 0.5, 1 and 1.5; a slot at 0 planned MASK, passed by the writer's check, its colour texture's
alpha at full coverage in every mip; a cutoff of -0.25 refused naming `alphaCutoff` and the material; the writer
taking 0 to 1.5 and refusing -0.1, NaN and a boolean), [test_compiler_model_review.py](../../tools/editor/tests/test_compiler_model_review.py)
(a cut-out at 0 compiled, its request passed by `model_writer.check`, built offline, its texture keeping every
texel) and [test_asset_review_cases.py](../../tools/mapmaking/tests/test_asset_review_cases.py) (`mapmaker asset
import` of one at 0 shows it MASK at 0; `asset import --preview` of one at -0.25 is refused and writes nothing; before
the fix the preview took it, "cut at -0.25"). The bake selection of the cut, DXT5, model bases and reader tests passes.

**Agent use.** `mapmaker asset import <file>` and `asset show <id>` give a slot's `cutoff` and `built` as before; a
file whose cutoff is below 0 is refused there with the remedy, and a cut-out at 0 builds through `mapmaker build`.
