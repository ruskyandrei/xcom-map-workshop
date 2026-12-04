### The bake tests' stubbed relight moves to the suite's fixtures

`fake_relight`, the stub that stands in for the relight in a baked build's test (it records the command and writes an
unchanged fixture), moved unchanged from [test_native_lights.py](../../tools/bake/tests/test_native_lights.py) to the
bake suite's [fixtures.py](../../tools/bake/tests/fixtures.py), so another test file can use it without importing a
test module. It imports the relight when it runs, as the module's other helpers import what they need.

Checked: the bake suite's native-lights tests (36) pass with the stub taken from the fixtures.
