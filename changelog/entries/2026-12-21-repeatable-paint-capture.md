### Record a stable material table in the paint compiler test

The [paint test](../../tools/editor/tests/test_compiler_paint.py) uses an in-memory
[Pins table](../../tools/viewer/asset_pins.py) with only the material bytes supplied by a
double. The old double created a different object id for each recording, so an identical
compile compared unequal. Checked the recorded inputs and repeated the paint test.
No installed behaviour or command discovery changed.
