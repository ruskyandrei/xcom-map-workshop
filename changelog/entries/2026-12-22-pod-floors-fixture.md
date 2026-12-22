### Test cleared floors and resized pod sites separately

The [spawn warning test](../../tools/editor/tests/test_compiler.py) now checks the loss of
unattributed floor on clear. It then keeps a named floor beneath every pod and Meld point
so only the smaller grid accounts for the lost sites. The full editor suite uses a fresh
blank-map export for the prefab cases. Only the fixture changed. The compiler and installed
agent guidance already follow the same rule.
