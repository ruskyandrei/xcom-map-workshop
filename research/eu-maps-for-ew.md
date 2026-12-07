# Enemy Unknown's maps as EW/LWR maps

Status, **7 December 2026**: the rendering faults are explained, and the four maps are **converted once, offline,
by private one-off tools** (not by the Build, and not as base maps of the editor): each fix at its source, EW's own
textures in place of EU's wherever EW has them. All four played in hidden runs on the LWR v3 lab copy with none
of the faults. Each is one file of 31 to 39 MB under a name of its own (`EU_GasStation`, `EU_Demolition`,
`EU_Museum`, `EU_Museum_Euro`), with a landing copy and its records, as an LWR 3 map pack and as plain record lines.
The [lab log](eu-maps-log.md) has the runs and the findings (EU-1 to EU-13).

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
| EU-8 | imports of textures, materials and meshes from EU's always-loaded script package | that content in the map | black patches under the bodies (pale under DXVK), bodies and rubble with no material | copy each into the map from EU's own package, re-point the references |
| EU-3, EU-7 | materials with EU's shader-map Ids and settings | EW's Id and EW's settings | checkerboards; glass and effects with the default material | take EW's Id and simple properties for every material EW has |
| EU-6 | per-floor piece lists on the floor volumes | the lists on the building volume | roofs and upper floors that never cut away | move the lists, with `CutdownFloor` by the game's rule |

And one thing EW lacks: a landing for these map names (EU-2), fixed by the variant's own intro copy.

Demolition and the two Museums have the same four in the same shape (counted offline, not played).

## What a converted map still lacks

- Nothing of the faults. Two things seen on the converted Gas Station were the game's own: flat black rectangles
  at the canopy's columns (the cut-away draws black inside a solid prop on the camera's target, on EW's own Gas
  Station too), and a dark shape on turn 1 that was the fog of war.
- The Museum's far side is a facade: the rest of the building is a level only Enemy Unknown's council extraction
  streamed, which an abduction or terror record never had.
- About 259 `AddNetObject` duplicate-index errors in the log against EW's 19: harmless, EU-12.
- EW's gameplay pieces on plain Enemy Within. EW's redux of two of the maps (`URB_GasStation_EWI`,
  `URB_Demolition_EWI`) adds Meld canisters, a pod, ladders and destructibles. Under LWR v3 a Meld canister stood in
  the converted Gas Station without any spawn place in the map.
- Not compared with EW: the flat look of three asphalt patches of the Gas Station (maybe as made).

## How they were converted

The plan first written here (each EU map a base map of the editor, converted by a stage of the Build) was not built:
the conversion is needed once, so it is a set of private tools run over the install's own EU packages, and the
converted packages go into a game install as map files with their records. The log's section on the conversion
lists the passes and what each did; in short:

1. the shared content EU kept in its script package is copied into the map (EU-8);
2. EW's own export replaces every texture EW has, at full size and read from EW's caches (EU-9); the rest get the
   empty-mip fix (EU-5) and a small cache of their own;
3. materials take EW's shader Id and settings (EU-3, EU-7);
4. the floor lists move to the building volumes (EU-6);
5. EW's whole export replaces the few materials EW rebuilt with its textures in another order;
6. the map's own small texture cache is moved inside the package, and the package is compressed; its record is
   LWR's own commented-out line, streaming a landing copy (EU-2) and neither `EU2EW_Textures` nor `patch_hideroofs`
   (EU-13: with the floor lists in place, roofs cut as on EW's maps without it).

The package keeps EU's licensee number: the two games differ in a fractured mesh's layout (EU-10), and the game
reads each package by its own number.

The editor's readers take a package of licensee 59 since 7 December (the exporter read the converted Gas Station
whole). Still open: the editor has no way to take a map that is not in the install's records, and its Build has
never run on such a base (its lighting tools take licensee 64 only); EW's gameplay pieces on plain Enemy Within
(LWR places Meld itself).
