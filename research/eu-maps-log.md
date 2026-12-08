# Enemy Unknown's maps: lab runs and findings

The runs and findings of the [EU maps work](eu-maps-for-ew.md): Enemy Unknown's own maps (`URB_GasStation`,
`URB_Demolition`, `URB_Museum`, `URB_Museum_Euro`, the four of the Extra Maps mod, Nexus 686) as EW/LWR maps. This
work keeps its runs and findings here, out of `research/experiments/`, the findings register and the change ledger,
unless something matters to the main project. Findings are numbered EU-1, EU-2 and so on, with the register's
statuses.

Where things are (none of it in the repository):
- the test packages and scratch scripts: `<lab>\eu-maps-work` and `<lab>\eu-maps-scratch` (December's scripts in its
  `dec7` folder);
- the hidden runs' pictures and reports: `<lab>\hidden-runs\eu-a1` to `eu-c2`, and `eu-d1` on for the converted maps;
- the conversion's tools (one-off, kept out of the repository's tools): `private/eu-maps`, with a README; its work
  folder is `<lab>\eu-maps-work\rebuild`;
- November's full log, with every run's detail: `private/research/eu-maps`.

## November 2026: runs 1 to 7 (played on screen, LWR 2.x), in short

- **Run 1**, the mod's Gas Station as it ships: it loads; no landing (EU-2); flat black shapes on the ground, a
  black band at the pump canopy, roofs that don't cut away (EU-1).
- **Run 2**, three asphalt patches and the canopy given opaque materials: the black shapes stay.
- **Run 3**, EU's own Gas Station converted by the Build (textures in a cache of its own, a landing borrowed from an
  EW map and moved to EU's place): the landing plays (EU-2 verified), the load takes 12 s against the mod's 32 s, and
  five base materials draw as the engine's checkerboard (EU-3).
- **Run 4**, with EW's shader-map Ids written into the materials: the checkerboards are gone (EU-3 verified).
- **Run 5**, EU's cook of `URB_ConvienienceStore` (a map both games cook) as a control: no black ground shapes, but
  parts of the screen go black when the camera zooms in (EU-4).
- **Run 6**, the control with EW's per-floor piece lists: the zoom blackness stays.
- **Run 7**, shadow flags and a cutout flag flipped on the Gas Station's patches and sign: no change. Parked.

That work's code (the Build's convert stage, `material_ids.py`, the landing borrowed by `intro_copy.py`, the readers
taking licensee 59) is on a branch that was never merged; see the plan.

## December 2026: three rounds of hidden runs (LWR v3 lab copy)

Run by an agent with `hidden_game.py`, each map opened bare with `--map`. A bare EU map never logs
`m_bTacticalIntroDone`; the sessions waited for `LWRFOOT footsteps on` instead.

### Round 1 (7 December): both faults reproduced, and what they are not

EU's cook of the Convenience Store (run 5's package), EW's own cook of it, and the converted Gas Station (run 4's).
- **Seen on the EU cooks, never on EW's:** flat black or ragged regions nearest the camera when it is close; the
  roof not cut away over a soldier indoors (the screen all navy at the play camera); on the Gas Station a large
  flat black quad and a black wedge at the canopy; flat pale quads where EW's cook draws a dark splatter with a
  webbed body in it.
- **The black shapes are not the asphalt patches.** Hidden one by one (`set <full object path> HiddenGame True`;
  a short name reaches another object of that name), the large black quad is an oil stain
  (`XComLevelActor_738`, mesh `Spill03`, material `MINST_OilStains`), and the pale quads are decals. November's runs
  2 and 7 changed the patches, which is why nothing moved.
- **The black lives in the material's colour, not in lighting or fog:** it stays in `viewmode unlit`, goes in
  `viewmode lightingonly`, and `ToggleFOW`, `show fog`, `show decals`, `show dynamicshadows`, `show lightfunctions`
  and `show postprocess` don't change it.
- **Ruled out offline:**
  - the two cooks' pieces save the same properties, apart from the floor lists (EU-6) and the visibility ids;
  - the stain's material instance, its parent `DCAL_Modulate` and the stain meshes are byte for byte EW's;
  - every decal and decal material of the Convenience Store is the same in both cooks;
  - precomputed visibility: copies with every `VisibilityId` at -1 were built and never needed.

### Round 2 (7 December): the texture fix (EU-5), and EW's floor lists

