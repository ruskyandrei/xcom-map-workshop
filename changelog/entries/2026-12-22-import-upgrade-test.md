### Exercise outdated imported maps with their matching files

The [pre-release import test](../../tools/mapmaking/tests/test_import_roundtrip.py)
gives the synthetic old export the same dependency receipt as a real export.
It checks that the map is ready and outdated before testing preparation, a
browser retry and a rebuild. A missing receipt still has its own check in
[editor reads](../../tools/mapmaking/tests/test_editor_reads.py). No installed
agent command or help changed. The test uses the existing map maker and a
temporary workspace.
