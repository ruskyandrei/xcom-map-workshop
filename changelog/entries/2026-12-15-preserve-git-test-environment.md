### Keep the structure checks running after the suite runner tests

The [runner tests](../../tools/repo/tests/test_run_tests.py) now give the simulated run a copy of
the environment. Clearing the process environment and restoring it on Windows dropped an empty Git
configuration value. The next Git call failed and the [structure checks](../../tools/repo/tests/test_structure.py)
reported that there was no checkout. Reproduced the failed Git call in a temporary process.
Checked the full repo suite with structure checks included. Only test isolation changed. The installed
editor and agent commands are unaffected.
