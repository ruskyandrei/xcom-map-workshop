### Compare paint sizes before building

The [Build forecast](../../tools/viewer/web/weight_box.js) and
[agent size check](../../tools/mapmaking/weight_checks.py) show the initial paint images
at full resolution and at the optional 256-pixel limit. Both use the same
[asset totals](../../tools/viewer/asset_weight.py) and [mip sizes](../../tools/bake/baked_paint.py).
These are estimates before sharing and compression. The [guide](../../tools/release/guide/guide.html)
and [agent reference](../../tools/mapmaking/skill/references/ground.md) explain the two choices.
Agents can compare `pageBytes` and `pageBytes256` in `mapmaker check size <key> --forecast --json`.

Checked the forecast, weight, skill, guide and Build options tests and repository checks. A
95-page project estimated 49,811,160 and 12,455,640 bytes. Reopening its Quick packages
confirmed byte equality of the 1,620 retained levels in 180 reduced textures, 101 unchanged
paint chains, 26 other custom textures and all 431 parsed static meshes. Appearance in game
still needs a close and distant camera check.
