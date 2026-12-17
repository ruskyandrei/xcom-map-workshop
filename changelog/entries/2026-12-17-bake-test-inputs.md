### Check lighting defaults and the unquoted Research Outpost mission in the bake suite

Two [relight command tests](../../tools/bake/tests/test_native_copy.py) now start with
the copy tool's [BuildState](../../tools/bake/native_copy.py). Their stand-ins lacked
the sun setting. Both cases also check that the command omits the light edits file
when there are no light edits or static sun override.

The [mission copy check](../../tools/bake/tests/test_stream_copy.py) now requires the
Research Outpost extraction level and exactly 48 stock levels, matching the
[viewer check](../../tools/viewer/tests/test_kismet_talk.py). The earlier
[unquoted stream fix (F-415)](../../research/findings-register.md) made that level visible.
The comparison of mission actors and events after copying is unchanged.

The two relight tests, turned sun control and installed mission copy check passed.
These are test inputs and assertions only. The installed editor and agent commands
use the same build and map readers as before.
