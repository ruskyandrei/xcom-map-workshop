### Check page locals and duplicate imports with the pinned linter

[The manual check](../../tools/viewer/tests/web_names.py) and [its rules](../../tools/viewer/tests/web_names.config.mjs)
now check local bindings and duplicate sources in one pass. [A fixture](../../tools/viewer/tests/test_web_names.py)
covers the diagnostics. Cleaned unused names in [page wiring](../../tools/viewer/web/app.js),
lighting and placement, qualified [log dimensions](../../tools/viewer/web/editor_log.js) and removed
three unused Python imports after checking callers and patches. Factories, exports and runtime dependencies remain
the same. The check went from seven findings on 17654892 to eighteen with the new rules and then zero on 156 files.

The rule fixture, Node, repo and release passed. The browser reported 315 hooks in each of the three views.
Map lights passed alone after a fog comparison missed its threshold following Spawns in a custom run.
The grouped runs are checked again at integration. No installed command or discovery change.
