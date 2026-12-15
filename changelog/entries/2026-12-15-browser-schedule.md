### Restore Find defaults to the document browser run

[The runner](../../tools/viewer/tests/browser_smoke.py) now includes Find defaults in the
Bar documents group. [Schedule tests](../../tools/viewer/tests/test_browser_runs.py) check
names, coverage, selectors and flags without starting Playwright. The test caught the
missing assignment on 6bbd7299. All 117 checks now have a run. The schedule and repo tests
passed. Find defaults passed and documents reached the known 800 × 600 failure (KB-101).
Only test scheduling changed. Installed commands and editor behaviour are unaffected.
