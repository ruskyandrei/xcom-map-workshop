### Wait for package publication before checking the finished build

The [viewer route tests](../../tools/viewer/tests/test_builds.py) now wait on the specific
build's completion event before checking status. Repeated status polls had opened the previous
manifest every 50 ms during the package swap. The test timed out once on a third build.
It still checks the live status through HTTP, the finished package and the original deadline.
The [process tests](../../tools/viewer/tests/test_procs.py) also close the output pipe of
a naturally exiting child.

All 31 build and process tests passed. The affected route passed ten successive runs during
the full checks. The exact cause of the original delay was not established. Only test code
changed. The installed editor and mapmaker still use the same build and status APIs.
