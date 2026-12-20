### Test asset imports with the unpacked editor in an isolated library

The [package checks](../../tools/release/smoke_release.py) gave both test servers temporary projects
and caches. Without an explicit asset folder a server could still open the library in Documents.
Each server now gets a separate asset folder. The checks verify the folder and empty contents through
the editor API. The default test workspace imports a [box fixture](../../tools/tests/shared_fixtures.py)
with `mapmaker asset import`, runs `mapmaker asset check smoke-box` and places it in the quick build
through the installed generator API. The [release tests](../../tools/release/tests/test_release.py)
also read both settings files with the editor's settings loader.

The 39 release tests and repository checks passed. Built the ZIP and Setup locally and passed all 49
steps with the unpacked ZIP's own runtime. The quick build's manifest lists `smoke-box`. Setup was
not installed. Existing users and agents keep the same commands and library paths.
