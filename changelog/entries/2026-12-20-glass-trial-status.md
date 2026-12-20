### Explain why glass still builds opaque

The [material base table](../../tools/bake/material_bases.py) now records the glass trial as inconclusive.
The compiler and asset checks explain that the panes nearly disappeared in shade during
[EXP-196](../../research/experiments/EXP-196-cut-outs-glass-and-recipes-in-the-game.md). The
[support table](../../research/evidence/asset-library-support.md) and [editor contract](../../research/editor-contracts.md)
use the same status. KB-108 stays open. The reference window in EXP-199 was on another map, and the shaded
panes still need to be compared with stock glass under the same lighting.

The [asset command help](../../tools/mapmaking/asset_commands.py) and [models reference](../../tools/mapmaking/skill/references/models.md)
explain how to check the result. `mapmaker asset show <id>` reports the file's BLEND slot and the opaque result
on `PROP_Objects`. `mapmaker asset check <id>` warns even when the record explicitly asks for `PROP_Glass`.
Repeating a setting confirms only that the saved settings match.

Focused material, model compiler, asset command and skill tests passed, including the explicit glass setting
and repeated request. No game or server was started.
