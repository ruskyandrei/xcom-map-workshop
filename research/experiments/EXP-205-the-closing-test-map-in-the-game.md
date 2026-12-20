# EXP-205 · The closing test map in the game

20 December 2026 · LWR 3.00.01, the LWR v3 lab copy (`--game lab3`) · one hidden run with saving, one quicksave and
one load · [F-873 to F-883](../findings-register.md#the-closing-test-map-played-exp-205); KB-158

The asset library plan's closing test map, played: a small walled desert yard made on a New map from five imported
models (the arch, the palm, the tall cactus, the small cactus, the acacia) and five materials made from pictures (a
plaster material, the band material, a sandstone material, the sand, the packed earth), built baked. Several things
were seen in the game for the first time: a model's collision from boxes written by hand (the two trees' trunks), a
walk-through model on hulls (the arch), the fix for dark smudges at a model's light chart edges (F-745, F-821), and
materials from pictures over a whole map.

## What was played

- **The map** (an independent map, 26 by 34 tiles, 8 levels, flat; tile middles at x = -2065 + 96 i, y = -1297 + 96 j),
  built baked by the Build and not rebuilt for the run. The yard is tiles 7 to 17 by 10 to 17, open to the south: a
  plaster north wall with the band at its inside foot (208 high under its crown), the arch at (12, 10) with its legs
  on 11, 10 and 13, 10, a sandstone wall east of it, a plaster west wall, a low sandstone wall (72 high, plaster
  coping) on column 17; the palm (8, 12), the tall cactus (10, 12), the small cactus (13, 12), the acacia (16, 13).
  The landing is south of the yard.
- **Staged by the package's README**, not by the test slot (a New map's base has no record in the install): both
  package files copied into lab3's `CookedPCConsole`; the README's `Maps=` line added after the last `Maps=` line of
  `[XComGame.XComMapManager]` in `DefaultMaps.ini` and its `LZArray` line appended to `DefaultLZMutator.ini`, the
  files' CRLF kept, copies of both taken first. `--map <map>` then opened it. `Billys_Fix_Pack_V2` stayed in place
  (no slot shares a name with it). After the run both ini files were copied back and hashed equal to the copies; the
  two package files stay in `CookedPCConsole`.
- **The run**: `hidden_game.py --game lab3 --map <map> --saving --squad tools/viewer/tests/squad_default_lwr.txt --out
  <out> --timeout 7000 --step "waitlog 240 m_bTacticalIntroDone" --step "wait 50" --step "key 0x91" --serve 1800`,
  about 3,350 s, ended by `send <out> quit`. One turn ended (for the walk back through the arch).
- **Aliens**: twelve Sectoids, all active from turn 1 ("Enemy Contact: Unprepared (x1) and Off Guard (x3)"), standing
  in and round the yard (one inside it, two by the low wall, others 1 to 9 tiles off its walls). Four were killed by
  `ExplodeIt 48..64 50 0` on their tiles (three on turn 1, one that walked into the yard on the alien turn); eight
  were left. `ToggleInvincibility` was on for the alien turn.
- **Readings**: cover by `XGUnit m_bInCover`, `m_iCurrentCoverValue`, `CurrentCoverPointFlags` on a soldier
  teleported onto a tile (the walked tiles read the same); walks by `goto`; the path by `DebugPaths` in `aim`'s
  picture; pictures by `ViewLocation` with the interface hidden (`UIToggleVisibility`) and the fog lifted; the
  quicksave's tiles by `save_tiles.py`.

## Results

