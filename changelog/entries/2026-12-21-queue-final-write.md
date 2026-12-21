### Keep a finished build when saving the queue fails

[BuildQueue](../../tools/viewer/buildqueue.py) keeps the completed row and stops dispatch on
a failed final write. Resume saves the retained outcome before another project starts. An obsolete
callback cannot release the newer attempt’s claim. Removed KB-213 ([F-1023](../../research/findings-register.md#toolchain)).

Three [regressions](../../tools/viewer/tests/test_buildqueue.py) failed before the fix for success,
failure and cancellation. The 28 queue tests and 31 [map run tests](../../tools/mapmaking/tests/test_map_runs.py)
passed, including repeated storage faults, restart, lost receipts and the verified attempt seen by
`mapmaker build <key>`. The existing command and recovery actions are unchanged. These checks use
stand-in builds.
