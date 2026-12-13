### Check large landscapes for flicker in batches

The [shape checker](../../tools/shapes/check.py) used to keep a list of nearly every triangle for
each broad face in the scene. On a landscape with distant hills this exhausted memory before
G6 could report anything. It now skips groups whose bounds miss the face and compares nearby
triangles in batches. The same overlap tests still decide which faces can flicker.

The [regressions](../../tools/shapes/tests/test_checks.py) cover dense cells, scattered triangle
numbers, broad faces meeting at a cell boundary and partially filled groups. Checked the shapes
and repo suites, compared the findings with the previous checker on 80 small scenes and ran G6
on the complete quarry inside a 6 GiB worker. Maps with many overlapping faces can still take
time and memory to record the matching pairs.
