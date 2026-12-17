### Keep New map builds and Play tied to the selected project

[Build](../../tools/editor/build.py) now uses the package and exact scene generation verified by
[New map](../../tools/viewer/new_map.py). A project saved with an older exporter can no longer select
an earlier unverified scene. A missing or mismatched verified scene stops the build. Ordinary maps
keep their existing export selection. This also applies to `mapmaker build <key> --quick` through
the shared Build. A generated starting layout needs its project's recipe to build or play.

[Play](../../tools/viewer/play.py) rechecks the saved project against the manifest under the package
guard, even when a request omits the build ID. The [identity check](../../tools/viewer/map_identity.py)
covers the output, identity, starting layout and independent source package. Saving an identity change
in another editor now requires a fresh build before playing. Play remains under the user's control.

[Build tests](../../tools/editor/tests/test_build.py) checked an exporter upgrade, a swapped scene and a
missing scene. [Play tests](../../tools/viewer/tests/test_play.py) checked a concurrent save and stale
source, layout and picture settings. A matching build kept its independent family under a temporary
play name and came out cleanly in a temporary install with a stub launcher. The targeted editor
and viewer tests and the repository checks passed. No game was started.