`texfix.py` on run 4's Gas Station and on run 6's control (the one with EW's floor lists).
- **Gone:** the black and ragged regions near the camera, on both maps, at the places and cameras of round 1; the
  large black stain quad and the wedge at the canopy.
- **The roof cuts away** over the soldier in the store, at every camera, as on EW's cook.
- **Left:** the pale quads; three asphalt patches that draw flat; two small black squares by the pumps; 16 and 21
  `Incomplete cached shader map` lines (`PROP_Glass` and effect materials).

### Round 3 (7 December): EW's material settings (EU-7) and the startup textures (EU-8)

`matsync.py` and `texin.py` on round 2's packages.
- **Gone:** the pale quads, on both maps: the decals draw as dark splatter, as on EW's cook; every
  `Incomplete cached shader map` line; windows and car glass draw as glass.
- **Left:**
  - the bodies lying in the splatter draw solid, pale or blue and white, where EW draws green webbing (their
    materials are imports too, EU-8);
  - checker squares round the landing beacons of the Convenience Store, and loose tiles over the diner's floor: not
    compared with an EW picture of the same place;
  - asphalt patches 135, 136 and 147: in `viewmode unlit` a smooth dark disc with a crisp edge on cracked asphalt.
    That may be how the piece is meant to look; EW's redux has the same pieces and was not photographed;
  - two small black squares beside the pumps, not identified, and a black shape nearest the camera in the turn-1
    picture;
  - the log: `CreateImport` failures for `BrickPile.Meshes` and `BrickPile.Textures` (EU-8), and about 240
    `AddNetObject` duplicate-index errors against EW's 19.

## December 2026: the four maps converted (7 December)

The maps are converted once, by private one-off tools (`private/eu-maps`: `convert.py` runs its passes over the
install's own EU package, `audit.py` checks the result without the game). The package keeps EU's licensee number.
The passes, in order:

1. the content the map imports from EU's always-loaded packages copied in, every reference re-pointed (EU-8);
2. EW's shader-map Ids (EU-3), and every mip the map reads from EU's caches copied into a cache of its own
   (`Textures_59nn.tfc`), by November's two tools;
3. EW's own export put in place of every texture EW has under the same name, at the same export number (EU-9);
4. the empty top mip entries dropped from the textures that are still EU's (EU-5);
5. EW's settings and Id for every material EW has (EU-7);
6. the floor lists moved to the building volumes (EU-6);
7. the map's own cache written again without what nothing reads any more, and the package compressed as the Build
   compresses one.

What the conversion did to each map, and what the audit found:

| | Gas Station | Demolition | Museum | Museum Euro | Museum's stream |
| --- | --- | --- | --- | --- | --- |
| Imports brought in from EU's packages | 49 | 47 | 41 | 41 | 0 |
| Materials given EW's Id | 301 | 234 | 230 | 241 | 22 |
| Materials EW has no package for | 24 | 34 | 14 | 16 | 4 |
| Buildings whose floors were listed | 2 | 1 | 3 | 3 | 0 |
| Package, compressed | 21.3 MB | 18.2 MB | 17.8 MB | 18.2 MB | 2.0 MB |
| Own texture cache | 14.8 MB | 13.0 MB | 21.6 MB | 18.4 MB | none |

The audit, the same on all five: no texture of the map's own starts with an empty mip entry; every mip kept outside
the package lies in a cache that is there; no content import is left that EW's always-loaded packages lack, but
three interface movies (`gfxComponents`, `gfxGamepadIcons`, `gfxXComIcons`) that EU's cooked interface objects name;
every material's Id, and every instance's base material Id, is in EW's compiled shaders (EU-11); every building with
floor volumes lists pieces. The own cache was 81 to 90 MB before the textures were swapped for EW's.

Two things the audit caught on the way:
- a flip-book texture (`FX_Shared.TFB_RExpl_Explo001`, Demolition's explosion) that November's cache copy leaves
  pointing at EU's cache offsets: the swap now takes flip-books too;
- a floor of Demolition's building that saves mesh groups beside its volumes: the floors pass keeps whatever else
  a floor saves.

### The converted Gas Station played (hidden run `eu-d1`, LWR v3 lab copy)

Staged under its own name in the lab copy's EW folder (it comes before the base game's package of the same name),
with a live record (LWR's commented-out line, streaming the landing copy and no longer `EU2EW_Textures`).
- **Loads and lands, the interface whole.** `m_bTacticalIntroDone` is logged, as on any map with a record; the
  turn counter and the Meld counter read normally (a bare converted map showed "TURN LABEL 000").
- **The converted package is the one loaded:** the building volumes' `Floors` hold pieces in the running game.
- **The log:** no `Incomplete cached shader map` or `Missing cached shader map` line; no `CreateImport` failure
  naming map content (the 49 `BrickPile` failures of the earlier runs are gone, and the meshes' collision is
  cooked at load); 259 `AddNetObject` errors, as before (EU-12).
- **Zoomed right in at the pumps, the diner and the store:** textured, sharp, nothing black or ragged.
- **Bodies:** each is a dark body-shaped splatter edged in green with webbing strands over it, as on EW's maps;
  no pale quad, no blue and white figure.
- **Rubble:** a blast at the diner's corner wall leaves a pile of textured chunks; no new log line.
- **Glass** draws as glass with what is behind it; a Meld canister stands in the diner (LWR places them itself).
- **A turn plays:** a soldier moved, the Sectoids moved and shot, turn 2 came.
- **Roofs:** cut away with the cursor inside the diner and the store. They were never seen drawn in this run, with
  the cursor inside or out. The record still streamed LWR's `patch_hideroofs` then (EU-13); the next runs go
  without it.
- **Left:** two flat black rectangles at the feet of the canopy's columns when the canopy is hidden or cut
  (probably the columns' cut tops; to be compared with EW's own Gas Station); a dark shape nearest the camera in
  the turn-1 picture that later views of the same place show pale and textured (probably the fog of war).

### The other maps played, and the Gas Station's leftovers (hidden runs `eu-e1` to `eu-e5`, LWR v3 lab copy)

All four staged under their own names with live records that stream the landing copy and neither `EU2EW_Textures`
nor `patch_hideroofs`.
- **Demolition (`eu-e1`): every check passed.** Loads and lands with the interface whole; textured and sharp zoomed
  in on the building, the yard and the props; its fire, steam and glow effects draw; the roof draws with the cursor
  outside the building and is cut with it inside (EU-13); two turns played.
- **Museum and Museum Europe (`eu-e2`, `eu-e3`): load, land and play**, textured zoomed in on the facade, the
  plaza, the park, the portico and the roads; roofs draw from outside and cut from inside; turns played.
  - The Museum's far side is a facade with nothing behind it. That is the map as made: the rest of the building is
    `URB_Museum_Stream`, which only Enemy Unknown's council extraction record streams. An abduction or terror
    record never had it.
  - A black box seen over a prop in one picture is the game's cut-away, below.
- **The Gas Station's two leftovers (`eu-e4`, `eu-e5`) are the game's, not the conversion's.**
  - The flat black rectangles at the canopy's columns: the game's cut-away draws black inside a solid prop that
    stands on the camera's target. EW's own Gas Station (`URB_GasStation_Redux`) shows the same at its columns
    from the same camera.
  - The dark shape nearest the camera in the turn-1 picture was the fog of war: with the fog lifted the same place
    is pale and textured.
- **Roofs without `patch_hideroofs`:** as on EW's own maps on all four (EU-13).

### The packages after the material swap played (hidden runs `eu-f1` to `eu-f4`, LWR v3 lab copy)

The four maps as converted with EW's whole export for the rebuilt materials, still with their cache beside them
(before it was moved inside). Each loaded and landed with the interface whole, its log held no shader-map line and
no failed load naming map content, its overview matched the earlier run's, and a turn was played.
- **Gas Station:** the diner's window wall draws with red frames and glass that shows the floor behind; a blast at
  its corner leaves textured brick and concrete rubble and dark shards, no white or checkered piece. Pale flat
  chunks lie inside the diner after the blast, shaded like plaster; not compared with EW's own diner.
- **Demolition:** a street tree's trunk is textured bark; the bulldozer blown up becomes its burnt, rust-speckled
  wreck. Nothing on the map has breakable glass.
- **Museum:** the limousine and a station wagon blown up burn to textured wrecks; a shard in flight draws as a
  see-through outlined piece, and one small pale piece lies beside the wreck afterwards (a shard in the light, or
  not: too small to tell). The tree trunks were not seen (the camera gave only canopy, twice).
- **Museum Europe:** the park's tree trunks are textured bark; two cars blown up leave embers, dark chunks and
  textured wrecks.

The pack's form (the cache inside, the new names) was played on 8 December through the editor's import:
`EU_GasStation` alone and a full Build of a project on it (research/experiments/EXP-133-imported-maps-in-game.md).

One thing the conversion left, found by the import's check: Demolition's explosion flip-book
(`FX_Shared.TFB_RExpl_Explo001`) still has an empty top mip entry (EU-5). EW has no flip-book of that name to take,
and the trim pass takes plain textures only. The bulldozer's blast drew in run `eu-f2`; not followed further.

### After the runs: stand-in materials, one file a map, and a pack

- **Materials EW rebuilt.** Where EW's material of the same name reads its textures in another order, or an
  instance's set of textures differs, EU's export drew with the wrong picture in a slot once it had EW's Id. The
  conversion now takes EW's whole export for those (three or four a map), so the piece looks as it does on EW's
  maps rather than as it did in Enemy Unknown.
- **One file a map.** The map's own texture cache is moved inside the package (the Build's `inline_lighting`, with
  plain textures taken as well as lightmaps), since a pack folder's cache is not found by the game (F-140 in the
  findings register). The four maps are 31 to 39 MB each, compressed, and read every other texture from EW's own
  caches.
- **A pack.** The maps renamed `EU_GasStation`, `EU_Demolition`, `EU_Museum`, `EU_Museum_Euro` (so that they meet
  neither the base game's packages nor the Extra Maps mod's files), each with a landing copy
  (`CIN_DropshipIntros_<map>`), six records and thirteen landing zones as an LWR 3 map pack's
  `XComLWRMapPacks.ini`, and the records as plain lines for any other install. `patch_museum_multi`, LWR's own
  patch level for the Museums, stays in the LWR lines only.
- **The editor reads a converted map.** With licensee 59 let through the package reader and the native layouts
  (EU-10; in the repository since 7 December), the exporter read the converted Gas Station whole in 15 seconds: a
  tile grid of 47 by 45 by 12 from its world data, three buildings. The Build has not run on one: its lighting
  tools take licensee 64 only.

## Findings

### EU-1: Some pieces of Enemy Unknown's maps draw as flat black shapes in EW
**Explained** (7 December 2026; it was open from run 1). Two causes, neither the asphalt patches:
- the stripped top mips (EU-5): large pieces and whatever is nearest the camera;
- content the map imports from EU's startup package (EU-8): the decals under the fogged bodies, 37 on the Gas
  Station. They are black on screen with Direct3D 9 and pale under the hidden runs' DXVK: a texture that is not
  there. These are the black patches first reported on the mod's Gas Station.

### EU-2: Enemy Unknown's maps have no landing in EW
**Verified** (run 3). EW's `CIN_DropshipIntros` knows only EW's map names. The variant's own intro copy borrows an
EW landing and moves it to EU's place: `URB_GasStation` (2421, -2086, 196), `URB_Demolition` (2536, -2064, 0),
`URB_Museum` (3932, 1264, 448), `URB_Museum_Euro` (4442.6, 1408.2, 448).

### EU-3: Enemy Unknown's own materials can name shader maps EW has only in part
**Verified** (run 4), and widened by EU-7. A cooked material names its shader map by a 16-byte Id. EW's cook gave
some materials new Ids and kept EU's only for what EW itself still used them for; a mesh that needs more gets the
default material. The fix writes EW's Id into each such material, found in EW's own packages, and into the
`BaseMaterialId` of its instances.

### EU-4: Parts of the screen go black when the camera zooms in, on Enemy Unknown's maps only
**Verified fixed** (round 2). The cause is EU-5. The floor lists (run 6) were never part of it.

### EU-5: Enemy Unknown's textures keep a top mip with no data, and EW asks for it
**Fix verified** (round 2).
- **Cause.** EU's `DefaultEngine.ini` gives its texture groups `LODBias=1` (`TEXTUREGROUP_World`, `WorldNormalMap`,
  `Effects` and the rest); EW's gives them `LODBias=0`. EU's cook left the mip that bias never shows out of each
  texture: an entry in the mip table with flag 0x20, no bytes and size -1. EW's game asks for that mip when a
  texture is big enough on screen, and draws what it gets: black, or ragged where the material is masked.
