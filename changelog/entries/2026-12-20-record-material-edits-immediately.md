### Record a material change before its picture is ready

A slow material lookup could leave a choice out of an immediate save or add an undo step after a later
edit. During the saved-look check one zone request took 24 seconds. The
[zone rows](../../tools/viewer/web/zone_rows_wiring.js) and
[texture mapping fields](../../tools/viewer/web/made_mapping_wiring.js) now record the change immediately.
Only the [drawing](../../tools/viewer/web/made_handles.js) waits for material slots, and an outdated
answer cannot replace a newer draw. See the [editor contract](../../research/editor-contracts.md).

The [browser regression](../../tools/viewer/tests/browser_material_pick.py) held the server response
and reproduced the missing choice before the fix. It checks the save record, undo and redo with the
response still held, then checks the material on the wall after release. The material picker, prefab
builder and wall body checks passed, as did the saved-look check including import into a second library.

This changes when a page edit reaches the document. The existing [agent material operation](../../tools/mapmaking/change_things.py)
already writes the record directly, and the saved format and command discovery are unchanged.
