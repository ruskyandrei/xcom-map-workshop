### Keep painting while the previous stroke finishes

[Paint sampling](../../tools/bake/paint_field.py) checks only nearby segments.
[Mesh rows](../../tools/bake/paint_rows.py) refine the painted area and drop redundant centres
when the native vertex budget requires it. The [preview](../../tools/viewer/generated.py)
packs these same arrays directly. The [brush](../../tools/viewer/web/ground_paint_wiring.js)
accepts further strokes during checks, keeps each undoable and defers a keyboard save until the
[queue](../../tools/viewer/web/paint_queue.js) drains. The existing mapmaker paint command uses
the same mesh budgets. No additional command or permission is needed.

Checked with the [sampling tests](../../tools/bake/tests/test_surface_paint.py), preview and
[queue tests](../../tools/viewer/tests/paint_queue_test.mjs). Six 512-point paths fit both
63 and 128 tile square patches. In an isolated browser project, six 510-point paths followed by
three sweeps and two quick clicks reached eleven saved strokes, including with delayed replies.
Undo and redo retained the individual edits. Native vertex and bounded local work limits still apply.
