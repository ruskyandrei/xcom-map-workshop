### Release light guides and reach outlines

[Light selection](../../tools/viewer/web/lights_wiring.js) releases the guide's unique geometry and
materials through [lights_view.js](../../tools/viewer/web/lights_view.js), including the reach material.
The [Bar probe](../../tools/viewer/perf_probe.py) alternated lights 6779 and 6780 for 60 drawn
selections after warm-up. Renderer geometries previously rose by 180 and now hold at 1,896.
KB-99 awaits merge. These transient guides are hidden in installed map pictures, with no change
to inspection, project data or commands.
