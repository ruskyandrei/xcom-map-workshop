# EXP-222 · Starter ground in the editor and in battle

20 December 2026 · LWR · [starter surface](../../tools/bake/starter_surface.py),
[production drawing](../../tools/bake/starter_draw.py) and [the preview](../../tools/viewer/starter_preview.py).

## Reproduction

Make a flat 45 × 54 New map. Keep an untouched copy. On the second one assign
Ground Forest Dirt to the starter ground. Leave the grass as the base.
Draw a 240-unit dirt path at full strength and 55% hardness. Sample every 24 units of Y,
with X equal to 480 + 345 sin(π (Y + 480) / 864). Cross it at Y = 384 with a 1,400-unit
horizontal path centred on X = 480. Build both Quick and baked and compare the reopened
native packages. Repeat on a map extended to 37 × 41 with partial edge planes.

## Result

The path copy reused the thirty original planes with four UV phases. We counted 3,516
changed red samples, 1,793 matching duplicate samples, and thirty baked lighting bindings.
The world data matched the control byte for byte, including 2,430 stops and 18,556 links.
The grown pair had 25 planes, 1,464 matching duplicates and 1,517 stops. In a hidden
battle on the baked 45 × 54 map the path remained continuous at the four-plane join.
One soldier moved from (240, −336) across both block boundaries to (623, −625, 67).

On an isolated 45 × 54 project from the preceding editor version, a browser assigned
the starter palette, drew diagonally across planes, saved, undid, redid and reloaded.
Restoring the original and saving removed the field and restored the thirty original draws.
In a separate 54 × 54 preview check with four requests in parallel, a cold layout took
762 ms. A new dab, layout and its one changed block took 10 ms. These are local measurements.

## Limits

The field covers intact planes on the verified grid. A detached plane keeps its own
object. Its old block is excluded from strokes made during detachment. The tests
do not establish that an arbitrary map's floor mesh can use this layout.
