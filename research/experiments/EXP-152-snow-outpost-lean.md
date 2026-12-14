# EXP-152 · Sight around the Snow Outpost garage

14 December 2026 · [F-396](../findings-register.md) · KB-87 · offline

The report shows a soldier with a full shield at the end of the garage nearest the truck.
The fence behind the soldier, the wall with one window, the roof cargo and the gap to the
trailer identify the corner. The Scout appears intact. A hidden drone marker beside the
garage gives neither an exact target tile nor a flight height. The check below separates
the ability to lean from visibility of any particular drone.

## Packages and positions

Read the two Snow Outpost packages in each of LWRExtended v3 and v4 and the two later
full builds (landed revision 15, crash revision 17). The installed packages matched the
v4 copies by SHA-256. Use [Loaded](../../tools/bake/diagonal_keep.py) for the stored
cover and the joined walls as built. Compare the stored flags with
[direction](../../tools/bake/tile_rule.py) for +Y. Tile coordinates are zero-based.

| Position | Floor tile | Stored cover in all six | Forward check at Z 227 |
| --- | --- | --- | --- |
| Window wall, truck end | (18,36,2) | `0x1` | X 1939, hits both walls |
| Window wall, opposite end | (11,36,2) | `0x1` | X 1131, hits both walls |

Both positions give full cover without a step-out. At the truck end, the cover point
is (1871,−53,131). The two lateral lines at 60 and 96 above the floor clear the corner.
The floor to the side is also at 131. The forward line starts 68 units sideways at
(1939,−53,227). It meets the window wall at Y −12 and the side wall near Y −10.05.
At X 1940 the line still hits. At X 1941 it clears. The adjacent tile centre at X 1967
therefore gives a misleading impression of the clearance needed. The side wall itself
already gives a step-out back around the corner at (19,37,2), flags `0x4004`.

The wall axes meet at X 1928.9497. The extra 12 units to the outer face take the corner
to X 1940.9497, nearly two units past the test line. At the other end the wall extends
from X 1140.7601 to X 1128.7601, just over two units beyond its test line.

## Trial on project copies

Keep the window in place. Move the truck-side wall (`copy95`) from X 1928.9497 to
1920 and shorten the window wall (`copy94`) to meet it by setting its local `x0`
from −8.9497 to 0. Leave the opposite end unchanged as a control.

Check the first line of `mapmaker cover why <key> 18 36 2 11 36 2` on the relevant
build. The [command's tile report](../../tools/mapmaking/cover_checks.py) shows the
stored cover word separately from the directional sweep. For the sight comparison
use the [tile walk](../native/line-of-sight.md) from the soldier's eye (18,36,3)
and any allowed step-out, with the lane unoccupied and the targets in range.
Read the low byte of each viewer word. Fog alone does not establish unit visibility.

Use 21 target eye tiles along the lane at X 19, Y 37 through 43, levels 3 through 5.
For controls, try the same targets from the adjacent floor (19,36,2) and five targets
behind the solid wall at X 18, Y 38 through 42, level 3 from the reported position.
The adjacent floor has no cover, so moving there would expose the soldier.

## Results

| Offline check | Landed before | Landed trial | Crash before | Crash trial |
| --- | --- | --- | --- | --- |
| Cover at (18,36,2) | `0x1` | `0x101` | `0x1` | `0x101` |
| Lane visible from corner | 0/21 | 21/21 | 0/21 | 21/21 |
| Lane visible from adjacent tile | 21/21 | 21/21 | 21/21 | 21/21 |
| Behind wall visible from corner | 0/5 | 0/5 | 0/5 | 0/5 |

In both Quick Builds the only changed cover flag was the left step-out toward +X on
(18,36,2). Each newly visible lane position had only the +X source bit (`0x10`),
from (19,36,3). Across each map the static flags and floor positions matched the
original full build. Twelve cover points shifted with the side wall, in columns
18 and 19 on rows 37 through 42. The opposite corner still lacks its lean.

These were temporary copies. No project, installed map or pack was updated. There was
no battle save from the report, so the exact drone sight line remains unverified.
Check both ends in a fresh battle after a map edit, including the window, the roof
edge and the junctions with the other walls.
