### Recheck project identity while installing or packing a build

[Project Manager](../../tools/viewer/manager.py) now checks both the selected and current
build against a fresh project snapshot after acquiring the package lock. A save or another
build that changes identity while the action waits leaves that project out with a reason.
Other valid projects in the batch can still finish. A pack that includes project files
uses the exact bytes checked for each build, even if another save follows.

[Manager tests](../../tools/viewer/tests/test_manager.py) simulated a save, a package swap
and both together on temporary installs and packs. They checked partial success, lock
release, cleanup and a later save during export. The targeted viewer and repository checks
passed. No game was started. Installation and pack export remain user actions, so the
agent interface and discovery are unchanged.
