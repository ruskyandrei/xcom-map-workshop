# EXP-190 · Placed models in the game: their materials group, look, collision, a save and their memory

18 December 2026 · LWR 3.00.01, the LWR v3 lab copy (`--game lab3`) · one hidden run ·
[F-481](../findings-register.md#rendering) to [F-485](../findings-register.md#rendering)

The first game run of the asset library's placed models (stage L1b, built offline in
[F-480](../findings-register.md#rendering)). It answers what F-480 left for the game: whether the game loads materials
and textures from the new package group `XComMapEdGeo.Materials`, draws a packed mask stored as sRGB with each texture
carrying its role's properties, takes a placement whose size and mirror are baked into the mesh (actor and component
at scale one), a single mesh of 62,966 vertices, and a save and reload with these pieces. The earlier proof's run is
[EXP-146](EXP-146-a-blender-model-in-the-game.md).

## What was built

- **The model**: a model of about 21,000 triangles in three parts, one material: a colour
  texture, a normal texture, a packed mask (red the shine, green the glow) and a cyan glow colour carried in the
  colour texture. Imported into a scratch assets folder from its `.glb` file.
- **The project**: URB_Bar with the model placed twice on one hint piece of the map:
  - the first at world (-1728, -1100, 0), unturned, at its own size;
  - the second at (-1728, -300, 0), turned a quarter, scale (-1.5, 1.5, 1.5): mirrored on x and half again as large.
- **The build**: baked, shipped as `URB_Bar_L1bTrial`. Each placement is its own mesh of 62,966 vertices, one
  section, three hulls; the instance and three textures written once into `XComMapEdGeo.Materials`: colour 1,024
  (`TEXTUREGROUP_World`), normal 1,024 (linear, `TC_Normalmap`, `TEXTUREGROUP_WorldNormalMap`, UnpackMin -1), mask 512
  (sRGB, `TEXTUREGROUP_World`), every mip inside the map. The glow at the instance's `EmsValue` 1 (the proof's was 3).
- **Staged** into lab3's test slot with `lab_install.py install <package> --game lab3`. lab3's
  `LWRMapPacks\Billys_Fix_Pack_V2` was moved aside before the start and put back after the last check (both checked
  with a listing; the running game had merged its map records without it).
- **The run**: `hidden_game.py --game lab3 --map URB_Bar_L1bTrial --saving --squad
  tools/viewer/tests/squad_default_lwr.txt --out <lab>\hidden-runs\exp190-a --timeout 7000 --step "waitlog 240
  m_bTacticalIntroDone" --step "wait 50" --step "key 0x91" --serve 1800`. Turn 1 with the squad by the bar after
  about 90 s.

## What the game did

1. **Drawn in their own textures: passed.** From the play camera (`ViewLocation`, fog lifted) each placement shows the
   model's own surface: grey armour with panel lines and vents, red-orange chevrons on the four corner buttresses and
   bands on the turret, four tubes with red end bands, a gun rail with lit blue windows. Not the default material, not
   a flat grey, not a neighbour's material. The first stands in the dark car park beside a truck, the second under a
   street lamp by the pavement.
2. **The log is clean about them: passed.** No line about a missing or incomplete shader map, a default material, or
   any of the three textures or the instance, at the start or after the load. The models log the convex cooking note
   every piece logs, and a `ZELC ... returned normal with incorrect length` line for actors that stand inside or
   against their collision (F-484). `Failed to load 'Texture None.undefined'` twenty times, as in every lab3 log.
3. **Glow and shine: passed.** Close up, the armour is mid grey with a slight shine where the light falls, the red
   marks crisp, the vents dark: neither black nor chalky. The glow is where the mask puts it and nowhere else: the
   tubes, the small slots on the turret and the gun rail's windows. The tubes are near white in their middle with a
   pale blue at their sides and shading across them; the slots and windows read light blue. No green anywhere, nor
   expected: the model's glow colour is cyan (F-483).
4. **The mirrored, larger one is right side out: passed.** From straight above the second is clearly the larger, and
   its gun points a quarter turn from the first one's. From above and from the play camera every face is solid and lit
   from outside: none missing, black or see-through. The mirror itself is not told from the pictures (the model is
   nearly symmetric left to right).
5. **Baked light: passed.** The second, under the street lamp, is lit grey like the pavement beside it; the first, in
   the dark car park, is dark blue-grey like the asphalt round it, its tubes still glowing. Neither pitch-black nor
   full-bright, no blotches.
6. **They block and give cover: passed.** A soldier ordered onto a tile wholly inside the first placement's footprint
   (`goto`): the cursor rested on the model's top (z 130) with no path, and he did not move. A soldier put on the tile
   north of it, the side whose collision stops 8 units short of the tile's edge: `m_bInCover` True,
   `m_iCurrentCoverValue` 50, `CurrentCoverPointFlags` 8194, a half-cover shield in the picture (the proof's model read
   the same). Only that side was tried.
7. **Save and reload: passed.** A quicksave, then Load Game from the pause menu. After the load both are drawn in their
   textures, the soldier still reads cover 50 against the first, and a second order into its footprint again gave no
   move (the cursor on its top, z 191). Two traps on the way (F-485).
8. **What the game holds of their textures: passed.** `ListTextures` lists the three: colour and normal 1,024 by
   1,024, 682 KB each, the mask 512 by 512, 170 KB; current size equal to the authored size, not streamed, each used
   twice. 1,534 KB in all, against the Build's estimate (`assetWeight`) of 1,574,731 bytes (F-482).

Seen in passing (no check asked): a street lamp of the map stands inside the second placement's footprint, its post
and lamps through the turret's top, and the first placement's gun rail stands inside the truck's open box. The two
places were the trial project's choice; nothing in the build moved or warned about them.

## What it means

- A model from a `.glb` file goes into a built map with its own textures in a materials group of the editor's own,
  mirrored and scaled in its mesh, at 62,966 vertices in one mesh, and the game draws, lights, collides with, saves and
  reloads it as one of its own pieces.
- The textures' roles as the Build now writes them (the mask sRGB, the normal grouped and unpacked) draw as the
  game's own do.
- The Build's weight estimate for textures is the game's own count to a quarter of a percent.

## Left open

- The mesh's memory in the game was not read (only textures were asked); `assetWeight` puts each mesh at 2.36 MB.
- The mirror was not confirmed by a feature told apart left from right.
- Cover from the model's other sides, sight through it, a blast beside it, and the quick build were not played here
  (the proof played sight and a blast for its model).
- Plain Enemy Within was not played.

The run's pictures and log stay in the lab folder; none is kept in the repository.
