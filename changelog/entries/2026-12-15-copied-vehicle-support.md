### Check the original fit of separately copied vehicle parts

[Project checks](../../tools/mapmaking/project_checks.py) ask for visual review of overlaps preserved
between distinct measured actors copied from one map at the same offset. A narrow lower piece can
support a wider one when they touch as in the source and the lower piece has support. The check
requires unchanged turns and sizes. Duplicate instances, moved parts and a suspended pair still
produce errors in the [tests](../../tools/mapmaking/tests/test_project_checks.py).

The synthetic trailer reproduced both errors before this change. Checked the report through
mapmaker check project and its help, map document tests, skill texts and repo. The
[piece reference](../../tools/mapmaking/skill/references/pieces.md) explains both review messages.
This does not prove a vehicle is built correctly. Unmeasured donors and pieces with no touching
support still require investigation. The original trial workspace was unavailable.
