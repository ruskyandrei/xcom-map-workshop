# EXP-207 · The trial map in the game

20 December 2026 · LWR 3.00.01 (`--game lab3`) · one hidden run on the first XCOM turn ·
[F-984 to F-989](../findings-register.md#the-trial-map-in-the-game-exp-207)

The trial map puts two identical signs in a house, three decks in a pavilion and three material checks by the
landing. It tests the asset library review's fixes on one baked New map. The build is stage R8's revision 20.
The closing test map's two packages matched EXP-206's byte for byte, so it was left out.

## What was played

- Checked the map (7,038,744 bytes, SHA-256 starting `02C853ED`) and dropship intro (5,764,383, `19D00C1B`) against
  the build hashes before and after copying both into lab3's `CookedPCConsole`. Added the package README's
  `Maps=` and `LZArray=` lines to `DefaultMaps.ini` and `DefaultLZMutator.ini` with CRLF kept (F-883).
  No test slot or change to a map pack.
- Ran `hidden_game.py --game lab3 --map <map> --squad tools/viewer/tests/squad_default_lwr.txt --out <out>
  --timeout 7000 --step "waitlog 240 m_bTacticalIntroDone" --step "wait 50" --step "key 0x91" --serve 1800`.
  Twelve aliens active, all well away from the checks. Lifted the fog and hid the interface with `ToggleFOW` and
  `UIToggleVisibility`.
- Tile centres are x = -2065 + 96 i, y = -1297 + 96 j. Read the cursor's `Location`, `m_iRequestedFloor` and
  `m_fBuildingCutdownHeight` together at the aimed tile, before `aim` puts the camera back. The cursor reads 64
  above the surface. A soldier's `XGUnit Location` can differ by several units.

## The house

The first soldier walked from (3, 23) through the door to (3, 20), three tiles, ending at z 86. On tile (4, 20)
the cursor read z 272 on requested floor 1 with the soldier outside and z 80 on floor 0 with him inside. The
cutdowns were 390 and 198. Those are the upper floor at 208 and ground floor at 16, with breaks two units below
the roof and upper slab respectively. The first two pictures framed the doorway and missed the signs.

The second camera showed a very dark interior and a scroll left both views on the ground floor. In a follow-up
the soldier stayed inside. Used `aim` at (4, 20) on each storey again, then
`SetOverheadCameraParameters 36 1500 -68 | SetCameraYaw 158` on the soldier. Used `viewmode unlit` to see the
pieces and `getall StaticMeshComponent HiddenGame` for their visibility flags. The camera moved the cursor off
the original pick. The house's `LastShownFloor` stayed the same between each pick and picture.

| Picture | Requested floor, cutdown in picture, house floor | Objects in view | Objects with `HiddenGame=True` |
| --- | --- | --- | --- |
| `h-upper-compare` | 1, 384, 2 | Both striped signs H1 and H2, upper cyan crate H4. The slab covers the crate H3 below. | None of the four |
| `h-lower-compare` | 0, 192, 1 | H2 alone in the air, H3 beside the soldier. The upper floor and walls are gone. | H1 and H4 |

**Passed (F-984).** H1 and H2 collide with nothing. Only H1 was placed with `hides=True`. The crates have
collision and each follows its own floor. The unlit pair tests visibility alone.

## The decks

The three decks stand in a single-storey pavilion within a building volume. The map supplies the cursor floors
there (F-135). Each plate is 192 square, 16 thick and has Floor on. The second soldier started at (7, 22).
The table gives the cursor's z and cutdown, rounded to the nearest unit. Each pair was read at the pick.

| Deck | Tile | Floor 0 | Floor 1 |
| --- | --- | --- | --- |
| P1, top 184 on separate posts | 7, 20 | 64 / 166 | 248 / 384 |
| P2, top 288 on separate posts | 10, 20 | 64 / 270 | 352 / 384 |
| P3, top 184 and legs in one model, from (7, 22) | 13, 20 | 64 / 192 | 64 / 384 |
| P3, from (13, 22) | 13, 20 | 64 / 166 | 248 / 384 |

**Passed (F-985, F-986).** The long pick on P3 read the ground on both storeys. With the soldier two tiles
from P3, the same offset as for P1, the same tile gave P1's readings. The ground and top are both selectable.
The long pick alone would have missed this.

P1's other front tile (8, 20) also read 248 / 384 on floor 1. From (7, 22) the soldier took the ladder to
(7, 20) with `goto` on floor 1, rising from 67.19 to 251.19. His legs and selection ring are on the planks in
`p1-on-top`. With him there, (8, 19) on floor 0 still picked the ground at 64. The cutdown there read 192.

## The materials

These three pictures used normal lighting with the cursor on floor 0. All passed.

| Picture | What the game drew |
| --- | --- |
| `v1` (F-987) | The left fence has a six by four checkerboard of openings. The lower left cell is solid. Ground or sky shows through every other cell. A few specks remain at the outer edge against the sky. The reference fence is whole. |
| `n1` (F-988) | Both grey panels show six by four studs. The left panel at normal strength 3 has visibly brighter highlights and darker shaded sides than the reference at 1. |
| `m1` (F-989) | The wall's shade crosses the plain-to-lined join in an unbroken diagonal and reaches the top in the middle band. No seam at that join in light or shade, or at the shaded join with the dotted band. A faint vertical line runs inside the middle band. |

## Limits and cleanup

The house was checked for cutaway, the decks for picking and one climb. The reason for the long pick's different
reading is open. The test covered no breaks, saves, quick builds or plain Enemy Within.

Ended with `send <out> quit`. The game unmuted and closed, with no temporary DLLs left. Both original INI files
were restored and their SHA-256 hashes matched the backups. The two package files remain staged. The pictures,
logs and report stay in the lab folder.
