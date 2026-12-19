### The browser checks read prefab schema 12

Three of the page's browser checks named the prefab schema a saved prefab carries, 11, which the record of game
materials on made pieces' zones raised to 12 (project 24): [browser_editing.py](../../tools/viewer/tests/browser_editing.py)
(made-prefab), [browser_ladders.py](../../tools/viewer/tests/browser_ladders.py) and
[browser_library.py](../../tools/viewer/tests/browser_library.py) (library-flares). The durability run's made-prefab
check failed on it (`AssertionError: 12`).

Checked: `browser_smoke.py --all --runs editing,builder,police,durability,named --ports 8790,8791` on scratch folders
(durability again after the fix: passed).

Agent use: none; the checks are the editor's own.
