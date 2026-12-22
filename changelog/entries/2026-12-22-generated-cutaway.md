### Preview drawn walls, slabs and ground on their own floors

[Floor listings](../../tools/viewer/web/floor_listings.js) apply [the same rules](../../tools/viewer/web/floors.js)
to generated pieces in unchanged, edited and new buildings. A changed mesh, box, mask, collision, hiding
request or building revision refreshes the cutaway. The [preview generator](../../tools/viewer/generated.py)
keeps the boxes of split pieces in the [view mesh](../../tools/viewer/mesh.py). The
[cutaway](../../tools/viewer/web/cutaway.js) uses both halves of a stacked wall to set the clipping height.
The game package is unaffected by this preview change. See the [Buildings guide](../../tools/release/guide/guide.html#buildings).

[Shared Bar cases](../../tools/viewer/tests/generated_listing_cases.json) matched the package readback
for both wall heights, the ground block and the two slab heights. Node checks also exercised mesh
replacement, hiding, removal and a changed neighbouring building. The generated mesh tests checked
the six boxes of a split wall. A separate reviewer repeated the pointer and keyboard checks in Bar and
the prefab builder at widths 1280, 1024 and 800, including a short window. Before and after captures
confirmed the block now hides on floor 1 and returns on floor 2. Selection and focus held, and the
controls stayed reachable with the narrow panel open. A follow-up check found a four-storey wall stopped
cutting down on floors 3 and 4. After correcting the combined clipping height, all five floor settings
matched the two segments. Agents can compare `mapmaker shots floors <key>`
with `mapmaker check build <key> --only floors`. One joined mesh still draws as a unit.
Removed KB-65 from the [open register](../../KNOWN-BUGS.md).
