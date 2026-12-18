# Asset library L0 audits: the game's candidate bases and meshes

Read on 18 December 2026 from `<LWR install>` (the settings' game install, Long War Rebalance) by
[`tools/upk/audit_bases.py`](../../tools/upk/audit_bases.py):

```
python -B tools/upk/audit_bases.py --out <scratch folder> --jobs 10
```

It reads the 152 base maps and streams the install's map list names that Firaxis cooked (97 base maps, 55 streams)
in about 30 seconds and writes `bases.json` and `meshes.json`, kept here as
[asset-library-bases-2026-12-18.json](asset-library-bases-2026-12-18.json) and
[asset-library-meshes-2026-12-18.json](asset-library-meshes-2026-12-18.json). Static reads of the packages and the
install's one shader cache; nothing was built or played. Names, counts and sizes only: no GUID or other bytes of the
game's files are written out. Findings F-430 to F-435 in the [register](../findings-register.md).

The other three game copies on the same computer (all Long War Rebalance) hold the same 152 packages byte for byte
and the same shader cache, so every number below holds for them too. No plain Enemy Within install was there to read.

## The survey of the plan's 2.1, over the whole install

| | The plan (three maps and the cache's exports, 13 December) | The whole install (152 packages) |
| --- | --- | --- |
| Materials (distinct paths) | 2,878 | 5,025: 4,256 instances (`MaterialInstanceConstant`), 741 `Material`, 28 `MaterialInstanceTimeVarying` |
| Roots | 299 | 782 (41 of them a parent no package holds as an export) |
| Roots with one material | 191 | 511 |
| Roots with no texture parameter | 157 | 515 |
| Instances with a permutation of their own | 288 of 669 (three maps) | 1,607 of 4,256 |
| Instances of instances | 100 (three maps) | 1,651 |
| Median export size, without and with a permutation | 628 and 1,065 bytes | 392 and 1,065 bytes |
| Instances of `PROP_Objects`, `VEH_Objects`, `PROP_DifEms_Nrm` | 668, 607, 273 | 815, 1,084, 356 |
| Of `BLDG_Enterable`, `BLDG_Accessories`, `BLDG_Floors` | 109, 107, 69 | 249, 203, 130 |

The plan does not name its three maps; three read the same way here (URB_Bar, CLrgScout_DeepWoods, AlienBase01)
gave 401 instances, 196 with a permutation of their own and 83 instances of instances.

## The candidate masters (A1 and the plan's table)

Every candidate is `GEN_MaterialParents.Master_Materials.<name>`, held as an export (not imported) by every map that
uses it, the same in each (one variant). The parameters are the master's own parameter expressions.

| Master | Blend | Texture parameters | Static switches | Instances (own permutation, of instances) | Shader maps, used | Vertex factories | Uses on placed sections: plain, fracturing | Usage flag for fracturing |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| `PROP_Objects` | Masked | Diffuse, Normal, Spc_Ems_Mpc_Opc, Reflect | EmsFlicker, Reflect | 815 (402, 191) | 8, 5 | Local 62, InstancedStaticMesh 62, GPUSkin 38 | 20,990, 247 | no |
| `PROP_DifEms_Nrm` | Opaque | Diffuse, Normal | none | 356 (2, 9) | 1, 1 | Local 35, InstancedStaticMesh 35, GPUSkin 17 | 17,519, 448 | no |
| `PROP_DifOpc_Nrm` | Masked | Diffuse, Normal | none | 104 (1, 7) | 1, 1 | Local 62, InstancedStaticMesh 62, GPUSkin 38 | 9,041, 128 | no |
| `PROP_Glass` | Translucent | CubeMap, ReflectionMap | CubeMapReflection | 44 (37, 0) | 3, 3 | Local 50, GPUSkin 17 | 1,343, 0 | no |
| `VEH_Objects` | Opaque | Diffuse, Normal, Spc_Ems_Mod_Ref, ReflectionMap | none | 1,084 (75, 1,015) | 3, 1 | Local 35, GPUSkin 17 | 2,740, 49 | no |
| `ALIEN_Base` | Masked | Diffuse, Normal, Spc_Ems_Ref_Opc | OpacityMasked, Reflective | 101 (99, 2) | 4, 4 | Local 62, GPUSkin 38 | 12,193, 272 | no |
| `ALIEN_Exterior` | Opaque | Diffuse, Normal, Spc_Ems_Ref, Dirt | none | 9 (0, 0) | 1, 1 | Local 35, GPUSkin 17 | 1,293, 110 | no |
| `BLDG_Enterable` | Opaque | Diffuse_Base, Normal_Base, Diffuse_Mod, Normal_Mod, Damage_Diffuse, Damage_Normal | Damaged, DualDiffuse, Disable_Normals | 249 (238, 104) | 11, 8 | Local 35 | 1,774, 2,693 | yes |
| `BLDG_Accessories` | Opaque | Diffuse, Normal, Damage_Diffuse, Damage_Normal | Damaged, DualColorMod | 203 (187, 75) | 5, 5 | Local 35, GPUSkin 17 | 3,232, 1,320 | no |
| `BLDG_Floors` | Masked | Diffuse_Base, Normal_Base, Diffuse_Mod, Normal_Mod, Damage_Diffuse, Damage_Normal, Reflection2D | Damaged, DualDiffuse, Refelction, UseDestructionAlpha | 130 (130, 50) | 21, 14 | Local 62 | 298, 361 | no |

"Local 62" is `FLocalVertexFactory` with 62 compiled shaders in each map; a masked master has the cut-out depth
passes an opaque one (35) shares with the default material. A use is a section of a placed component that draws with
the master or one of its instances; plain counts `StaticMeshComponent` and debris, fracturing
`FracturedStaticMeshComponent`.

- **One vertex factory for plain and fracturing meshes.** The shader cache has no factory of its own for fracturing
  meshes: `BLDG_Enterable`'s 11 maps hold `FLocalVertexFactory` alone, and every candidate's maps hold it. The game's
  own maps draw `PROP_Objects`, `PROP_DifEms_Nrm`, `ALIEN_Base`, `BLDG_Floors` and the rest on fracturing components
  though only `BLDG_Enterable` has `bUsedWithFracturedMeshes`.
- **Permutations.** A permutation adds no factory and no shader type: each of a master's maps covers the same
  factories with the same count. What it changes is the program (A7).
- **The plan's table, corrected.** `PROP_Objects` has 413 instances drawing with no permutation of their own (not 76
  of 186). `PROP_DifEms_Nrm` has 354 of 356 without one (not all). `PROP_Glass` has 37 of 44 with one (not 20 of
  22). `Reflect` is both a texture parameter and a static switch of `PROP_Objects`. `ALIEN_Base` has no `EmsValue` of
  its own (its glow is `EmsColor_EmsValue`); 2 instances set one that nothing reads. `Dirt` is `ALIEN_Exterior`'s
  alone.

### Instances to copy

Ranked by: every texture parameter its shader map samples set (a copy points each at a new texture), placed by the
game's maps on the kind of component it is for, all textures in the shared texture cache (a copy brings headers),
most holders, smallest holder.

| Master | Without a permutation of their own (complete, placed) | Best of them | With one (complete, placed) | Best of them |
| --- | --- | --- | --- | --- |
| `PROP_Objects` | 238 (234, 224) | GraveyardStone_A.Materials.MINST_GraveyardStoneLarge (90 holders); the control, URB_Bar's ArcadeMachine, is one of them | 402 (370, 378) | TrashPile.Materials.TrashPile_Group (48 holders, EmsFlicker and Reflect off) |
| `PROP_DifEms_Nrm` | 354 (344, 330) | LumberPile.Materials.MINST_LumberPile (89) | 2 | |
| `PROP_DifOpc_Nrm` | 103 (99, 99) | DirtRoad.Materials.CountryRoad_Rubble (62) | 1 | |
| `PROP_Glass` | 7 (0 complete: none sets ReflectionMap) | TowerCrane.Materials.MINST_TowerCrane_Glss (7) | 37 (3, 33) | UFO_LargeScout.Materials.UFO_Glass (17) |
| `VEH_Objects` | 0 | | 75 (7, 57) | VEH_Lv1Skyranger_MOD.Materials.VEH_Lv1Skyranger (89) |
| `ALIEN_Base` | 2 (2, 1) | KnuckleWorm_A.Materials.MINST_alienKnuckleDiagnol_Def (4) | 99 (99, 95) | AlienNavigation.Materials.AlienNav_ComputerA (32) |
| `ALIEN_Exterior` | 9 (1, 8) | TexLibraryUFO.Materials.UFOIndustrial_LrgScout_TopCap (11) | 0 | |
| `BLDG_Enterable` | 11 (11, 3 on fracturing) | Brick.Materials.Brick_Brown (2), TexLibrary_Concrete.Materials.ConcreteBroken (2) | 238 (134, 107 on fracturing) | TexLibrary_SurfacesCK.Materials.ComKitPubBaseAFull (20 holders, 44 fracturing uses; all switches off) |
| `BLDG_Accessories` | 13 (13, 0 on fracturing) | WindowSolidMulti_MOD.Materials.Window84Multi (13) | 187 (114, 71 on fracturing) | TexLibrary_TrimCK.Materials.TRIMSETCK_BSixToothA_DarkBrown (161 fracturing uses) |
| `BLDG_Floors` | 0 | | 130 (12, 48 on fracturing) | TexLibrary_Roof.Materials.RoofMetalPanelA_Grey_Masked |

No instance of a candidate is in a package the game always loads (Startup holds none of the masters); every one is
in the maps, with its master, so a copy into another map brings the master too (as transplant does). The compiled
shaders are in the install's one shader cache whatever the map.

## The control's recipe (A3)

URB_Bar's `ArcadeMachine.Materials.ArcadeMachine` (760 bytes, one holder) saves, in order: `ScalarParameterValues`
(EmsValue 3, against a default of 1), `TextureParameterValues` (Diffuse, Spc_Ems_Mpc_Opc, Normal), `PhysMaterial`
(`PhysicalMaterials.PM_Metal`, an import held by `XComGame.upk`), `Parent` (`PROP_Objects`), `ReferencedTextureGuids`
(three, all zero), `ParentLightingGuid`, `LightingGuid`. No permutation of its own; it draws with `PROP_Objects`'
map without switches (EmsFlicker off by default). Not set, so the master's: SelectionColor, SpcColor_SpcGloss
(1, 1, 1, 10) and TintColor (1, 1, 1, 1). The master's compiled texture list is three defaults of
`GEN_MaterialParents.Textures` (Default_Normal, Spc_Ems_Ref_Opc, Dif), which a parameter replaces by name.

Over every instance of the install:

- `ReferencedTextureGuids` is all zeros in every material (4,256 instances, 741 materials): the cook clears them.
  An instance saves as many as its parent does (3,579 of the 4,102 whose parent a map holds), mostly how many
  textures the root's compiled resource lists. No texture saves a `LightingGuid`.
- A parameter's `ExpressionGUID` is the root master's expression's GUID for that parameter name: 11,611 of 11,654
  over the install (43 differ); 863 more name a parameter the master has no expression of (ALIEN_Base's
  `Detail_Tile` is one), which nothing reads.
- Saved by every instance: `Parent`, `LightingGuid`; by nearly every one `ReferencedTextureGuids` and
  `ParentLightingGuid`. `PhysMaterial` by 2,260. Of the candidate masters only PROP_Glass saves one (PM_Glass).

So a written instance needs: `Parent` (the master, an export of the destination or brought with it); a
`TextureParameterValues` row for each texture the program samples (name, texture, the master's expression GUID); the
scalars and vectors to change (EmsValue at least, since the master's default of 1 is not the control's 3); the
physical material (it decides impact effects: keep the base's, an import from `XComGame.upk` for PM_Metal); a zero
`ReferencedTextureGuids` array of the parent's count; a new `LightingGuid` and the parent's `ParentLightingGuid`.
Inherited defaults that matter: the master's SpcColor_SpcGloss (its gloss 10 is the highlight's power), TintColor
(white) and its switches' defaults (EmsFlicker off). The other bases' recipes (one instance each) are in the evidence
file's `recipes`.

## Textures by role (A4)

Over every texture an instance of a candidate names, by the parameter that names it. Unsaved values are the class's
defaults (SRGB on, `TC_Default`, `TEXTUREGROUP_World`, UnpackMin 0).

| Role | Textures | Format | sRGB | Compression | Group | UnpackMin | Stored |
| --- | --- | --- | --- | --- | --- | --- | --- |
| Colour (PROP_Objects Diffuse) | 580 | DXT1 528, DXT5 52 | on | Default | World 568 | 0 | Textures.tfc 576 |
| Normal (PROP_Objects) | 498 | DXT1 495, DXT5 3 | off 491 | Normalmap 489 | WorldNormalMap 479 | -1, -1, -1 (fourth 0) 491 | Textures.tfc |
| Packed mask (Spc_Ems_Mpc_Opc) | 516 | DXT1 466, DXT5 50 | **on 514** | Default | World 402, WorldSpecular 106 | 0 | Textures.tfc |
| Packed (ALIEN Spc_Ems_Ref_Opc, VEH Spc_Ems_Mod_Ref) | 69, 48 | DXT1 mostly | on | Default | World or (Vehicle/World)Specular | 0 | Textures.tfc |
| Normal (VEH_Objects) | 45 | DXT5 43 | off | NormalmapAlpha 43 | VehicleNormalMap | -1 all four | Textures.tfc |
| Wall colour (BLDG_Enterable Diffuse_Base) | 131 | **DXT5 114**, DXT1 17 | on | Default | World | 0 | Textures.tfc |
| Floor colour (BLDG_Floors Diffuse_Base) | 65 | DXT5 39, DXT1 26 | on | Default | World | 0 | Textures.tfc |
| Reflection (PROP_Objects Reflect, PROP_Glass ReflectionMap) | 12, 2 | DXT1 | on | Default | World or Effects | 0 | Textures.tfc |

- Sides are mostly 1024 and 512 (2048 for vehicles and some alien surfaces); every texture has its full chain of
  mips to 1 by 1, the large ones in the texture cache and the small ones in the package.
- A texture kept whole in its package (`NeverStream`, no cache name), as the proof's are, is rare: 1,247 of 5,812,
  1,204 of them UI pictures of one mip; 37 world textures. Those save no `FirstResourceMemMip`, which 4,530 streamed
  textures save.
- The proof's textures match the colour and normal roles but for `LODGroup` (World for all three) and
  `CompressionSettings` (unsaved); its packed texture is saved **linear**, where the game's own packed masks of every
  candidate are sRGB.

## What each base samples (A7)

From each master's compiled program as `shader_slice` (the page's slice, `material_programs.program`) makes it at the
master's defaults, followed back from each output to the texture channels it reads, the parameters (uniforms an
instance can change) and the constants folded in. The trace says what an output reads, not the sum it makes of them.
Full lists per shader map are in the evidence file's `channels`.

