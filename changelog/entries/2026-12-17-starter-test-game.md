### Check New map mission names against the temporary test game

The [compiler tests](../../tools/editor/tests/test_compiler.py) and
[mission identity tests](../../tools/editor/tests/test_identity_compatibility.py) supplied
a source record but left their temporary game without a mission list. The independent map
name check then stopped three cases before they could exercise UFO, bomb or Terror missions.
The [shared fixture](../../tools/editor/tests/editor_fixtures.py) now supplies an LWR marker
and the record in the temporary game's DefaultMaps.ini. Source lookup and collision checks
both use the real reader. The five targeted starter and New map compiler checks passed.
Only test data changed. The editor and installed agent use the same checks and commands as before.
