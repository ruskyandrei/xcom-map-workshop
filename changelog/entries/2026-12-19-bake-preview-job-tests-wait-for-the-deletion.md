### The Bake preview's job tests wait for the temporary output to go

A Bake preview job says its end (ready or cancelled) and deletes its temporary output after, outside its lock.
Two tests in [test_bake_preview.py](../../tools/viewer/tests/test_bake_preview.py) looked for the folder the moment
the state turned, and failed on a busy computer (both failed once in a full `viewer` run beside ten browser runs,
and passed alone). They now wait up to ten seconds for the deletion. The editor is unchanged: nothing of its own
reads that folder after the job's end.

- **Checked:** `python -B tools/run_tests.py viewer -k bake_preview`, 19 tests.
- **For agents:** nothing changes; no command or behaviour is touched.
