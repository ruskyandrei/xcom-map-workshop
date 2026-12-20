# EXP-224 · Painting across receivers and moving a painted prefab

20 December 2026 · LWR · [F-1018](../findings-register.md)

These checks use the editor and its normal native writers. The controls for the
underlying material programs and floor fragments are in
[EXP-215](EXP-215-native-ground-track.md), [EXP-217](EXP-217-tiled-ground-layers.md),
[EXP-218](EXP-218-baked-ground-pages.md) and [EXP-219](EXP-219-wear-on-breakable-floors.md).
Use disposable projects, test ports and a separate game copy.

## Input and geometry

Start with a 3,751.13 × 3,498.04 patch, diameter 451.996, strength 61.2% and
hardness 72.4%. Six 510-point paths exhausted the earlier product of samples by
path points. Three sweeps, two quick dabs and a keyboard save during delayed replies
now produced eleven saved strokes. A separate run at 17.5° saved a rectangular
leaves stroke with seeded variation and scatter, then a smoothing pass.

Use the [probe](../../tools/viewer/perf_probe.py) with `--map <map> --project <project>
--cache <cache> --imported <sources> --paint-strokes 5 --report <scratch>/paint.json`.
It operates on a temporary copy, measures real mouse events and checks the original history
after Undo. On the eleven-stroke copy, five additional sweeps had release calls of
1.73–2.26 ms and took 60.93–78.15 ms to reach the accepted document state. Of 338
frame gaps the median was 10 ms, the 95th percentile 11 ms and the maximum 133 ms.
The long-task observer recorded none. These figures are from one run and include
browser automation. On the six-stroke copy changing Standard to Coarse reduced
extra triangles from 58,878 to 14,846. A subsequent stroke kept the setting.
Undo of the stroke and detail change returned the previous geometry.

With the original six 510-point paths, hold the left button and alternate X from
340 to 3,150 across the patch sixteen times, advancing Y in 188-unit steps with
75 mouse moves per traverse. Release once. The saved operation had one subpath
with 1,201 points, roughly 469 tiles of travel. Mouse-up took 3.38 ms. A keyboard
save requested immediately afterward finished 263 ms after release. Undo, redo
and a cold page reload kept the expected lengths. With a separate 650 ms delay
on mesh replies, the Build window waited for the final stroke. Cancelling an
in-flight stroke abandoned a waiting save and ignored the late mesh.

On a 45 × 54 map keep a draft after filling only the starter surface. Reopen
and restore the offered draft, then save. Repeat with Restore original as the
only edit. Both recoveries produced the intended state on disk.

Select an eight-tile block and matching ramp, with a 192-unit rise and a common
world size mapping. Drag a dirt path across the full shared edge. The editor saved
both local histories in one undo step. Quick and baked Builds completed. In the
baked battle the path rose without a colour or texture jump at the foot. The wedge
side kept its green. A soldier crossed five tiles to the ramp without gaining cover.

Repeat the [starter crossing](EXP-222-starter-ground-paint.md) with an extra 102-unit
leaves brush offset by 195 units in X, spacing 64 and jitter 0.45. In both reopened
packages 1,178 top samples used green. All 1,793 duplicate samples agreed across the
blocks and the tactical world was byte-identical to the controls.

## Damage and independent heights

Build matched pairs of Balcony Low wood and Pier Floor Sub tile, each eight tiles
square with a stair opening and a floor beneath. The browser painted, undid, redid
and saved both. Quick and baked readback retained the protected arrays and Erase
restored the baseline. In battle the same four aimed blasts opened corresponding
holes in each pair. Bands remained visible on the surviving fragments. Cutaway
showed the lower floor and its shadows. Held wood stayed intact.

A 20 × 8 wood top separates at 16 tiles. Its nine shared edge controls matched.
A 192-unit brush initially missed wide fragments. Refining those long spans filled
both gaps in a second battle. A blast at the joint opened the same outline as
the control. On Pier tile the donor red differed from 125 to 0 at the split
before painting. Keep wear on one tile slab, up to 16 × 16 tiles.

A rough mound and two overlapping plates supplied separate top charts. The
browser edited the upper plate alone. In the Quick and baked packages the
four meshes had 7,389, 6,144, 20 and 3,092 vertices. Positions, indices and
all BGRA bytes matched the writer. The two grids had matching links on 4,018
floor cells. In battle an earth chevron followed the mound. The lower plate
showed its own strip and the upper the leaves chevron. The gap was in shadow.

## Picture materials

Use the measured Rock Plateaus instance with a flat and a sloping receiver.
Compare the original, unmodified layers, one replacement and three replacements.
Both builds retained the side material and PM_Grass. The triple shared an instance
between patch and ramp. The GLB positions, indices, colour bytes and section
slots agreed with the package. The five diffuse and normal samplers addressed
the chosen pictures. In battle the sand ridges, blue stripe and stone were
visible on both triple placements. The leaves mask lets some underlying dirt
tint show through. The Grass sampler takes only colour.

On a 1,536 × 1,536 flat GroundForest patch combine a winding sand track, a
crossing stripe and the game's grass. Use different rotations and repeats.
Four 512² pages with eight-pixel borders meet at the centre. The browser
changed the sand rotation to 22.25°, painted again and saved the mixed palette.
Transfer a painted prefab with its two materials to empty stores and build again.
The new bake matched the original Quick and baked compressed chain digest
`32ede1d6f59d7c89` (prefix). On four joins, each of three maps, all ten mip levels
and 496 bilinear comparisons per edge, the maximum difference between neighbours
was zero. The physical material and 2D light bindings survived.

Matching edges still cost detail. Mean absolute channel error against the intended
512² images was 2.31 for diffuse, 1.92 for normals and 0.18 for packed inputs.
The 2² diffuse mean was 12.95. The worst individual deviation was 102.93 at 16²
where wrap and join constraints interact. All output pages here have equal density.
In the transferred battle the crossing held together near and far. A soldier moved
17 tiles through it. Two dark bars were visible outside the patch on the original
ground. The unpainted control had identical payloads for all 17 light and shadow
textures and all 12 starter lighting transforms. See KB-210.

## Reload and recovery

Run the transferred map in an isolated game copy with saving enabled. An initial
session produced a quicksave but no readable menu capture. In a fresh run check
the tactical display and console first. The load menu can start on an older game's
tab. Switch to the test game's own tab and verify the selected quicksave against
the new file's header and time before confirming. The transferred map loaded from
the new save and reached the turn-one post-load callback. No pre-existing save was
used. Check the lab profile, original save and both configuration files on exit.

## Portable editor

Stage the editor with its packaged runtime and use an isolated mapmaker workspace.
On a 47 × 53 New map assign the starter and add a baked picture layer. Check a
dry run, apply, retry and a conflicting stale request. The built grid had 2,491
destinations and zero errors. Eighteen tiles carried the same start warning as the
unpainted control, already tracked under KB-209. The stock route warning does not
measure the effect of paint. Both the shell map and the picture map packed with
their two packages and the supplied project. The prefab inspection and half
erase produced a 0.5 weight after retry. Export with assets included the pictured
material and reported no missing files. The additional real Trainyard check
built and checked its valid and deliberately obstructed layouts in a temporary
workspace. All three browser contexts retained the same 333 test hooks.

The tests establish the listed receivers and bindings on LWR. They do not qualify
other shader permutations, roofs, arbitrary static props, unmodified EW, or a
join between independently baked actors.
