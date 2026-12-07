# Enemy Unknown's maps as EW/LWR maps

Status, **7 December 2026**: the rendering faults are explained and their fixes shown in the game on test packages;
**nothing of it is in the Build yet**. The [lab log](eu-maps-log.md) has the runs and the findings (EU-1 to EU-8).

The question: can the maps of the Extra Maps mod (Nexus 686, version 1.0) be made proper EW/LWR maps, and fixed on
the way? A community member saw black patches on the ground in its Gas Station.

## What the mod is

The zip holds `URB_Demolition`, `URB_GasStation`, `URB_Museum`, `URB_Museum_Euro` and a `DefaultMaps.ini`.
- They are **Enemy Unknown's own maps**. Every install has the originals in `XComGame\CookedPCConsole` (the EU side,
  beside EW's `XEW`), compressed, 17 to 21 MB each, with EU's texture caches.
- The mod's copies are the same maps decompressed (165 to 194 MB), the mips EU kept in its `Textures.tfc` and
  `Lighting.tfc` stored in the packages, and 63 materials given EW's shader-map Ids (EU-3).
- The packages are EU's: licensee 59 (EW's are 64), the same engine (8916) and cooker (721031). EW's game loads them.
- The mod's records are LWR's own commented-out ones. They stream `patch_hideroofs` (Kismet only), for the Museum
  `patch_museum_multi`, and `EU2EW_Textures`, all shipped by LWR.

## Why they draw wrong in EW

Four things EW does differently from EU, each found and fixed on a test package (the log has the detail):

| | What EU's map has | What EW expects | Seen as | Fix |
| --- | --- | --- | --- | --- |
| EU-5 | textures whose top mip is an empty entry (EU ran with `LODBias=1`) | every mip its `LODBias=0` shows | black and ragged areas close to the camera, black large pieces | drop the empty entries, halve the stated size |
| EU-8 | imports of textures, materials and meshes from EU's startup package | that content in the map | black patches under the bodies (pale under DXVK), bodies and rubble with no material | copy each into the map from an EW package, re-point the references |
| EU-3, EU-7 | materials with EU's shader-map Ids and settings | EW's Id and EW's settings | checkerboards; glass and effects with the default material | take EW's Id and simple properties for every material EW has |
| EU-6 | per-floor piece lists on the floor volumes | the lists on the building volume | roofs and upper floors that never cut away | move the lists, with `CutdownFloor` by the game's rule |

And one thing EW lacks: a landing for these map names (EU-2), fixed by the variant's own intro copy.

Demolition and the two Museums have the same four in the same shape (counted offline, not played).

## What a converted map still lacks

- The bodies in the splatter and the brick rubble of broken walls: the imported materials and meshes of EU-8.
- Not looked at closely: checker squares round the Convenience Store's landing beacons, two small black squares by
  the Gas Station's pumps, the flat look of three asphalt patches (maybe as made), about 240 `AddNetObject`
  duplicate-index errors in the log against EW's 19.
- EW's gameplay pieces. EW's redux of two of the maps (`URB_GasStation_EWI`, `URB_Demolition_EWI`) adds Meld
  canisters, a pod, ladders and destructibles; the editor places Meld and pods on any base map now.
- A battle opened bare on a converted map (no record) starts with a half-set interface; with its record it played
  normally in November.

## The plan

Make each EU map a base map of the editor, so the Build turns it into an EW/LWR variant as it does any map: from the
player's own install, not the mod's files, and without `EU2EW_Textures`, so plain Enemy Within can play it too.

1. **Bring November's branch onto main** (moderate; about 1,100 lines that predate a month of changes to the Build):
   - the readers take licensee 59;
   - the exporter gives an EU map its play area from the level volume's brush;
   - the Build's convert stage copies the mips an EU map keeps in EU's caches into the variant's own cache;
   - `material_ids.py`, EW's Ids from an index of EW's packages;
   - `intro_copy.py --landing-from`, the borrowed landing.
2. **The texture fix** (small): EU-5's rewrite in the convert stage, with tests on EU's originals.
3. **Materials** (small to moderate): EU-7's settings beside the Ids, from the same index.
4. **Startup content** (moderate): EU-8 for textures, materials and meshes, with the typed walker
   (`typed_props.py`) to re-point every reference, as the cross-map copies do.
5. **Floor lists** (small to moderate): EU-6, written as the Build writes a made building's.
6. **Smaller packages** (optional): point a texture at EW's cache where EW has the same texture; of the 89 MB cache
   a converted Gas Station ships, most would go, and the top mips would come back.
7. **Records and landing zones**: LWR's own commented records and its 13 landing zones, renamed to the variant as the
   Build does for any map; rotation stays the player's choice.
8. **In the game**: one hidden run a map with its record, then the editor's usual checks.

Risks: something in the Museums or Demolition that the Gas Station and the control map don't have; the unexplained
leftovers above.
