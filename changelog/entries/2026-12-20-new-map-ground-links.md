### Store walking links when ground replaces a New map's starter floor

Fixes KB-155 (F-872). [Build](../../tools/editor/build.py) passes the verified New map origin to
[native_copy](../../tools/bake/native_copy.py) on both quick and baked builds.
[start_tiles](../../tools/bake/start_tiles.py) connects new floors before Long War's spawn check, using the
same prediction as on a map cleared of pieces. Replacing ground alone leaves unrelated cover points alone.
Existing game maps keep their previous rules.

The shipped [New map](../../tools/mapmaking/skill/references/base-map.md) and
[ground](../../tools/mapmaking/skill/references/ground.md) guidance covers floor replacement, decorative
skins and checking routes with `mapmaker build <key> --quick` and `mapmaker check build <key> --only start`.
Rebuild older projects to get the links.

The [workspace regression](../../tools/mapmaking/tests/test_blank_workspace.py) built two 26 by 34 maps
from real packages in a temporary workspace. One replaced all 12 plates with ground at zero and one kept
the plates under ground at one. Both went from zero links and 878 destinations cut off to 6,716 links
matching the predicted rebuild and all 884 destinations reachable. Focused
[tile](../../tools/bake/tests/test_start_tiles.py), [copy](../../tools/bake/tests/test_native_copy.py),
[Build](../../tools/editor/tests/test_build.py) and [skill](../../tools/mapmaking/tests/test_skill_texts.py)
tests passed. These were offline quick builds. No game or installation changes.
