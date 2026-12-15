### Follow the actual floor under lights

[Light guides and placement](../../tools/viewer/web/lights_wiring.js) use a fresh downward ray with
current transforms and clipping. Scene edits invalidate the guide and reach boxes, including a
changed mesh. The [Bar retention check](../../tools/viewer/perf_probe.py) with `--check-copies` moved
three supports down by 96. Previously stationary tips at 18, 16 and 0 reached 0, 0 and −96 and
returned on undo with the same document key. KB-100 awaits merge. These are editor guides only.
`mapmaker inspect <key>` still reports authored light locations. No battle was run.
