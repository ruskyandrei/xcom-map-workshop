### Checked the faster builds on Red Cut Quarry Crash

Finished the progress counts for [copied pieces](../../tools/bake/native_copy.py) and
[generated shapes](../../tools/bake/frac_walls.py). The [build status reader](../../tools/viewer/builds.py)
and queue use the same progress messages. Agents can read the totals from the existing job status
and inspect the [phase report](../../tools/bake/profile_build.py) in a source checkout.

Ran [the editor build](../../tools/editor/build.py) three times per version and mode on one saved revision
with separate output folders. The median quick build fell from 362 to 169 seconds and the median baked
build from 1,067 to 505 seconds. The map and intro packages matched byte for byte within each mode, as
did the baked lighting cache. Replayed progress through the job reader and checked the final counts on
an additional quick build. Results are specific to this workload. Other maps were sampled for the two
tile passes only. The complete plan, measurements and comparison stay private.