| Master (map) | Colour reads | Cut-out reads | Glow reads | Highlight reads (power) | Normal reads | The page falls back for |
| --- | --- | --- | --- | --- | --- | --- |
| `PROP_Objects` (no switches) | Diffuse rgb | Spc_Ems_Mpc_Opc alpha, less a folded 1/3 | Diffuse rgb, Spc green, EmsValue, TintColor | Diffuse rgb, Spc red, SpcColor_SpcGloss (its alpha) | Normal rgb | nothing |
| `PROP_Objects` (Reflect on, 32 instances) | also Reflect rgb, Spc blue, RefValue | as above | as above | refused: an engine light term | Normal rgb | the highlight |
| `PROP_Objects` (EmsFlicker on, 11) | Diffuse rgb | as above | EmsValue made to flicker by FlickerRatio and time | as above | Normal rgb | nothing |
| `PROP_DifEms_Nrm` | Diffuse rgb, Tile | none | Diffuse rgb and alpha, EmsValue, Tile | Diffuse rgb, SpcContrast, SpcColor_SpcGloss | Normal rgb, Tile | nothing |
| `PROP_DifOpc_Nrm` | Diffuse rgb | Diffuse alpha, less 1/3 | none | Diffuse rgb, SpcContrast, SpcColor_SpcGloss | Normal rgb | nothing |
| `PROP_Glass` | ReflectionMap rgb by the camera's direction | none | none | a constant 0 | refused | the normal; its opacity is a constant 0.1 at the defaults |
| `VEH_Objects` | Diffuse rgb, Spc_Ems_Mod_Ref red and blue, ReflectionMap rgb, Normal green and alpha, RefValue, TintColor | none | Diffuse rgb, Spc_Ems_Mod_Ref green and blue, EmsValue, TintColor | a constant 0: its shine is the reflection | Normal green and alpha (a DXT5 normal) | nothing |
| `ALIEN_Base` | Diffuse rgb, TintColor | with OpacityMasked on: Spc_Ems_Ref_Opc alpha | Diffuse rgb, Spc green, EmsColor_EmsValue | Diffuse rgb, Spc red, SpcColor_SpcGloss | Normal rgb | nothing |
| `ALIEN_Exterior` | Diffuse, Dirt, Normal, Spc_Ems_Ref blue, vertex colour, and a fixed texture (T_Goop_Reflection_Irridescent_B) by its place in the compiled list | none | Diffuse rgb, Spc green, EmsColor | Diffuse, Dirt, Spc red, vertex colour, SpcColor_Gloss | Normal rgb | nothing |
| `BLDG_Enterable` (no switches, and all off) | Diffuse_Base rgb, TileXY | none | none | Diffuse_Base rgb, TileXY, SpcColor_SpcGloss | Normal_Base rgb, TileXY | nothing; with Disable_Normals on, the normal |
| `BLDG_Enterable` (DualDiffuse, Damaged on) | also Diffuse_Mod by vertex colour, Damage_Diffuse by Diffuse_Base alpha | | | | also Normal_Mod, Damage_Normal | nothing |
| `BLDG_Accessories` | Diffuse rgba, ColorMod_W | none | Diffuse rgba, EmsValue | Diffuse rgba, SpcContrast, ColorMod_W, SpcColor_SpcGloss | Normal rgb | nothing |
| `BLDG_Floors` (UseDestructionAlpha on) | Diffuse_Base rgb | Damage_Diffuse alpha, vertex colour, DestructionPOW | none | Diffuse_Base rgb, SpcColor_SpcGloss | Normal_Base rgb | nothing |

