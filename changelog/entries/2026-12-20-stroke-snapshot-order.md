### Include pending strokes in saves and builds

The [paint queue](../../tools/viewer/web/paint_queue.js) now tells the
[project](../../tools/viewer/web/document_session.js), [prefab](../../tools/viewer/web/builder_session.js)
and [Build and Play](../../tools/viewer/web/build_play.js) commands when the last stroke has
passed its checks. A cancellation stops the waiting command. The page warns before unloading
while paint remains pending. This ordering applies to the interactive editor. The installed
agent methods already validate synchronously and have the same commands and help.

Checked with [queue tests](../../tools/viewer/tests/paint_queue_test.mjs), delayed preview
responses, a 1,201-point drag, save and reload, two starter draft recoveries, and the
[portable workspace and game checks](../../research/experiments/EXP-224-painted-surfaces.md).
The timed values are local observations.
