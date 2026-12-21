### Share the leave dialog across the editor

The [dialog helper](../../tools/viewer/web/modal.js) now returns the Save, Discard or
Cancel decision for [maps and prefabs](../../tools/viewer/web/document_session.js),
[models](../../tools/viewer/web/asset_view.js) and [materials](../../tools/viewer/web/material_view.js).
Each caller still supplies its wording, including the warning for unsaved pictures,
and owns saving, recovery and navigation.

[Token comparison](../../tools/repo/moved_code.py) matched all three old handlers after
exporting the function and passing its element lookup and message as arguments. The
message expressions also matched. The [dialog test](../../tools/viewer/tests/modal_test.mjs)
checks all three buttons, Escape, focus and repeated questions. Six targeted Node
files and the page name check passed. This moves browser controls only. Installed
agent commands and save permissions are unchanged.