- **Controls that stay controls** (uniforms an instance sets): EmsValue, TintColor, SpcColor_SpcGloss (colour and
  power), RefValue, SpcContrast, Tile and TileXY, ColorMod_W and ColorMod_B, EmsColor and EmsColor_EmsValue,
  BlendSharpen, CharFactor, DestructionPOW, Reflectivity, ReflectionScale; SelectionColor, the engine's highlight
  of a picked piece, in every one.
- **Folded into the program:** every cut-out's threshold (each master's OpacityMaskClipValue is unsaved: 1/3), and
  each master's own constants. A cut-off of another value needs another master.
- **A fixed texture** (a sample the compiled resource names by its place, not a parameter) is a dependency a copy
  must bring and a recipe cannot replace: ALIEN_Exterior's iridescent goop is one.
- **The proof's guesses, checked:** on `PROP_Objects` the glow does read the colour texture times the packed
  texture's green and EmsValue (and TintColor), the highlight its red channel, the cut-out its alpha. Its blue
  channel is read only with Reflect on. So the proof's packed texture (red shine, green glow, blue nothing) is the
  right channel use, and its alpha of 1 everywhere keeps every texel; a model's cut-outs need that alpha (DXT5).

## The install's meshes (A8)

Every distinct static and fracturing mesh by path (6,504: 5,840 static, 664 fracturing), its first level of detail.
Full tables, by class and by size, are in [asset-library-meshes-2026-12-18.json](asset-library-meshes-2026-12-18.json).

