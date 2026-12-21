### Share name and revision checks across asset edits

[Materials](../../tools/viewer/material_writes.py) and [saved looks](../../tools/viewer/look_writes.py)
now use the [model edit handler's](../../tools/viewer/asset_writes.py) existing name and
revision checks alongside its tag check. The [move checker](../../tools/repo/moved_code.py) matched
all four removed helpers and all six callers after qualifying the helper names.

Passed 56 viewer tests covering the [shared edit fields](../../tools/viewer/tests/test_asset_writes.py),
[materials](../../tools/viewer/tests/test_material_writes.py), [looks](../../tools/viewer/tests/test_look_writes.py)
and [storage](../../tools/viewer/tests/test_asset_store.py), including invalid revisions,
blank names, conflicts, previews and recovery. Also loaded each writer directly from outside
the repository. The routes and errors are unchanged, so agents need no new commands or guidance.