- **How many.** 455 textures in the Gas Station, 415 in the Convenience Store, about 300 in each of Demolition and
  the two Museums. EW's own maps have such entries too (29 and 51 in the two looked at), but only on 2048 textures,
  which EW's `MaxLODSize=1024` never shows either.
- **Fix.** Each such texture becomes an honest smaller one: the leading empty entries leave the mip table, `SizeX`
  and `SizeY` are halved for each, `FirstResourceMemMip` and `MipTailBaseIdx` go down by as many. Done in place: the
  export's head is written 24 bytes later for each dropped entry, over the dropped entries, so no mip data moves
  and inline mips keep their absolute offsets.
- **Better still, and built (EU-9):** EW's own copy of a texture has the top mip, in EW's `Textures.tfc`. EW's
  export takes the EU texture's place; only the textures EW lacks are trimmed (61 in the Gas Station).

### EU-6: Enemy Unknown keeps the per-floor piece lists on its floor volumes; EW reads them from the building volume
**Fix verified with EW's lists** (round 2); **the lists made from EU's own play too** (run `eu-d1`: the building
volumes hold the pieces in the game and the roofs cut away over the cursor), with one thing open, EU-13.
- EU: each `XComFloorVolume` has `m_aCachedActors` (plain object references) and `m_aCachedEmitters`, and each piece
  saves a floor component of its own. EW: each floor of `XComBuildingVolume.Floors` has `m_aCachedActors` (entries
  of `ResidentActor`, and `CutdownFloor` for a masked piece) and `m_aCachedEmitters`; EW's game skips the floor
  volumes' lists as unknown properties, so no floor hides anything.
