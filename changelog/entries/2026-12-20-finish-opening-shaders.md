### Finish opening a saved project when its materials change during loading

Reopening two saved Bar projects left the progress message stuck at the last copied piece.
While waiting for shader compilation, the renderer could try to read a program that a redraw
had already released. The error happened in a timer and the loading promise never finished.

[Project opening](../../tools/viewer/web/app.js) and the [Game look](../../tools/viewer/web/post_chain.js)
now [wait for live programs together](../../tools/viewer/web/warm_shaders.js). The shared check skips
disposed materials and propagates compilation errors to the existing fallback. It keeps the
[renderer ownership rules](../../ARCHITECTURE.md).

Both saved projects reproduced the error in headless Edge and both then opened in fresh tabs in about
five seconds with no page errors. [Node tests](../../tools/viewer/tests/warm_shaders_test.mjs)
exercise both rendering paths, disappearing materials and a later poll throwing. Agent page checks
and pictures use the same loading screen and need no command changes.
