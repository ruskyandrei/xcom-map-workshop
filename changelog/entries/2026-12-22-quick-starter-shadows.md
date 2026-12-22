### Keep removed scenery shadows off Quick starter grass

[Quick Build](../../tools/editor/build.py) checks the original grass on intact, unassigned LWR New map
planes before changing the top lightmap coordinates. It [measures both lightmaps](../../tools/bake/starter_lighting.py)
across the inset top, including the texels at its edges. Where a removed obstacle left a dark patch, the
[drawing copy](../../tools/bake/starter_draw.py) can use a clear rectangle on the same textures with the same
coordinate scale and matching median colours. The closest side and bottom lighting breaks ties.
Without a verified match the plane keeps its original mesh
and coordinates. Painted ground and full bakes bypass this check.

The existing [ground commands](../../tools/mapmaking/skill/references/ground.md) still apply. The
[workspace check](../../tools/mapmaking/tests/test_blank_workspace.py) ran `mapmaker build <key> --quick`,
confirmed no assignment with `mapmaker paint inspect <key> starter:ground --json` and reached all 2,430
stops with `mapmaker check build <key> --only start`. The [lighting tests](../../tools/bake/tests/test_starter_lighting.py)
cover unsafe matches, shared rectangles and a 26 × 34 package with partial planes. On a separate 45 × 54
build six planes changed their lightmap bias. All 30 inset tops read back clear in both channels and the
world data matched the previous Quick build byte for byte. The independent game runner repeated
the deployment at the original camera angle. Both dark rectangles disappeared. A separate
review checked all 32 choices over six archived layouts, including side-strip preservation.
The raised-patch report in KB-210 used a different bake and remains open.
