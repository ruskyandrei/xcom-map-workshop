# EXP-244 · Missing red stripes at the playable boundary

23 December 2026 · Workshop 0.11.1 · LWR 3 lab copy · F-1058 · KB-228

## What draws the stripes

During movement preview, `XGAction_Path` passes the cursor location to
`XComLevelBorderManager.UpdateCursorLocation`. The native routine tests nearby
tiles on the cursor's level against `0x07800000` (test at `0x010175E0`).
The four bits mark +X, −X, +Y and −Y in that order. A tile with none set
contributes no wall. The manager draws the border with instances of
`UI_Cover.Meshes.LevelBorderTile`. The map supplies the tile flags.

The [native tile passes](../native/cover-build.md#1-order-of-work-for-one-tile)
explain why marks can disappear. The battle clears the static flags on
each queued tile. Only the game's full build runs the neighbour check
that sets the four edge bits. The [Workshop grid resize](../../tools/bake/shell.py)
requests a rebuild across the ground. Other edits can also put tiles
in reach of a rebuild volume.

## Test

Compare the stock Landed Abductor Farm Outskirts package with a cleared
variant extended from 98 × 46 × 12 to 98 × 51 × 20. Read the active
tile records and predict the startup queue with
[`rebuild_order`](../../tools/bake/native_copy.py). Count each corner once,
requiring both outward bits there. The stock base package has 284 marked
ground perimeter tiles and queues none through its own volumes.

Stage the variant and landing intro independently in the marked lab copy.
Use a direct battle with a test squad and saving enabled. Compare the
first-turn quicksave with the same package using
[`save_tiles`](../../tools/lab/save_tiles.py). Check the ground edge at
the fence beside two logs and at another landing. The battle log's final
queue size of 32,543 matched the package prediction.

| Tile layer | Perimeter tiles with correct flags in package | Queued on perimeter | Still marked in save |
| --- | ---: | ---: | ---: |
| 0 | 294 | 294 | 0 |
| 1 | 294 | 294 | 0 |
| 2 | 294 | 292 | 2 |
| 3 | 294 | 207 | 87 |

Across all 20 layers the saved border mask matched the prediction at
every perimeter position. Unqueued tiles kept their original bits.
The game reported the same world bounds as the built package.

Beside the logs at (97, 16) and (97, 17), the ground flags changed
from `0xC22825` to `0x422824`. The +X mark and the rebuild seed disappeared.
The floor and blocking bits remained. The layer directly above changed
from `0x8A0001` to `0x0A0000`. To repeat that comparison with a matching
battle save and package, run

```
python -B tools/lab/save_tiles.py <save> <map.upk> --tiles 97 97 16 17 0 --tiles 97 97 16 17 1
```

The cursor read (82, 50, 1) at the north landing and (97, 16, 1) at
the east fence. Both picks had a valid path. At the fence the border
manager reported `bGameHidden=False`, `bCinematicHidden=False` and
`LevelBorderTileRange=4`. No stripes were visible. The overhead views
cropped much of the exterior, so the pictures alone were inconclusive.
Within four tiles either way along each edge the package had nine marked
tiles per site and the turn-one save had zero at both.

## Implications for a fix

On layer 0 an additional 69 tiles on the old far row (45) carried +Y
marks inside the enlarged grid. All 69 lost them in this battle. At
layer 3, 24 interior marks survived. Check the final perimeter when
reconstructing flags. Copying all old marks could draw a false edge.
Simply dropping the rebuild would also skip updates to movement and cover.
No workaround that restores the stripes was tested.