| Check | Result | Evidence |
| --- | --- | --- |
| 1. It loads clean | passed | Six soldiers at the south landing (tiles 10 to 12 by 28 to 30), the evac frame beside them; dune sand everywhere, no New map floor showing; a pale blue daylight dome with cloud, the map's sand edge against a pale haze, no black anywhere; no stray piece at the base's old landing by the arch (F-873). The intro itself was not pictured. |
| 2. The two layout images' angles | passed | With the game's yaw 90 and 100 for the notes' 240 and 250 (F-883), each picture shows what the editor's shows: the west plaster wall coming toward the camera with the teal band, the arch whole in the north wall, the palm and tall cactus before it, the acacia by the low wall, the path north through the arch; shadows the same way as the editor's. Differences in F-874. |
| 3. Through the arch, the legs | passed | `goto` 12, 12 to 12, 10: stands under the arch at z 71.9 (on its flagstones, not its top), high cover E and W (0xCC0C, 50); on to 12, 9. Back on turn 2: 12, 9 to 12, 12, and the game's path line through the passage (F-875). 11, 11 and 13, 11 high toward the wall (13, 11 low toward the small cactus too); 11, 9 and 13, 9 high toward the wall. The stop at 12, 5 was skipped. |
| 4. Cover; under the crowns | passed | Every tile as the offline read: high at the plaster walls, low on both sides of the low wall, high beside the palm's and the acacia's trunks and the tall cactus, high left and right of the small cactus and low below it. Soldiers walked onto all four crown tiles (9, 11; 9, 13; 15, 13; 16, 12) (F-876, F-877). |
| 5. Light and materials close up | passed, normal maps of the plaster and the sand unclear | No dark smudges or seams on the five models' baked light; one thin black line along a corner of the arch's left leg (F-878). The band fitted once at the foot: teal about 37 units, a diamond frieze about 12 over it, limewash above; the plaster a warm beige in shade, cream white in sun, not pink; a hard edge between the sand and the packed earth (F-879). The sandstone's blocks lit on their top edges (F-880). |
| 6. Blasts at the plaster wall and the low wall | failed | Both break; their outer faces keep their materials. The low wall's two cut faces draw pure black (0, 0, 4), before and after a load; the plaster wall's larger cut face very dark olive, its upper part left hanging over the hole (F-881, KB-158). |
| 7. Quicksave and load | passed | Map, breaks, every unit's place and the daylight dome as before; the save's tiles hold both breaks open (F-882). |

## Seen in passing

- The load list's map picture for this map is the XCOM badge: the log says it found no `UILibrary_MapImages` texture
  for the map's name (no harm).
- Neutral units `XGUnit_0` and `XGUnit_1` moved about the map between readings, as in EXP-202 and EXP-204.
- The acacia's baked shadow on the open sand is blocky, a few large steps across (`c1-horizon`), where the editor's
  is smooth.
- In the save the two west-wall tiles beside the palm (7, 12 and 7, 13) gained the floor bit beside the occupied one;
  not explained.
- `console set XGUnit m_iMovesActionsPerformed 0` did not bring a soldier with no move back into Tab's round.

## What it means

- **The closing test map plays**: it loads from its README's lines alone, its sky and ground are right, the arch's
  hulls let a soldier through and under it with cover from both legs, and the trees' trunks collide from their
  boxes written by hand while their crowns stay open (F-875, F-876).
- **The light chart fix holds in the game**: no smudges on any of the five models, the palm's thin charts included
  (F-878, F-745).
- **The materials from pictures read as made**: the band fitted once at its zone, the plaster's colour, the stone's
  relief the right way up (F-879, F-880).
- **A made wall's break can still draw black cut faces**: the low wall's in the acacia's shade, where EXP-200 saw
  dark but textured faces on the side turned from the sun (F-881, KB-158).

## Left open

- The normal maps' direction on the plaster and the sand: their own painted shading hides it in these pictures.
- Whether the arch's corner line is a light chart seam or the passage's dark seen past the corner.
- Whether the black cut faces come from the acacia's shadow over a face turned from the sun or from the bake of the
  low wall's inside faces (its height is no storey's; F-831's relight).
- Plain Enemy Within, the quick build, where Long War puts its pods on this map, the intro itself.

The run's pictures, logs, save tile listing and report stay in the lab folder; none is kept in the repository.
