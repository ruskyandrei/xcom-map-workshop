### A queue saved before asset libraries can resume

[BuildQueue](../../tools/viewer/buildqueue.py) compares every folder an older queue saved. If only the new
assets setting was absent, Add or Resume records the current value with the request. A later change of library
still stops the queue. Opening the editor never resumes work on its own. This removes KB-124 from
[Known bugs](../../KNOWN-BUGS.md).

The [restart test](../../tools/viewer/tests/test_buildqueue.py) failed before the change. It checks the paused
rows, refusal on a changed game, a newly pinned library, refusal after it changes and all three builds finishing.
The queue and asset settings selection passed 30 tests. This affects the editor queue only. Agents still start
a single workspace build with `mapmaker build <key>`.
