### The Bake preview's blank stage test writes each version at a time of its own

[test_bake_preview.py](../../tools/viewer/tests/test_bake_preview.py)
`BoundMaterials.test_the_installs_blank_stage_is_an_input` failed now and then in whole viewer runs and passed alone.
The install's blank stage map is known by its digest, which
[library_donors.py](../../tools/viewer/library_donors.py) `digest_of` keeps by the file's path, time (to the
nanosecond) and size. The test rewrote its 16-byte stand-in with other 16 bytes and looked again at once: on a loaded
machine both writes fall within one tick of the file system's clock, the file's time and size stay the same, and the
look found the bake of the earlier bytes (`'ready' != 'none'`). Writing the second version with the first one's time
gives that failure every time.

The fault is the test's alone, and the cache stays as it is: a real map is never replaced by other bytes of the same
size within one tick of the clock. The editor's own imports write a map to a temporary file and move it in place, and
an installer, a mod manager or a copy gives other content another time or another size; the cache's key is the one
stat-based caches use, and reading every map whole again at each piece read is what it saves. The test now writes each
version a second after the last (`os.utime`), as `test_material_source.py` does already for its pinned maps, and passes
under the same-tick write that failed it.

Checked with the test run alone three times and with the rest of its file; the failure was reproduced first by writing
the second version with the first one's time.

Agent use: none changes; a test's own fault.