- The control map with EW's lists for the same map cuts its roofs. For a map EW never cooked, the lists can be made
  from EU's own: a floor's entries are its floor volumes' lists, and a piece with `bCutoutMask` listed on several
  floors stays on the lowest with `CutdownFloor` the highest (F-87's rule, which the Build already writes for made
  buildings).
- Built so (`pass_floors.py`): the Gas Station's two buildings get 302 and 74 pieces, and 66, 13 and 11, with 14
  cut-down entries; Demolition's one building 113, 46, 30 and 8 with 52. A floor keeps what else it saves (its
  volumes, mesh groups). The floor volumes keep their old lists, which EW skips.

### EU-7: Materials whose settings EW changed
**Fix verified** (round 3: no `Incomplete cached shader map` line left, glass draws).
- Where EW's Id for a material differs, its settings often do too: `bForceRenderBeforeFOW` set on one side only
  (`PROP_Glass`, the fire, smoke and vapour materials), `bUsedWithStaticMeshes` added (`PROP_Glass`, `ENV_Foliage`),
  `bUsedWithScreenDoorFade` dropped, EU's bool `bForceNoHaveSeenFOW` replaced by EW's enum `ForceNoHaveSeenFOW`.
  EW's shader map is compiled for EW's settings, so with EU's the game finds it incomplete.
