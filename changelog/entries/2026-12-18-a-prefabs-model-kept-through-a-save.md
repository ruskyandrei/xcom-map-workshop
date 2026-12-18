### A prefab's placed model is kept through a save, its request held to the shared check

[test_prefabs.py](../../tools/viewer/tests/test_prefabs.py) holds the prefab store to the stage's acceptance: a placed
model whose asset the library lacks is saved and read back whole (the reference kept, so restoring the asset brings it
back with no edit), and a forged cut, a scale of zero and a durability on a model are refused with their reasons
([prefabs.py](../../tools/viewer/prefabs.py) `check_made`).

Checked: `run_tests.py viewer -k test_a_placed_model_is_kept`.

Agent use: none changes.
