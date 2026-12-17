### Avoid a false New map location conflict on Windows

When another editor created the generated map directory during a Windows path lookup, the
first writer could see different path prefixes for two locations in the same library.
[Source preparation](../../tools/viewer/new_map.py) now checks the resolved paths again
when the missing parent appears during the first check. It still rejects a destination
outside the library. The editor and `mapmaker blank` use the same preparation API.

[New map tests](../../tools/viewer/tests/test_new_map.py) reproduced the error before the fix
and checked simultaneous preparation, a parent appearing mid-lookup and a path outside the
library. The concurrency checks passed six repeated runs. The Windows-specific test uses the
local path resolver. It skips on systems without that resolver.