- Fix: every material with an EW copy takes the simple properties of that copy (bools, enums, numbers), changed in
  place, taken out or added; the expression graph stays. 25 materials in the Convenience Store, 27 in the Gas
  Station.

### EU-8: Enemy Unknown's maps import content from EU's always-loaded packages, which EW's don't have
**Fix verified** (round 3 for the textures; run `eu-d1` for the materials and meshes).
- **Where it is.** EU cooked shared content into its script package: EU's `XComGame.upk` is 12 MB unpacked and
  holds `FX_Shared`, `FX_Shared_B`, `GEN_MaterialParents`, `UI_Cover`, `UnitCursor`, `BrickPile`,
  `CHH_FoggedMaleCivs` and more. (Round 3 took it for EU's `Startup.upk`, which has none of these.) EW's
  always-loaded packages lack about 50 of the objects an EU map imports from there: 33 textures, ten materials
  (`PROP_DifOpc_Nrm`, `Building_Fracturable_DecoFrac`, the fogged bodies' two), two instances, the five `BrickPile`
  meshes.
- 60 materials of the Gas Station name one of those textures in their compiled texture list. The one that shows:
  `M_Fogged_Body_Decal_Master`, on 37 decals (25 in Demolition, 33 in each Museum).
- LWR ships these textures and materials in `EU2EW_Textures`, as a startup package and a streamed level of the
  maps' records. The texture is in memory in a run (`getall` finds `FX_Shared.Fogged_Body_Decal_A`), yet the map's
  import of it draws nothing.
- **Fix.** Each such import becomes an export of the map, copied from EU's own `XComGame.upk` with what it refers
  to (the main checkout's cross-map copier, which renumbers names and references), and every reference to the
  import is re-pointed: 387 in the Gas Station, in material instances, materials' compiled texture lists, texture
  sample expressions, skeletal meshes, the debris components' properties, and ten keys of the level's texture
  streaming list. The copied textures then go through the swap for EW's (EU-9), the copied materials through EU-3
  and EU-7. A copied object whose class is the script package's own (a physical material's property object) gets
  that class as an import.
- What the walker can't read (a level's native data) was searched for an import's number as raw bytes: each of ten
  textures occurs once, each as a key of the texture streaming list (a count and that many 20-byte records follow,
  then the next texture), and was changed there.

### EU-9: Enemy Within has most of what the four maps are made of, under the same names
**Measured** (7 December), and used.
- Of 3,110 content objects across the four maps EW has: 1,121 of 1,252 textures, 559 of 708 static meshes, 15 of 81
  fractured meshes, 226 of 236 materials, 391 of 509 material instances, 88 of 101 particle systems, 168 of 173
  sounds. They lie in 79 EW packages (most in `CSmallScout_Roadhouse`, `DLC2_3_Furies`, `URB_CommercialAlley`,
  `URB_GasStation_EWI`).
- Textures compared mip by mip (the unpacked bytes): 1,111 hold the same picture in both games; 619 of those have
  in EW the top mip EU's cook left empty; 10 differ (five mission-summary pictures, an explosion dust texture, a
  road barrel, a road sign, a bulldozer, an excavator); 131 have no EW copy (the Museum's kit, the roof and trim
  libraries, a hot dog cart, 29 interface pictures EU cooked into every map).
