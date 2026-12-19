# EXP-192 · A placed model's baked light in the game, a cut model, glow 3 and what the models cost

19 December 2026 · LWR 3.00.01, the LWR v3 lab copy (`--game lab3`) · three hidden runs ·
[F-573](../findings-register.md#rendering) to [F-581](../findings-register.md#rendering)

The game run of the asset library's stage L3a (built offline in F-570 to F-572). The editor's page now draws a placed
model in its Build's baked light, mesh by mesh. This run asks whether the game draws those lightmaps on the same
faces the page shows, for a single mesh, a sized and mirrored mesh and a model the Build cut into two meshes; whether
a slot's glow strength reads in the game; what the models add to the game's memory against the same map built
without them; and what the tiles under the mirrored placement's overhang are (left from EXP-191).

## What was built

- **The model**: a model of about 21,000 triangles in three parts, one material (colour, normal and a packed mask, a
  cyan glow), imported into a scratch assets folder three times: as imported (glow 1, light density 0.2); with its
  one slot's glow at 3; and at a light density of 1.0, which makes the Build cut it into two meshes at its own size.
  Collision filled boxes of 24 units, as in EXP-191.
- **Three projects on URB_Bar**, each placement on a hint piece with a texture lightmap (F-572), all baked:
  - **B** `URB_Bar_L3aB`: the glow 1 model at (-1728, -1100, 0), unturned, its own size (one mesh, lightmap 132 by
    848 texels); the glow 3 model at (-1728, -300, 0), turned a quarter, scale (-1.5, 1.5, 1.5) (one mesh, 252 by
    768). The places of EXP-190 and EXP-191's two placements.
  - **C** `URB_Bar_L3aC`: the glow 1 model at (-1728, -1100, 0) again; the density 1.0 model at (-1728, -300, 0),
    unturned, its own size, built as two meshes (4,698 triangles, 852 by 1,020 texels; 16,290 triangles, 940 by 908).
  - **A** `URB_Bar_L3aA`: the control, no models (its only edit Long War's alien density).
- **The page's pictures** to compare against: each placement view drawn twice in the Game look, in the Build's baked
  light and live (the models' light layouts refused): B both placements from the east, B the larger one from the
  west beside the street lamp, C the cut one near and close. Baked, the turret's top faces take the lamp's warm light;
  live they are a flat, cooler grey.
- **Staged** one at a time into lab3's test slot with `lab_install.py install <package> --game lab3`. lab3's
  `LWRMapPacks\Billys_Fix_Pack_V2` was moved aside (a rename on the same drive) before the first run and put back
  after the last (both checked with a listing: 50 files each way).
- **The runs**: `hidden_game.py --game lab3 --map <map> --squad tools/viewer/tests/squad_default_lwr.txt --out
  <out> --timeout 7000 --step "waitlog 240 m_bTacticalIntroDone" --step "wait 50" --step "key 0x91" --serve 1800`
  (no saving), sessions B (about 1,350 s), C (about 970 s) and A (about 270 s), each ended by `send <out> quit`.
  Turn 1 after about 150 to 190 s each.

## What the game did

1. **Loads clean: passed.** B reached turn 1 with both placements drawn. The log names the meshes only in the
   convex cooking note every piece logs and in F-484's `ZELC` lines (the larger placement with the street lamp
   inside it, the smaller with a soldier standing against it at the start); C's log the same for its three meshes.
   No line about a default material, a lightmap, a shadow map or a shader. Every `Failed` line (`Texture
   None.undefined` 20 times, the shell's UI imports, the IME movie, a meld canister, the visibility updates, two
   `Tile.Z out of range`) is of a kind and count EXP-191's log has.
2. **The baked light against the page's pictures: passed.** The game's views at camera yaws 25 and 190 frame the
   page's east and west pictures. (In the page's east picture the near placement is the larger, glow 3 one, with the
   lamp inside it, and the glow 1 one stands against the truck beyond; the game frames the same.) Face by face the
   game lights what the page's baked picture lights and not what the live one does: the turret's top round the lamp
   warm and the brightest, the slopes below it mid grey, the canisters' end caps grey, the rack's vented face and the
   base's sides turned from the lamp dark; the glow 1 placement in the dark car park dark blue-grey, as on the page.
   From the west, game / baked / live mean brightness: turret top 72 / 59 / 36, end caps 43 / 50 / 39, vented face
   26 / 29 / 29; from the east the turret's top is brighter than its slope in the game (66 against 43) and on the baked
   page (60 against 52), the other way round on the live page (51 against 55). The game is a little more contrasted.
   No black, blotchy, smeared or swapped patches. **The mirrored one**: from straight above, the lamp's heads stand
   over the rack's end on the pavement side of the gun's axis; the base's corner caps on that side read 59 to 66,
   their mirror partners on the street side 34 to 48, the same way as the ground's light pool: its lit side faces
   the lamp, not flipped.
3. **Glow 3 beside glow 1: passed.** Close, the glow 3 tubes are bright cyan with a near-white band across each
   middle and a cyan halo: bright pixels average (130, 232, 250), luminance 211, hue 189. The glow 1 tubes are a
   saturated blue-cyan: (51, 155, 244), luminance 139, hue 208. In one picture holding both, 184 against 138. Glow 3
   also stands under the lamp, glow 1 in the dark.
4. **Memory with models: read.** `ListTextures`: the model's three textures as in EXP-190 and EXP-191 (682 + 682 +
   170 KB, not streamed, each used twice); each placement's own two lightmaps, 256 by 1,024 at 170 KB each, not
   streamed (680 KB in all against the manifest's 701,076 bytes); `Total size: Current= 193557 Max= 469515
   Count=2381`. `obj list class=StaticMesh`: the two meshes at 1,389,484 and 1,389,004 bytes; the listing's totals
   `StaticMesh 462 10869K` and `507 Objects (12.660M / 12.660M / 12.660M / 0.000M)`. `stat memory` printed nothing;
   `MemReport` gave `AllocatedFromOS 1079.11 MB` and `239440 Objects (95.528M / 97.143M / 769.316M / 297.751M)`.
   The manifest's `assetWeight`: 2,790,314 bytes on disk and 5,080,875 in memory (each mesh 1,329,576 / 1,330,056
   with a body setup of 72,338, textures 1,574,731, light 4 x 175,269).
5. **The tiles under the gun barrel's overhang: one as stored, two refused.**
   - (-1489, -241): walked there, the soldier stands at z 83.15, the pavement's height (the cursor reads 80 there as
     on the pavement tiles beside it): on the ground, not raised by the model; in cover, value 50, flags 0x404, high
     cover on -X, as the Build stored. EXP-191's "16 above the street" is the kerb.
   - (-1489, -337): no path (the cursor at ground height, `PathActionEmpty: True`), and a teleport there did nothing;
     from close by the cursor takes the barrel's top (z 234). No soldier can stand there.
   - (-1393, -337): no path either (`PathActionEmpty: True`); EXP-191's teleport there did nothing. No soldier can
     stand there. The Build stored both free; at that scale the barrel's box covers the 40 units of those tiles
     nearest it, 46 to 106 above the street (F-579, KB-115).
6. **Two meshes lit as one: passed; the lamp post's shadow and finer shadow: unclear.** The cut falls between the
   base (mesh 1) and the turret, gun and rack standing on it (mesh 2). Near, close and from above, the base's top is
   lit evenly up to the turret's skirt and the rack's foot: no step, seam, gap or doubled surface where they meet.
   Close, game / baked / live: the turret's slope 65 / 65 / 44, its top 52 / 43 / 31, the base's top 48 / 45 / 31.
   The lamp post's shadow across the turret's top shows as a band neither on the page's close picture nor in the
   game's at that view; from above the game shows one small crisp dark mark beside the post's foot. The plain
   placement beside it stands in the dark car park under the truck's box with no shadow to compare.
7. **Both meshes solid: passed for what was asked.** A move ordered onto the middle tile (-1681, -337): the game
   will not put its cursor there (it takes (-1777, -433)). A soldier on (-1777, -433), at the base's -Y edge, stands
   at ground height, in cover, value 50, flags 0x1001: high cover on +Y, towards the base. Seen with it: the one box
   of mesh 2 past the base, the gun barrel's (9 to 49 above the street at this size, 40 wide), gave no cover on either
   side, and a one-tile move from one side of its line to the other ended on its target; the `ZELC` lines name only
   mesh 1. Whether mesh 2's boxes are in the game's collision is open (F-580).
8. **The control: passed.** Turn 1 reached; the car park from the same east view with no models: the lamp's warm pool
   on the pavement and kerb, the asphalt dark round the meld canister. The same readings after the same camera moves:

   | | with models (B) | control (A) | B minus A |
   | --- | --- | --- | --- |
   | the model's textures (KB) | 1,534 | 0 | 1,534 |
   | lightmaps (count, KB authored) | 184, 18,076 | 180, 17,396 | 4, 680 |
   | shadow maps (count, KB authored) | 56, 15,947 | 54, 15,265 | 2, 682 |
   | every other texture (KB authored) | 431,102 | 431,102 | 0 |
   | `ListTextures` total, authored / current (KB) | 469,515 / 193,557 | 466,619 / 190,885 | 2,896 / 2,672 |
   | `obj list` StaticMesh (KB) | 10,869 | 8,155 | 2,714 |
   | `MemReport` StaticMesh / Texture2D (KB) | 15,762 / 194,032 | 13,051 / 191,763 | 2,711 / 2,269 |
   | `MemReport` `AllocatedFromOS` (MB) | 1,079.11 | 1,053.26 | 25.85 |

   The two placements add 5,744,640 bytes (textures 2,896 KB, meshes 2,714 KB), against the manifest's 5,080,875:
   13 % more. The two extra shadow maps, one a placement at 256 by 1,024 and 341 KB, are not in `assetWeight`
   (F-577, KB-114); without them the game's count is 0.7 % under the manifest, which also counts the body setups the
   game's lists do not show. `AllocatedFromOS` moves with the moment and the aliens and tells nothing at this size.

Seen in passing (no check asked):

- The squad started in the car park east of the glow 1 placement in session B, by the bar in C and A: the start is
  not the same each run.
- In C a teleport near the cut placement revealed three pods; one Sectoid took cover against the base's east side
  (value 30) and stood there through the checks.
- A teleport onto the open-looking car park tile (-1297, -529) did nothing; `aim` refuses the soldier's own tile;
  after a `key T` zoom and a later `key G`, `aim`'s camera came in very close (F-581).

## What it means

- The editor's baked picture of a placed model is what the game draws: the same faces lit by the same lamp, for a
  plain mesh, a mirrored and scaled one (its light not flipped) and a model cut into two meshes (lit as one).
- A slot's glow strength reads in the game: glow 3 is clearly brighter than glow 1 and still cyan, paler at its
  brightest.
- Two placements of this model cost the game about 5.7 MB; the Build's figure misses their shadow maps (KB-114).
- A box of a model hanging over a tile below head height closes the tile in the game though the Build stores it free
  (KB-115).

## Left open

- The lamp post's shadow across the turret, and finer shadow at a higher light density: a like-for-like pair (one
  place, two densities) under a light with a clear shadow.
- Whether a cut model's second mesh blocks on its own (F-580): a model whose second mesh alone covers a whole tile,
  or the package's body setups read back offline.
- The mirror of the geometry itself (F-491), the quick and stage builds, plain Enemy Within.

The runs' pictures, logs and comparison crops stay in the lab folder; none is kept in the repository.
