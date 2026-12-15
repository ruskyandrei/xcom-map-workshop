### Reduce static Neutral redraws

[The loop](../../tools/viewer/web/app.js) keeps scheduling input, controls, logging and picture jobs.
A settled Neutral view without animated likenesses redraws at most every 100 ms unless input,
a camera change, another canvas draw, an edit, resize or shadow refresh requires it sooner.
Game and moving effects retain full cadence. The loader is translucent so loading draws stay.

The [probe](../../tools/viewer/perf_probe.py) on Bar with likenesses disabled counted 200 world
draws in two seconds before and 20 after. Pointer input woke the loop. Capture calls still draw
directly. This changes idle presentation only, with no installed agent command change.
