### Include wall caps in the made shape cache key

Added [the wall cap generator](../../tools/bake/wall_cap.py) to the
[cache source list](../../tools/bake/made_store.py). The wall generator imports it inside functions.
A change to that code now invalidates previous shape entries on the next start.

The [source coverage check](../../tools/bake/tests/test_made_store.py) failed with `wall_cap.py`
missing before the fix. All 32 selected store, wall trim and fragment tests then passed.
Editor and mapmaker builds use the same cache automatically. No command or saved format changed.
