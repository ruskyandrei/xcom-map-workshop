### The build window lists an EXALT mission's landing warnings by mission

[build.py](../../tools/editor/build.py): the compile stage's mission warnings, which the build window lists by
mission, take `landing-exalt` (a data recovery or covert extraction that lands where no zone says) besides the
`mission-` and `spawn-` codes, and a warning that names its mission by index or kind only (`mission-donor-place` for an
added kind's landing, `mission-donor-landing`) is listed under that mission (`mission_of`: the words before its first
": "), not under the map's own script. The compile's notes stay in its notes.

Checked: [test_build.py](../../tools/editor/tests/test_build.py) `MissionOf`; the editor suite's build tests.
