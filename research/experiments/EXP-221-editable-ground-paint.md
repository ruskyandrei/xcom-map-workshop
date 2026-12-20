# EXP-221 · An editable road through the editor, Build and battle

20 December 2026 · LWR 3.00.01 · [F-1015](../findings-register.md)

[EXP-215](EXP-215-native-ground-track.md) supplied vertex bytes at mesh generation. Here the
new project record goes through the compiler and both normal Build paths. The browser and
prefab checks below use their own edits. The battle uses the fixed 49-point path.

## Matched projects

Create a 63 × 63 × 9 New map. Use CLrgScout_Stonewall XComLevelActor_57 as in EXP-215.
Place two 8 × 8 ground patches with local bounds 0 to 768 in X and Y, Z −2 to 4, world repeat
256, at (480, −192, 0) and (1248, −192, 0). Keep one pair plain. In a second project use
[the map maker's operation](../../tools/mapmaking/paint_ops.py) to add a single earth stroke on
the first patch. With Snap off, sample local Y from 0 through 768 by 16 and set
`X = 384 + 172 sin(2πY / 768)`. Use diameter 192, strength 1, hardness 0.45 and seed 42.
Write the project in schema 25. Build Quick and with baked lighting.

Read back the compressed packages and compare the placement's [generated GLB](../../tools/viewer/generated.py)
with its static mesh. The painted map hashes started with `bb028dbc146b` for TP1TrackFinalQ and
`273d0a7572e0` for TP1TrackFinalB. The stroke produced 495 vertices, 904 triangles and 31 different
red values. Its GLB was 47,860 bytes. Every position, UV pair at package precision, colour and
triangle index matched. Every top red byte matched the stored path evaluated at that point.
No component colours superseded the mesh. Both controls had the original 20 vertices and ten
triangles. The second patch kept its original data.

Bounds, side vertices, collision tree, cover, world data, movement and lightmap allocations
matched the controls in each mode. The baked chart used 104 × 116 in a 128² texture.
Two-way walking from deployment reached 3,951 of 3,969 stops on stored links and 3,969 on the
prediction for both. See [KB-209](../../KNOWN-BUGS.md). The resolved material retained PM_Grass
and the same exact shader as EXP-215.

## From the inspector

With the donor exported, draw a flat patch at tile Snap. Search for Paint in the look picker,
choose the marked Ground Forest Dirt, turn Snap off and drag with diameter 143.25 and strength
85%. The first stroke converted the request from version 2 to 5. Undo brought back version 2.
Redo restored the path. A cancelled drag wrote nothing. Erase followed by Reset restored the
20-vertex mesh. The repeatable [browser check](../../tools/viewer/tests/browser_ground_paint.py)
is `browser_smoke.py --only ground-paint` on a test server with a flat New map open.

On a separate saved pair, drag the white grip under fine Snap. The diameter stepped from 192
to 264. The path kept its fractional first hit and stepped from there by 24. Check cancellation
on lost capture and save immediately after a press and release. Reopen the saved pair and
check that only one patch carries strokes. After 20 further dab and undo cycles, the page
again held seven mesh records and the renderer reported 94 geometries, the starting counts.
This checks one short history on one scene.

Duplicate, mirror and move the pivot, then save a painted copy as a prefab. In the prefab
builder duplicate again and reset just the duplicate. Save and reopen. The staged Quick Build
showed 495 and 20 vertices respectively. Native readback matched both previews. Its world
data and movement matched the plain stage. Removing the last stroke cleared the draft and the
saved prefab. A painted cut survived a page change and pasted with the path.

## Battle

Start the baked map on a separate LWR copy with the default squad and no aliens. Send the
active soldier from (1104, −336) onto the dirt at (719, 335). The movement log reported eight
tiles, final Z 71 and no cover. At (1248, 192, 4), field of view 77, distance 1,460, pitch −89,
yaw 300, the right patch showed the track and the left twin stayed grass. A closer view showed
the soldier on the bend. The lit edge was dark. Without lighting, a narrow grass strip was
visible under the dirt on the side. The game closed normally and the test staging was removed.

This covers the selected patch, variant and game. Starter planes, other surfaces and other layer
sets remain separate work. The passing preview and battle do not measure brush latency on a
populated map.
