### Distinguish live camera roundoff from a changed project

The [opening probe](../../tools/viewer/perf_probe.py) records the live view two animation ticks after
the first draw. Repeat reports give each coordinate's delta and tolerate at most 1e-9 game units on
the live camera and target. Saved bytes, state, visibility, counts and placements remain exact.
[Per-placement digests](../../tools/viewer/tests/perf_project.js) isolate ordering changes from
changed placements on a mismatch. The report omits the individual records.

The [probe tests](../../tools/viewer/tests/test_perf_probe.py) check finite values, the absolute
threshold, exact state, ordered and sorted differences and unchanged saved files. Two scratch opens
with the [frame observer](../../tools/viewer/tests/perf_watch.js) matched all 2,609 visible placements
and six live coordinates. The repository suite also passed. This affects developer measurements only.
The installed editor, its project
format and agent commands are unchanged.
