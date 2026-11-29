### The tests' made-up package moved to the shared fixtures

The small package made from nothing that the upk suite's readers and writers are tested on (`made_up_package`, with
its `fstring`) moved, unchanged, from the upk suite's fixtures to
[shared_fixtures.py](../../tools/tests/shared_fixtures.py), the home of what more than one suite's tests need: the
editor suite's Build tests make a real package from it next (the compressed builds plan, stage S3).
[upk_fixtures.py](../../tools/upk/tests/upk_fixtures.py) takes both from there, so its importers are as they were.

- Checked: `tools/repo/moved_code.py` (both functions the same as before the move); the upk tests that make the
  package and the viewer suite's damaged-packages tests.
