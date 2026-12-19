# EXP-197 · The asset view's light against the game: a model's baked light, its Bake preview and its live light

19 December 2026 · LWR 3.00.01, the LWR v3 lab copy (`--game lab3`) · one hidden run ·
[F-640](../findings-register.md#the-asset-views-light-the-asset-library-plan-stage-l3b) to
[F-646](../findings-register.md#the-asset-views-light-the-asset-library-plan-stage-l3b)

The game run of the asset library's stage L3b trial (built offline in F-631). Stage L3b's asset view shows a model as
the game should draw it: a Game look, a Bake preview (the Build's own light bake of the model on its stage) and live
light, under "As in map" a chosen map's sun, sky, fog and grade. This run sets those pictures beside the game's, so the
editor can say how far its preview is to be trusted, and settles F-630 (KB-123): with live light the page draws a
model's sun-facing sides nearly black, while its Bake preview lights them.

## What was built

- **One baked map**, `URB_TruckStop_EWI_L3b` (23.6 MB), on the day-lit URB_TruckStop_EWI, whose sun stands 39.8
  degrees up in the south-east. On the asphalt lot at the grid's east edge, all unturned:
  - the specimen model (about 21,000 triangles) at the import's size, one mesh, at (2850, -1060, 0);
  - a copy 1.5 times larger at light density 0.6, which the Build cuts into two meshes interleaved by triangles, at
    (3507, -1530, 0);
  - a copy of the map's pallet of painted metal drums between them, at (2990, -1500, 0).
- **The editor's pictures** (kept privately with the trial): the asset view under As in map for this map, the Game
  camera's first turn (looking north-west, the sun behind, 38.25 degrees down) at zoom 1 and close, each model live
  and with a Bake preview; the map view's pictures of the placements in their Build's light.
- **Staged** with `lab_install.py install <package> --game lab3` (the test slot). lab3's
  `LWRMapPacks\Billys_Fix_Pack_V2` was moved aside (a rename on the same drive) before the run and put back after it
  (both checked with a listing: 50 files).
- **The run**: `hidden_game.py --game lab3 --map URB_TruckStop_EWI_L3b --squad tools/viewer/tests/squad_default_lwr.txt
  --no-aliens --out <out> --timeout 7000 --step "waitlog 240 m_bTacticalIntroDone" --step "wait 50" --step "key 0x91"
  --serve 1800`; about 1,135 s, ended by `send <out> quit`. Fog lifted (`console ToggleFOW`). Pictures at 1280 by
  720 from the play camera at its default zoom, `SetCameraYaw 340` looking north-west (the editor's view) and 160
  looking south-east, closer by `key T`, and one straight down.
- **Numbers**: the mean colour of a small patch on a named face (the front corner post's middle face between its red
  stripes, a plain panel of the base's south face and of its east face, the drums' upper barrel, the asphalt), picked
  by hand on gridded crops of the game's picture and each editor picture, read with Pillow. Luma is
  0.2126 R + 0.7152 G + 0.0722 B on 0 to 255; warmth is R over B.

## What the game did

| # | Check | Result | Evidence |
| --- | --- | --- | --- |
| 1 | Everything is there | passed | Both models and the drum pallet stand where the table says, in the map view's layout; textured, grey paint with red trim, canisters and gun panels glowing cyan. The Build's baked tiles put the small model's filled tiles at x 2735..2927, y -1105..-1009; the soldier's moves agreed. |
| 2 | Sun-facing sides, small model | passed | Plainly lit, grey paint and red trim. Luma game / Bake preview / live / map view: south face 65.7 / 25.1 / 3.2 / -; east face 54.3 / 22.7 / 3.4 / 10.1; corner post 73.5 / 57.2 / 54.2 / 59.0. The game is the Bake preview's picture, not the live one, but lighter (F-640, F-641). |
| 3 | Sun-facing sides, large model | passed | As the small one: corner post 69.0 / 56.8 / 53.4 / 62.0; south face 54.6 / 26.5 / 2.8 / - (F-640). |
| 4 | The cut model's seam | passed | Near and close (`key T 1`, `key T 2`): every flat face one even tone; no line, step or patchwork where the two interleaved meshes meet (F-643). |
| 5 | Shaded sides | passed | From the south-east: the north and west sides dark grey, not black, texture readable, a little blue: the large model's north-west post 42.7 (warmth 0.91), the shadow on the asphalt 36.3, sunlit asphalt 73.7. No editor picture shows these sides; the game's shaded side is lighter than even the preview's sunlit base faces (22.7 to 26.5) (F-642). |
| 6 | Shadows on the lot | passed | Each model's shadow solid and sharp-edged, north-west of it, its outline readable; from above the large one reaches about 200 to 250 past its north-west side (the sun's height and the model's 217 give 260). The editor's pictures look along the sun and hide the shadows, so their size was judged against the geometry (F-643). |
| 7 | Next to the game prop | passed | The model and the drums in one frame in the same light; the model not darker than the preview showed, lighter: its lit faces 54 to 74, the drums' barrel 38.8 (warmth 2.08); in the map view 59.0 and 59.5 (warmth 2.71). The game draws the drums darker and less red and the model lighter and less warm than the editor (F-644). |
| 8 | The scene's grade | failed | Both warm afternoon light, but the asset view's As in map pictures are clearly darker and browner: the same lit faces 0.78 to 0.82 of the game's luma on the corner post and 0.38 to 0.49 on the base's faces; warmth 1.41 to 1.46 against the game's 1.24 to 1.29; the post against the base's faces 2.3:1 to 2.5:1 in the preview, 1.1:1 to 1.4:1 in the game. The asphalt reads alike in the game and the map view (41.1, 42.8) (F-641, KB-125). |
| 9 | Collision and cover | unclear | Three tiles south of the small model: (2831, -1393) high cover toward -Y from the drums and the canister there (50, flags 0x2202); (2735, -1297) and (2927, -1297), the latter against the base's south face in the picture, no cover (0, flags 0). The Build's baked tiles store the same: no cover on row y -1297, the model's cover on row y -1201, which is the base's apron and looks like part of the model. No soldier stood on a tile given the model's cover (F-645). |

Second takes: check 9 only (the first pass's tile was two rows off the model; the second tried two tiles of the next
row, which the pictures showed against the base). Check 4's whole-model framing (`key T 1`) was taken in the first
pass beside the closer one.

## Seen in passing

- While a soldier stood beside the small model, F-484's `ZELC ... returned normal with incorrect length` line named
  its mesh and the soldier's pawn 44,818 times (about 100 a second, until the quit); the large model's meshes none.
- Hidden-run traps (F-646): `console ShowHUD` leaves the game's interface; after `goto` or `aim` the camera's yaw is the
  play camera's own again; on URB_TruckStop_EWI `SetCameraYaw 340` looks north-west and 160 south-east.

## What it means

- **The page's live light is wrong, the Bake preview right** about which faces the sun lights (KB-123 is a page bug):
  the game lights the sun-facing sides the live picture draws at 3 of 255.
- **The Bake preview can be trusted for the pattern, not the levels.** Which faces are lit, where the trim, glow and
  cast shadows fall, and that a cut model lights as one, match the game. Its brightness and warmth do not: the game is
  lighter (1.2 to 1.3 times on the corner post's face, turned to the sun; 2.1 to 2.6 times on the base's south and east faces, which it strikes at a slant) and less
  warm, its shaded sides lit by the sky, which the blank stage lacks.
- **Collision and cover were not judged**: the run agreed with the Build's stored tiles where it looked, but did not
  stand a soldier where the model gives cover.

## Left open

- A soldier on a tile the Build gives the model's cover ((2927, -1201) or (2735, -1201)), and why the row against the
  base's south face has none (the base's apron fills part of row y -1201; whether that is F-318's gap).
- An editor picture of the shaded sides (the asset view turned to look into the sun) to set beside check 5's.
- Where the preview's darker, warmer levels come from: the asset view's grade, its exposure, or the bake's sky.
- Plain Enemy Within and a quick build were not played.

The run's pictures and logs stay in the lab folder; none is kept in the repository.
