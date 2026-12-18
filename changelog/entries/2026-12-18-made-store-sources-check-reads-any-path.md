### The made shapes' store's sources check works in any folder

The test that holds [made_store.SOURCES](../../tools/bake/made_store.py) to every file that decides a made
shape split a fresh process's output on whitespace, so in a checkout whose folder has a space in its name it
read no modules and checked nothing. It now reads one path a line, makes sure `made_shell.py` was among them,
and follows every import a module names, inside a function too, to any depth
([test_made_store.py](../../tools/bake/tests/test_made_store.py) `Sources`). Made honest, it found that
`made_shell.check_skin` imports `material_make` inside the function and that module imports `dxt1`, which the
sources list missed: `dxt1.py` is now in it, so a change to the encoder no longer serves a stale shape.

- Checked with `python -B tools/run_tests.py bake -k test_made_store -k test_model_import` from a folder whose
  name has a space: the new test failed on the missing `dxt1.py` before the list was changed, and passes after.
- Agent use: none changes. The digest decides which kept shapes a Build or the server reuses; `mapmaker build`
  and the editor's meshes read the same store as before.
