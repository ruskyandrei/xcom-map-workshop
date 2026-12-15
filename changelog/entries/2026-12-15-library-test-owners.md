### Patch library collaborators where the caller resolves them

[Scan](../../tools/viewer/tests/test_library_imported.py), [donor](../../tools/viewer/tests/test_library.py)
and [pre-cache](../../tools/viewer/tests/test_precache.py) tests now patch the module that defines the caller.
[Atomic file checks](../../tools/viewer/tests/test_atomic_files.py) verify the stand-in ran and scan
all library modules for shared-folder exports. All 92 focused tests passed on the original implementation.
Only test setup changed. Installed behaviour is unchanged.
