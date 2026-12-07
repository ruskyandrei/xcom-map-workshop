# Enemy Unknown's maps: lab runs and findings

The runs and findings of the [EU maps work](eu-maps-for-ew.md): Enemy Unknown's own maps (`URB_GasStation`,
`URB_Demolition`, `URB_Museum`, `URB_Museum_Euro`, the four of the Extra Maps mod, Nexus 686) as EW/LWR maps. This
work keeps its runs and findings here, out of `research/experiments/`, the findings register and the change ledger,
unless something matters to the main project. Findings are numbered EU-1, EU-2 and so on, with the register's
statuses.

Where things are (none of it in the repository):
- the test packages and scratch scripts: `<lab>\eu-maps-work` and `<lab>\eu-maps-scratch` (December's scripts in its
  `dec7` folder);
- the hidden runs' pictures and reports: `<lab>\hidden-runs\eu-a1` to `eu-c2`;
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
- **Better still, not built:** EW's own copy of a texture has the top mip, in EW's `Textures.tfc`. A texture whose
  other mips match EW's copy could point at EW's cache: full detail, and nothing to ship for it.

### EU-6: Enemy Unknown keeps the per-floor piece lists on its floor volumes; EW reads them from the building volume
**Fix verified with EW's lists** (round 2); the converter is not built.
- EU: each `XComFloorVolume` has `m_aCachedActors` (plain object references) and `m_aCachedEmitters`, and each piece
  saves a floor component of its own. EW: each floor of `XComBuildingVolume.Floors` has `m_aCachedActors` (entries
  of `ResidentActor`, and `CutdownFloor` for a masked piece) and `m_aCachedEmitters`; EW's game skips the floor
  volumes' lists as unknown properties, so no floor hides anything.
- The control map with EW's lists for the same map cuts its roofs. For a map EW never cooked, the lists can be made
  from EU's own: a floor's entries are its floor volumes' lists, and a piece with `bCutoutMask` listed on several
  floors stays on the lowest with `CutdownFloor` the highest (F-87's rule, which the Build already writes for made
  buildings).

### EU-7: Materials whose settings EW changed
**Fix verified** (round 3: no `Incomplete cached shader map` line left, glass draws).
- Where EW's Id for a material differs, its settings often do too: `bForceRenderBeforeFOW` set on one side only
  (`PROP_Glass`, the fire, smoke and vapour materials), `bUsedWithStaticMeshes` added (`PROP_Glass`, `ENV_Foliage`),
  `bUsedWithScreenDoorFade` dropped, EU's bool `bForceNoHaveSeenFOW` replaced by EW's enum `ForceNoHaveSeenFOW`.
  EW's shader map is compiled for EW's settings, so with EU's the game finds it incomplete.
- Fix: every material with an EW copy takes the simple properties of that copy (bools, enums, numbers), changed in
  place, taken out or added; the expression graph stays. 25 materials in the Convenience Store, 27 in the Gas
  Station.

### EU-8: Enemy Unknown's maps import content from EU's startup package, which EW's doesn't have
**Fix verified for the textures** (round 3); materials and meshes are left.
- EU's `Startup.upk` is 7.7 MB unpacked, EW's 0.6 MB. An EU map imports from it about 50 objects EW's always-loaded
  packages lack: textures of `FX_Shared`, `FX_Shared_B`, `GEN_MaterialParents.Textures`, `UI_Cover` and
  `UnitCursor`; materials (`PROP_DifOpc_Nrm`, `Building_Fracturable_DecoFrac`, the fogged bodies' two); the five
  `BrickPile` meshes.
- 60 materials of the Gas Station name one of those textures in their compiled texture list. The one that shows:
  `M_Fogged_Body_Decal_Master`, on 37 decals (25 in Demolition, 33 in each Museum).
- LWR ships these textures and materials in `EU2EW_Textures`, as a startup package and a streamed level of the
  maps' records. The texture is in memory in a run (`getall` finds `FX_Shared.Fogged_Body_Decal_A`), yet the map's
  import of it draws nothing.
- Fix: each imported texture a compiled list names becomes an export of the map, copied from an EW package (its
  mips stay in EW's cache), and the list entries name the new export. 24 textures a map.
- Left: the imported materials (the bodies in the splatter draw with the default material) and the `BrickPile`
  meshes (the rubble a broken wall leaves). The same way would do: copy from an EW map, re-point the references.
