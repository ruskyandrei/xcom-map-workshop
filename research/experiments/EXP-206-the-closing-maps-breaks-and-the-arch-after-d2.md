# EXP-206 · The closing test map's breaks and the arch's corner after stage D2

20 December 2026 · LWR 3.00.01, the LWR v3 lab copy (`--game lab3`) · two short hidden runs, no saving ·
[F-900 to F-907](../findings-register.md#the-closing-test-map-after-stage-d2-exp-206); KB-158, KB-161

EXP-205 played the asset library plan's closing test map and left one failed check (the low wall's cut faces draw
pure black, KB-158, F-881) and one unclear thing (a thin black line down a corner of the arch's west leg, F-878).
Stage D2 read both offline (F-884 to F-887), fixed two things in the bake (texels traced through their own wall,
F-884; texels a sliver triangle of a light chart reads, F-886), rebuilt the closing test map and built a control
trial. This run looks at what the game draws now.

## What was played

- **The closing test map**, rebuilt by D2 with both fixes (baked), and **the control trial**: a New map at the closing
  map's hour with its height fog on and five walls of the game's CROWN look on grass: W1 a low wall along y (column
  17, rows 10 to 13) with a coping laid on it as a made wall of its own, W2 the same without a coping (column 14), W3
  a low wall along x (row 18, columns 9 to 12), W4 and W5 storey walls (not used). Neither was rebuilt for the run.
  Tile middles on both: x = -2065 + 96 i, y = -1297 + 96 j.
- **Staged by the packages' READMEs** (F-883): the four package files copied into lab3's `CookedPCConsole` (the closing
  map's first build there replaced; sizes compared after copying), both maps' `Maps=` lines added after the last
  `Maps=` line of `[XComGame.XComMapManager]` in `DefaultMaps.ini` and both `LZArray` lines appended to
  `DefaultLZMutator.ini`, CRLF kept, copies of both files taken first. After the last run both files were copied back
  and hashed equal to the copies; the four package files stay in `CookedPCConsole`. `Billys_Fix_Pack_V2` stayed in
  place.
- **The runs**: `hidden_game.py --game lab3 --map <map> --squad tools/viewer/tests/squad_default_lwr.txt --out <out>
  --timeout 7000 --step "waitlog 240 m_bTacticalIntroDone" --step "wait 50" --step "key 0x91" --serve 1800`, about
  820 s and 635 s, each ended by `send <out> quit`. No turn ended; nothing saved or loaded.
- **Aliens**: eleven Sectoids active from turn 1 on the closing map (one in the yard at 13, 11, one at 18, 10 by the
  low wall), eight on the trial (two beside W1, one beside W3). None was harmed (every blast `ExplodeIt 96 0 35`,
  damage 0).
- **Readings**: pictures by `ViewLocation` with the fog lifted (`ToggleFOW`) and the interface hidden
  (`UIToggleVisibility`, which leaves the cover marks and move lines drawn); colours read as the median RGB of a box at
  a face's middle. The order on the closing map: the arch's corner and the four angle pictures first, the blasts
  after.

## Results

| Check | Result | Evidence |
| --- | --- | --- |
| 1. The low wall's break | passed (as read) | Broke through about two tiles as before. Both cut faces pure black, (0, 0, 4) at their middles: the south piece's toward -y (from the sun) and its broken top, the north piece's toward +y (to the sun, under the coping). No lit strip on either (F-902). |
| 2. The plaster wall's break | passed (as read) | Broke from its foot up, its upper part hanging in two pieces as before. The large piece's cut face (+x and up) the interior material lit, textured dark olive (48, 46, 33); the other piece's cut face (-x, from the sun) black (0, 0, 4). The beige EXP-205 saw on that piece is its face toward the yard, plaster in shade (about 108 to 128, 92 to 113, 74 to 96) (F-903). Needed a second camera: the notes' "from above" framed the ground. |
| 3. The arch's west leg corner | passed | From the south-east (yaw 90) and the south (yaw 120), fov 15: no black line from the impost to the plinth, no crack at its top; a narrower lens showed the dark strip at the leg's edge from the south to be the passage face's soft shadow, the corner itself lit (F-900). |
| EXP-205's four angle pictures | same, less the dark lines | At EXP-205's numbers they frame the same; besides the units, the thin black line along the sandstone wall's crown, the dark band under its lip and the arch's corner line are gone, the line under the plaster wall's crown lighter (F-900). |
| 4. The control trial | unclear in part | W3's cut face to the sun lit (37, 35, 27): passed. W1 and W2 each lost their whole north part, so no face toward the sun was left on either: not read (F-905). The faces turned from the sun draw a flat (15, 14, 14) with the fog on, not (0, 0, 4) (F-904). W1's coping segment stays hanging in the air (F-906). |

## Seen in passing

- The sun on both maps stands on the +x, +y side (shadows toward -x and -y in the game's axes), as D2's read takes it;
  EXP-205's note had the y the other way (F-901).
- The fog on the trial tints its horizon and the flat border beyond the map olive-yellow; the grass inside the map
  reads the same near and far at the play camera (F-904).
- The acacia's leaves and the tall cactus's spines read green and pale yellow in the pictures taken, none black; no
  close-up was compared with EXP-205's.
- The notes' soldier tile for check 2 (10, 12) is the tall cactus's: `TeleportToCursor` there did nothing (F-907).
- The trial's package holds a 6,384,341-byte map file where its notes give 6,388,584; the copy staged and the build
  it was copied from are the same size.

## What it means

- **D2's chart fix shows in the game**: the arch's corner line is gone, and with it the crown lines on the made walls
  (F-886 verified).
- **The low wall's black is the game's rule, as read**: the bake's fix for texels traced through their own wall left
  nothing to see on it, and its cut faces stay (0, 0, 4) (F-885 seen as read; KB-158 stays).
- **A height fog is a weak workaround**: it lifts an unlit cut face to a flat dark grey, about (15, 14, 14), without
  the material's texture, and tints the horizon olive-yellow.
- **A coping laid as its own made wall can be left in the air** when the wall under it breaks (KB-161).

## Left open

- The coping's shade on a low wall's sun-turned cut face in the game (W1 against W2): a blast nearer a wall's end,
  leaving a piece on both sides, would show it.
- Plain Enemy Within and the quick build.

The runs' pictures, logs and report stay in the lab folder; none is kept in the repository.
