### A browser check of Mirror and Size in the prefab builder

The size tool plan has Mirror work in the prefab builder as in a map. The browser check `mirror-builder`
([browser_size.py](../../tools/viewer/tests/browser_size.py) `check_builder_mirror`, a row of
[browser_smoke.py](../../tools/viewer/tests/browser_smoke.py)'s table, needing the server's scratch stores) shows it.
It draws a made wall in a new prefab, mirrors it by Alt+X (one undo step), makes a mirrored copy by Shift+Alt+X, and
finds the Size button dimmed for the wall with the reason.

Checked: run on a test server.
