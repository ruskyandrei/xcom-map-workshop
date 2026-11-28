### Cover blocks and blockers up to 128 tiles across; invisible floors stay at 16

A cover block or blocker could be at most 16 tiles across each way (Discord S26: one long blocker to wall off an
area, in place of several side by side). 16 was a bound chosen with the first whole-tile records: the Build makes a
block as one box mesh of its own size, with one hull, no lightmap and one rebuild volume, at any size (ground shapes
are already one collision piece up to 64 tiles). An invisible floor is one actor a tile, so it keeps its bound.

- **Changed:**
  - [compiler.py](../../tools/editor/compiler.py) `COVER_RECIPES`: `maxTiles` 128 (the made walls' and floors' own
    bound), a new `flatMaxTiles` 16 for the floor, and `heightReach` (16 tiles, the heights' reach as it was, so the
    raise doesn't loosen it); `cover_shape` reads the bound of its kind, and a malformed record's reason names both.
    No recipe version and no project schema: the size is a check on the record, and every version reads it.
  - [cover.js](../../tools/viewer/web/cover.js) `coverAcross(recipe, type)`, the page's one reading of the bound: the
    handles stop there (`resizedCover`), and [cover_wiring.js](../../tools/viewer/web/cover_wiring.js)'s
    `validCoverValues` and the Add panel entries' words read it ("up to 128 tiles across, so one long block can wall
    off an area"; the floor's "up to 16").
  - The guide's cover sizing paragraph and [tools/viewer/README.md](../../tools/viewer/README.md) say the new bound.
- **Checked:**
  - `node` ([cover_test.mjs](../../tools/viewer/tests/cover_test.mjs)): a drag grows past 16 tiles and stops at 128, a
    floor stops at 16, an older recipe's 16 kept.
  - `editor` ([test_compiler.py](../../tools/editor/tests/test_compiler.py)): the recipe the page gets; too wide at
    129 tiles and a floor at 17, in tiles and in units; heights past their reach; a 64-tile blocker, one turned 45
    degrees, a 128-tile block and a 16-tile floor compile with their boxes.
  - `bake -k cover` ([test_cover_blocks.py](../../tools/bake/tests/test_cover_blocks.py)): a 64-tile blocker and one
    turned 45 degrees built in URB_Bar: one actor each on a box mesh and hull of its size, one rebuild volume over the
    tiles it crosses (the part past the map's edge has none).
  - The browser's `cover` check ([browser_smoke.py](../../tools/viewer/tests/browser_smoke.py)): a block dragged past
    16 tiles grows, stops at 128; a floor stops at 16.
  - Two projects for the game check (a 64-tile blocker across URB_Bar as it is, and on the Bar cleared with a ground
    patch) build offline with `build.py --quick`.
- **Known gaps:** the battle's start with a long block's wide rebuild is for the game check. An older editor opening a
  project with a block past 16 tiles leaves it out of its Build with the reason (as with any newer record), which the
  release notes should say. The height stays 8 tiles.