- What EW lacks otherwise: the Museum's meshes (`MuseumBuilding`, `MuseumWalls`, `GroundMuseum`, `StairsMarble`),
  the fractured meshes of `URB_Demolition_FRAC` and `URB_GasStation_FRAC`, seven effects materials, one decal
  material.
- **Use.** A texture's layout is the same in both games, so EW's export replaces EU's at the same export number
  and every reference stays as it is; its mips stay in EW's caches. 558 textures of the Gas Station were swapped;
  251 interface pictures that EW keeps only in its seek-free interface packages were left (the walker does not
  read those packages' bulk records, and the map's look does not depend on them).

### EU-10: The two games' packages differ in one layout met so far: a fractured mesh's fragments
**Measured** (7 December).
- EU's packages are licensee 59, EW's 64. With the licensee test opened to 59, the main checkout's walker
  (`transplant.Donor.fields`: every name, reference and bulk record of an export) reads a converted Gas Station's
  18,127 of 18,289 exports to their ends with EW's layouts: textures, static and skeletal meshes, components,
  materials and instances, sounds, particle systems.
- A material ends as EW's does (`native_fields` tests for licensee 64 there, to tell it from the UDK's 0; 59 goes
  with 64).
- A fractured mesh differs: each of EW's fragments ends with one more index (a fragment of the mesh, or -1), which
  EU's lack. So an EW fractured mesh can't lie in an EU package, nor the other way round; the converted maps keep
  EU's.
- Arrays that EW's scripts no longer declare (`XComFloorVolume.m_aCachedActors`,
  `XComFloorComponent.OwnerMeshComponents`) are typed by a schema built from EU's own script packages.
- Not read by the walker on any map, EU's or EW's: the level, the world, the world data, prefab instances, the
  debris components' native data.

### EU-11: EW's compiled shaders hold the Ids of the materials EW has no package for
**Measured** (7 December). The Id of every material of the converted maps, and the base material Id of every
instance with shaders of its own, occurs in EW's `RefShaderCache` (unpacked, 186 MB): the materials synced to EW's
Id, and also the 14 to 34 a map that no EW package holds (`M_Fogged_Body_Decal_Master`, the texture libraries'
blend instances, the Museum's). In the game the Gas Station logs no missing or incomplete shader map.

### EU-12: The AddNetObject errors come from EU's cook of shared packages meeting EW's
**Explained** (7 December); left. A converted Gas Station logs about 259 `AddNetObject ... duplicate NetIndex`
errors as the map loads (EW's own maps about 19). Each names two objects of one shared package (`FX_Shared`,
`FX_Destruction_Fracture`, `FX_Psionics_Sectoid`): EU's cook and EW's cook numbered that package's objects
differently, and the map's copies arrive beside the ones EW already has in memory. A net index is for network
play; nothing else was seen to follow from the errors.

### EU-13: LWR's records for these maps stream patch_hideroofs
**Explained, fixed in the records** (7 December). `patch_hideroofs` is Kismet only: on level load it sets "hideable
when blocking the object of interest" on actors it finds by a filter, LWR's way round roofs that never cut (EU-6).
In run `eu-d1`, whose record still streamed it, the roofs were cut with the cursor inside a building and also with
it outside. With the floor lists where EW reads them the level is not needed: the converted maps' records leave it
out, and in runs `eu-e1` to `eu-e3` a roof draws with the cursor outside its building and is cut with it inside,
as on EW's own maps.