| | Median | 90th | 99th | Most |
| --- | --- | --- | --- | --- |
| Triangles, all | 368 | 1,784 | 4,924 | 33,516 (the Skyranger's interior frame) |
| Triangles, static / fracturing | 332 / 940 | 1,565 / 2,869 | 4,848 / 5,308 | 33,516 / 8,814 |
| Vertices | 350 | 1,737 | 4,428 | 30,174 |
| Sections (material slots) | 1 | 3 | 6 | 9 |
| Lightmap resolution (the mesh's) | 40 | 200 | 448 | 1,024 |
| Simple collision pieces | 1 | 4 | 10 | 50 |

| Size (longest side) | Meshes | Triangles median / 99th / most | Sections 99th | Collision pieces 99th |
| --- | --- | --- | --- | --- |
| under a tile | 978 | 168 / 1,888 / 15,777 | 2 | 3 |
| 1 to 2 tiles | 1,171 | 266 / 2,846 / 8,192 | 2 | 4 |
| 2 to 4 tiles | 1,741 | 357 / 3,496 / 6,563 | 5 | 6 |
| 4 to 8 tiles | 1,000 | 536 / 5,282 / 9,800 | 6 | 8 |
| 8 tiles or more | 1,614 | 728 / 7,168 / 33,516 | 7 | 16 |

- 11 meshes have more than one level of detail; 6,244 have a second UV set; 325 static meshes have no simple
  collision (they collide by triangles or not at all).
- Placed lightmaps (each component's rectangle): plain components 30 texels on the longer side at the median, 98 at
  the 90th, 254 at the 99th, 1,022 the most; fracturing 62, 222, 374, 574.
- A base map's placed mesh components (plain, fracturing and instanced under its persistent level, hidden and
  backdrop ones counted, debris apart): 27 to 2,379, 1,110 at the median; their triangles 10,476 (the blank stage) to
  1,338,566 (a battleship), 463,940 at the median; their sections, a draw each, 26 to 2,607, 1,296 at the median.
  URB_Bar: 970 components, 367,877 triangles, 1,127 sections. F-388 counted 505 components and 217,000 triangles
  there by a rule its throwaway script did not record; this count's rule is the tool's.

## The control on each install (the L0 gate)

[`tools/bake/material_control.py`](../../tools/bake/material_control.py) (`resolve`) found the control, its parent,
its three textures in `Textures.tfc`, EmsValue, its physical material in `XComGame.upk` and its shader map on each of
the four copies, all Long War Rebalance: every candidate base is there on each. A part missing names itself and what
to do (the module's codes). Plain Enemy Within was not read.
