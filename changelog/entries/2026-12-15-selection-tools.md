### Keep wheel picks and tool changes lightweight

[Deferred wheel selection](../../tools/viewer/web/pick_step.js), [cover, ladder and other picks](../../tools/viewer/web/selection.js),
[already visible lights](../../tools/viewer/web/lights_wiring.js) and [pivot, space and mode changes](../../tools/viewer/web/gizmo.js)
now signal selection work. Changing views, a held drag and a nested command keep full edit work.
Bar browser checks passed for stepped picks and views, common controls, lighting, pivot, groups,
copy drag and typed poses. Installed picture and edit commands have no new input or output.
Effects and mission tools still take the conservative refresh where visibility may change.
