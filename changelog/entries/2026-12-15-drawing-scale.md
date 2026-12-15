### Offer a 1× limit for dense displays

[View options](../../tools/viewer/web/index.html) can limit [the drawing buffer](../../tools/viewer/web/app.js)
to 1×. The default cap stays 2×. The [library](../../tools/viewer/web/library.js) refits thumbnails.
The existing remember option includes this choice. Pictures captured from this view use the selected
resolution, so dense-screen detail can decrease. Independent [mapmaker shots](../../tools/mapmaking/map_pictures.py)
stay at 1×. Command help and the [installed skill](../../tools/mapmaking/skill/SKILL.md) explain
`pixelRatio` in shots.json.

The [display check](../../tools/viewer/perf_probe.py) on Bar tested 0.8, 1, 1.25 and 2. At 2×
the Game target estimate fell from 355.2 to 88.8 MiB and returned on unticking. CSS dimensions and
project data matched. These are allocation estimates on an emulated display. [Picture tests](../../tools/mapmaking/tests/test_map_pictures.py)
and the [fixture](../../tools/mapmaking/tests/study_fixtures.py) verify the scale record.
No speed improvement is assumed.
