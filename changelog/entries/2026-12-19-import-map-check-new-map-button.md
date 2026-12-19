### The import map check expects New map… first in the Open window's foot

The `imports` browser run had failed at `import-map` since New map… was put beside Import… on 17 December (main's
`30257fa7`): [`browser_import.py`](../../tools/viewer/tests/browser_import.py) still expected the Maps side's foot to
start with Import…, Remove… and the count. It now expects New map… before them, as the page has it on purpose (that
change's own check, [`browser_new_map.py`](../../tools/viewer/tests/browser_new_map.py), clicks it).

Checked: main's code (a scratch worktree of `be6a07f9`) fails `imports` the same way without this change and passes
with it; so does the branch. A test only: no agent behaviour changes.
