### Retry a busy build folder and keep the finished package

[Publication](../../tools/viewer/publication.py) retries permission errors on either folder move and
on restoration. After a persistent lock the error locates the finished package, protected from
[pruning](../../tools/viewer/builds.py). The previous output stays active after a successful rollback.
See the [guide](../../tools/release/guide/guide.html#build) and [F-275](../../research/findings-register.md).
Removed KB-47 from [Known bugs](../../KNOWN-BUGS.md).

The [publication tests](../../tools/viewer/tests/test_publication.py) simulate short and persistent
locks on both moves, verify the files after pruning and exercise journal recovery after interruption.
Checked guide and repo. No live sync client used. The same publisher serves mapmaker build, whose
failure log gives the path as explained in the [checklist](../../tools/mapmaking/skill/references/checklist.md).
A retained package needs manual collection. It never silently replaces a later build.
