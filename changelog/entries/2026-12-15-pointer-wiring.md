### Separate ordered pointer handling from page setup

Moved all 18 named listeners into [pointer wiring](../../tools/viewer/web/pointer_wiring.js)
at the same [page setup point](../../tools/viewer/web/app.js). The earlier grid press clears
the shared start through a callback. Navigation supplies frame lazily after wheel setup.

Against 02fd628d all 18 functions matched without substitutions. The registrations still have
the same order and capture flags. Node, repo, page names, API names, copy-drag, box-select,
size-tool, step-views and same-controls passed. This is input wiring only. Agent commands
use the same hooks.
