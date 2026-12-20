### `mapmaker check size` counts a material from pictures by the zones it went on

The size check's "Your assets" lines said of each material made from pictures "0 placement(s), 0 mesh(es)", as if
the build did not use it, though the Build had put it on made pieces' zones (its build note counts them). A
material's line now says the zones of made pieces the Build put it on and its textures ("material limewash: on 31
zone(s) of made pieces, 2 texture(s): ..."), read from the manifest's `namedMaterials.pictured`; a model's line is
as before. [weight_checks.py](../../tools/mapmaking/weight_checks.py) (`asset_part`, `asset_lines`); the skill's
[materials-from-pictures.md](../../tools/mapmaking/skill/references/materials-from-pictures.md) says it.

- **Checked:** the `mapmaking` suite `-k placed_models` (new: a manifest with a material on three zones; it failed
  before on the missing count), `-k weight` and `-k size`. On the closing test map's baked build each of the five
  materials reads by its zones.
- **For agents:** the same `mapmaker check size <key>` answer; its data's asset rows of kind `material` carry
  `zones`.
