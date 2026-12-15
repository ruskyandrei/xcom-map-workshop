### Keep lighting and shadows stable during plain picks

The [page](../../tools/viewer/web/app.js) keeps the periodic shadow update and requests new
shadows on edits. [The hub](../../tools/viewer/web/edit_hub.js) leaves baked lighting, effects
and diagonals alone on plain picks. [Light selection](../../tools/viewer/web/lights_wiring.js)
still updates markers, Solo and guides. [Hub tests](../../tools/viewer/tests/edit_hub_test.mjs)
passed. On Bar with 535 additions the eight 280 ms picks in the [probe](../../tools/viewer/perf_probe.py)
gave zero light rebuilds across the check instead of eleven, and two shadow frames during the
eight picks instead of 129. This changes interactive invalidation only. Installed pictures use
the same lighting and camera controls.
