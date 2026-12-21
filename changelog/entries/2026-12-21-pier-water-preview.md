### Show the pier's moving water in Game look

The [scene renderer](../../tools/viewer/web/scene_pieces.js) now tries the game's unlit
reflection program for opaque water before settling on the approximate solid colour.
It keeps that colour when programs are disabled or the program cannot be drawn.
This affects previews only. Saved projects and built maps are unchanged.

Agents can use the existing [picture commands](../../tools/mapmaking/map_pictures.py),
including `mapmaker shots top <key> --look game` on a map with pier water. To see motion,
use Game look in the editor. Neutral holds the program at time zero.

The [water regression](../../tools/viewer/tests/scene_water_test.mjs) reproduced the
flat colour before the change. It now checks the reflection, moving and still frames,
and fallback cases through the scene's material loader. The material program, made
paint, skeletal pose and single-source checks also passed. The exported pier material
selected its two texture inputs in a separate check with a stand-in texture loader.
Game-look pictures from the map-making workspace also showed textured water around the platform
where the earlier preview showed a flat surface. No comparison with a live battle was made.
