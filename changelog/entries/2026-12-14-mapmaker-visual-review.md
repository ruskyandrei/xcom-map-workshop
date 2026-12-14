### Compare matching views and measured tile changes

[Review](../../tools/mapmaking/project_edits.py) now uses [visual_review](../../tools/mapmaking/visual_review.py)
for a marked overview and detail. [Check play](../../tools/mapmaking/play_checks_map.py) keeps compressed
tile evidence with each build attempt. The [editing guide](../../tools/mapmaking/skill/references/editing-a-project.md)
covers review with --against and --no-pictures. The pictures mark up to 32 objects and 64 tiles.
The JSON lists every measured difference. Verify both saves with check play for tile comparisons.

Checked with [comparison tests](../../tools/mapmaking/tests/test_visual_review.py) and two quick builds
of Urban Bar in a scratch workspace. Moving the cover block between variants showed the old and new
positions and changes to the surrounding tiles. No game test.
