### Show build work between copying the map and finishing its lighting

Quick and baked builds now report floor, cover, sight and movement progress through the existing build
status and queue. [The phase clock](../../tools/bake/build_timing.py) separates wall time and process CPU
for [native edits](../../tools/bake/native_copy.py), [starting tiles](../../tools/bake/start_tiles.py)
and [relighting](../../tools/bake/relight.py). [Build](../../tools/editor/build.py) saves per-attempt
summaries under the work folder's logs. [The build runner](../../tools/viewer/builds.py) clears finished
progress even on cancellation. Agents can watch the same status as before. In a source checkout run
`python -B tools/bake/profile_build.py <work>` to read [the retained breakdown](../../tools/bake/profile_build.py).

Checked the phase totals, progress frequency, interrupted records, pruned work folders, starting tile
tests, build commands and runner tests. A killed child can leave only the last progress line. Each process
reports its own CPU time, so the parent's wait for a child must be counted only once.
