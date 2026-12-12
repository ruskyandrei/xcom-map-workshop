### The project store's EXALT cleanup test reads the shared cases' sets

The shared cases of the EXALT cleanup ([exalt_cleanup_cases.json](../../tools/viewer/tests/exalt_cleanup_cases.json))
were regrouped into sets, each with its own rows and cases, and the project store's round-trip test
([test_projects.py](../../tools/viewer/tests/test_projects.py) `test_exalt_cleanup_round_trip_and_validation`) still
read the one list the file had before, so it stopped with a `KeyError`. It now saves and loads every case of every
set, as the page's and the Build's tests read them.

Checked: the viewer suite's `test_projects` (23 tests); found by the whole viewer suite, whose other 982 tests passed.
