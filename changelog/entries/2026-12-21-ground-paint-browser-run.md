### Include ground painting in the browser test schedule

The [browser runner](../../tools/viewer/tests/browser_smoke.py) now schedules the
[ground paint check](../../tools/viewer/tests/browser_ground_paint.py) on the blank map.
Its missing registration had stopped every `--all` selection before the first check.
When preparing a scratch cache for this run, the runner exports Stonewall for the
GroundForest dirt look. The cache option lists this donor for prepared caches too.

The [registration test](../../tools/viewer/tests/test_browser_runs.py) failed before
the change. All five runner tests passed afterwards. On a fresh scratch cache,
`browser_smoke.py --all --runs ground-paint` exercised painting, undo, redo, cancellation,
erase and reset with no skipped checks. This changes the development test schedule
only. Installed editor behaviour and agent commands are unchanged.
