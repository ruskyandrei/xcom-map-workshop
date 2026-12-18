# EXP-191 · A model's filled-box collision, glow hue and joined mesh in the game

18 December 2026 · LWR 3.00.01, the LWR v3 lab copy (`--game lab3`) · one hidden run ·
[F-486](../findings-register.md#rendering) to [F-492](../findings-register.md#rendering)

The game run of the asset library's stage L1c (built offline in F-530 to F-533). It plays the same two placements on
the same map as [EXP-190](EXP-190-placed-models-in-the-game.md), now built the L1c way: the model's collision is
filled boxes (98 boxes of 24 units a placement, where L1b had three inner hulls), its Diffuse carries the glow's hue
where the mask is lit (EXP-190's glowing parts read near white, F-483), its identical corners are joined, and its
light charts are laid by shared edges. It asks whether the game loads and draws that, keeps the tiles and cover the
Build stored round each placement, walks round the boxes, and what it holds of the meshes.

## What was built

- **The model**: a model of about 21,000 triangles in three parts, one material (colour, normal and a packed mask,
  a cyan glow), imported into a scratch assets folder with the import's default collision, filled boxes of 24 units.
- **The project**: URB_Bar with the model placed twice, as in EXP-190:
  - the first at world (-1728, -1100, 0), unturned, at its own size; it stands partly over the map's own van;
  - the second at (-1728, -300, 0), turned a quarter, scale (-1.5, 1.5, 1.5): mirrored on x and half again as large.
- **The build**: baked, shipped as `URB_Bar_L1cTrial`. Each placement is one mesh of about 30,800 vertices with its
  body setup of boxes; the instance and three textures in `XComMapEdGeo.Materials`. `assetWeight`: 2,790,314 bytes
  on disk and 5,080,875 in memory (meshes 1,329,576 and 1,330,056, body setups 72,338 each, textures 1,574,731,
  the placements' light 701,076). The Build's stored tiles round each placement are in F-533.
- **Staged** into lab3's test slot with `lab_install.py install <package> --game lab3`. lab3's
  `LWRMapPacks\Billys_Fix_Pack_V2` was moved aside before the start and put back after the game closed (both checked
  with a listing: 50 files each way).
- **The run**: `hidden_game.py --game lab3 --map URB_Bar_L1cTrial --squad tools/viewer/tests/squad_default_lwr.txt
  --out <lab>\hidden-runs\exp191-a --timeout 7000 --step "waitlog 240 m_bTacticalIntroDone" --step "wait 50"
  --step "key 0x91" --serve 1800` (no saving). Turn 1 with the squad by the bar after about 140 s; ended by
  `send <out> quit` at about 2,075 s. Soldiers were brought to the placements by `TeleportToCursor` and `key TAB`.

The game's tile middles are the Build's: x ... -1873, -1777, -1681, -1585 ..., y ... -1105, -1009, -913 ...; the
row the trial notes call -624 is -625.

## What the game did

1. **Loads clean: passed.** Turn 1 with both placements drawn in their own textures. The log names their meshes only in
   the convex cooking note every piece logs and in F-484's `ZELC` lines: the second placement with the street lamp
   inside it (its emitter and physics asset), the first with a Sectoid pod the game placed against it at the start
   (the pod and its two Sectoids; they moved off at the reveal). No line about a default material, a missing texture or
   shader map, a body setup, PhysX or kDOP for them; every other `Failed` line (`Texture None.undefined` 20 times,
   the shell's UI imports, the unit visibility updates) is in EXP-190's log at the same count.
2. **The glow's hue: passed.** Close up, the first placement's four tubes glow saturated cyan-blue with a lighter
   band where the light strikes them; on the second the tubes are cyan with a narrow white highlight, the gun rail's
   windows and the turret's slots cyan. Bright glow pixels read in the pictures average (56, 195, 248) on the second's
   gun windows and (53, 152, 243) on the first's tubes in the dark car park (single tube pixels about (50, 177, 255)),
   against about (71, 205, 254) written; the same measure on EXP-190's close shot of the tubes gives (240, 251, 254).
   Where EXP-190's tubes were white with pale blue edges, these are cyan throughout.
3. **The joined mesh's shape and light: passed.** From above (both), from the play camera and close (each): every
   face solid and lit from outside, no holes, no black or inverted faces, no hard shading breaks or seams that
   EXP-190's pictures lack; the curved tubes and hose rings shade smoothly. The baked light sits as on the ground round
   them: the second lit grey under the street lamp, tops lighter than sides, the first dark blue-grey like the car
   park's asphalt; no smeared, swapped or blotchy light. The overhead of the second matches EXP-190's in its light.
4. **The mirror: unclear.** Two pictures from straight above, the first at camera yaw 0 and the second at yaw 90 (the
   quarter turn undone), show the same layout (the tube rack to one side, the gun to the other). Whether the second
   is a mirror image can't be seen: the model is mirror-symmetric across its own x. Read offline from the asset's
   file, each vertex mirrored in x lies on another vertex (mean distance 0.7 mm), and the colour texture reads the same
   at a vertex and at its mirror partner (the few that differ split evenly between the two sides). Both placements
   are right side out (EXP-190 and here).
5. **The first placement's tiles: passed.**
   - (a) Ordered onto the filled tile (-1777, -1009), the game will not put its cursor there: it takes the tile beside
     it, (-1777, -913), so no move into it can be ordered.
   - (b) A soldier on (-1873, -1105): in cover, value 50, flags 0x20101B: high cover on +X, low on +Y, high on -Y, as
     stored. He stands 46 units above the street there; a full cover shield in the picture.
   - (c) A soldier on (-1873, -913): in cover, value 30, flags 0x400222: low cover on -Y; a half shield.
6. **The second placement's tiles: passed.**
   - (a) A move onto (-1681, -337), in its middle: the cursor rests there at ground height with no path, and the
     soldier did not move.
   - (b) A Sectoid held (-1969, -433) and read high cover on +X (flags 0x808, value 50); a soldier put on
     (-1969, -337), which the Build also stored as high cover on +X, read the same (flags 8, value 50).
   - (c) A soldier on the gap tile (-1873, -625) stands there with no cover (flags 0, value 0, no shield): the gap the
     compiler's `cover-gap` warning forecast.
7. **Box collision against a walk: passed** (second take). A move from (-1969, -241) to (-1489, -241), across the
   second placement's north rows, ended on its target with a drawn path that first left the model's side; the rest
   of that path was out of the picture. The second take ordered a soldier from (-1297, -337), on the +X side, to
   (-1969, -337), the straight line across the model's middle: the drawn tile path runs down the pavement and round
   the model's end, and he stopped on (-1873, -49), the row north of it, part way round (the target was past his
   reach). Neither soldier stood inside the footprint.
8. **Memory: passed.** `ListTextures`: the three textures held whole at 682, 682 and 170 KB, not streamed, each used
   twice, 1,534 KB against `assetWeight`'s 1,574,731 bytes (0.25 % over, as in EXP-190). `obj list
   class=StaticMesh`: the two meshes at 1,389,004 and 1,389,484 bytes (1,356 KB of resource each), 4.5 % over the
   manifest's mesh row; with the body setup added the manifest is 0.9 % over. L1b's manifest put each mesh at
   2.36 MB.

Seen in passing (no check asked):

- Under the second placement's gun rail, which overhangs the tiles y -337 and -241 out to about x -1343, a teleport to
  (-1393, -337) left the soldier where he was with no log line, and a soldier who walked onto (-1489, -241) stood 16
  above the street. The Build stored both tiles free. Not followed.
- `aim --floor 1` left the cursor's floor at 1 for the next aims, and a teleport put a soldier on the truck's box
  roof; a camera change among `aim`'s own steps moved the cursor and the drawn path with it (F-492).
- The default camera's yaw differed from EXP-190's, so the same `ViewLocation` and zoom framed other sides.

## What it means

- A model built with filled boxes, joined corners and charts by shared edges loads, draws and lights in the game as
  L1b's did, at about half the vertices and with each mesh at about 1.39 MB in the game's memory.
- The glow now keeps the model's own hue in the game.
- The game keeps the tiles and cover the Build stores round a model of filled boxes, on both a plain and a turned,
  mirrored and scaled placement, the forecast's cover gap included; soldiers path round it.

## Left open

- The mirror itself (F-491): a model with a feature on one side only, or the built mesh read back offline.
- The tiles under the second placement's overhanging gun rail (a teleport refused, a soldier standing raised there)
  against what the Build stored.
- Sight through the model, a blast beside it, the quick build and the stage, and plain Enemy Within were not played.

The run's pictures and log stay in the lab folder; none is kept in the repository.
