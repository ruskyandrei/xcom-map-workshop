### As in map now bakes the open map's indirect sky light

The [asset view](../../tools/viewer/web/asset_stage_rules.js) sends the open map's name for an As in map Bake
preview. The [preview service](../../tools/viewer/bake_preview.py) reads that map's Lightmass colour and intensity
from its installed or imported package. The private [build](../../tools/editor/build.py) carries them through
[native copy](../../tools/bake/native_copy.py) to the [relight](../../tools/bake/relight.py). Both preview and
piece caches count the sky. Stage keeps the blank map's sky and regular builds keep their own. This removes
KB-125 from [Known bugs](../../KNOWN-BUGS.md).

Agents can find the option in [shots asset help](../../tools/mapmaking/asset_pictures.py) and the
[models reference](../../tools/mapmaking/skill/references/models.md). Use
`mapmaker shots asset <id> --baked --light map --map <map>` and inspect `baked.png`. Focused viewer, bake,
mapmaking and Node tests covered the request, key, private build, radiance, stale previews and help.

Both [EXP-197](../../research/experiments/EXP-197-the-asset-views-light-against-the-game.md) specimens were
baked again through the shot command's page controls in a scratch editor. At the same five patches the average
absolute difference from the recorded game brightness fell from 25.8 to 5.4 out of 255. The shaded post now
reads 43.3 against 42.7 in the game ([F-895](../../research/findings-register.md)). Some faces still look
cooler, and the stage omits scenery and lamps. The game was not run again.
