### Remove unused server helpers and constants

Removed the obsolete filename-only check from [process detection](../../tools/viewer/procs.py),
the unused picture signature helper, table and import from the [asset store](../../tools/viewer/asset_store.py),
and unused lists of [slot overrides](../../tools/viewer/asset_reimport.py) and
[server event kinds](../../tools/viewer/editor_log.py). Tracked code and documentation had
no callers. The game check still recognises renamed executables, picture checks use the
material reader, slot edits carry over by field and the browser event filter stays in place.

Passed 20 offline [process](../../tools/viewer/tests/test_install_recovery.py),
[reimport](../../tools/viewer/tests/test_asset_exchange.py), [material](../../tools/viewer/tests/test_asset_store.py)
and [log](../../tools/viewer/tests/test_editor_log.py) tests. No command, route or documented
agent API used these names, so agent behaviour and discovery are unchanged.
