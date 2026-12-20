# Asset library: which bases work where

The asset library plan's support table (its 8.3 and section 15): for each install, base, permutation and kind of
mesh, whether a material the Build writes on that base is **played** (a game run drew it right), **failed** (a game
run drew it wrong), **measured** (read offline only: the install holds the base and its compiled shaders, and the
game's own maps draw its instances on that kind of mesh; no material of ours has been drawn so) or **untested**
(nothing read). Only a played case may be offered without a note; a failed or untested one stays unavailable with
its reason (the plan's D10). Page support (what the editor's Game look draws) is recorded apart, in the last section.

Started 18 December 2026 from the L0 audits ([asset-library-l0-audits-2026-12-18.md](asset-library-l0-audits-2026-12-18.md),
findings F-430 to F-436) and EXP-146. Add a row or change a status in the commit that runs the case, with its EXP.

- **Installs.** LWR: Long War Rebalance (the four copies read hold the same 152 Firaxis packages and the same shader
  cache, so one column serves them; the one run was on the LWR v3 lab copy). EW: plain Enemy Within, not read.
- **Permutation.** "none": the instance and its parents have no permutation of their own, so it draws with the
  master's own shader map (a copy needs only the master). "own": it or a parent has one (a copy carries its
  compiled resource, matched in the shader cache by its switches).
- **Mesh.** plain: a `StaticMeshComponent` (a made shape, a model, a copied prop). fracturing: a
  `FracturedStaticMeshComponent` (a made wall, slab or ground).
- The counts are the game's own instances in that cell, then the sections they draw on placed components of that
  kind (from the audit's scan).

| Base | Permutation | Mesh | LWR | EW | Evidence |
| --- | --- | --- | --- | --- | --- |
| `PROP_Objects` | none | plain | **played** (copied instance, three DXT1 textures, `NeverStream`) | untested | EXP-146, F-387; 238 instances, 4,534 sections |
| `PROP_Objects` | none | fracturing | measured | untested | 2 instances, 2 sections |
| `PROP_Objects` | own | plain | measured | untested | 577 instances, 16,456 sections |
| `PROP_Objects` | own | fracturing | measured | untested | 23 instances, 245 sections |
| `PROP_DifEms_Nrm` | none | plain | measured | untested | 354 instances, 17,516 sections |
| `PROP_DifEms_Nrm` | none | fracturing | measured | untested | 15 instances, 448 sections |
| `PROP_DifOpc_Nrm` | none | plain | measured | untested | 103 instances, 8,685 sections; cut-out from Diffuse alpha (DXT5 needed) |
| `PROP_DifOpc_Nrm` | none | fracturing | measured | untested | 1 instance, 128 sections |
| `PROP_Glass` | none | plain | measured | untested | 7 instances, 119 sections; none sets ReflectionMap |
| `PROP_Glass` | own | plain | measured | untested | 37 instances, 1,083 sections |
| `PROP_Glass` | any | fracturing | untested | untested | the game's maps put none on one |
| `VEH_Objects` | own | plain | measured | untested | 1,084 instances (every one under a permutation), 2,740 sections |
| `VEH_Objects` | own | fracturing | measured | untested | 18 instances, 49 sections |
| `VEH_Objects` | none | any | untested | untested | the game has no such instance |
| `ALIEN_Base` | own | plain | measured | untested | 99 instances, 12,087 sections |
| `ALIEN_Base` | own | fracturing | measured | untested | 3 instances, 272 sections |
| `ALIEN_Base` | none | plain | measured | untested | 2 instances, 106 sections |
| `ALIEN_Exterior` | none | plain | measured | untested | 9 instances, 1,293 sections; a fixed texture to bring |
| `ALIEN_Exterior` | none | fracturing | measured | untested | 1 instance, 110 sections |
| `BLDG_Enterable` | none | fracturing | measured | untested | 11 instances (3 placed so), 9 sections |
| `BLDG_Enterable` | own | fracturing | measured | untested | 238 instances (107 placed so), 2,684 sections; first wall candidate, EXP-M2 |
| `BLDG_Enterable` | any | plain | measured | untested | 75 instances, 1,774 sections |
| `BLDG_Accessories` | own | fracturing | measured | untested | 71 instances, 1,320 sections |
| `BLDG_Accessories` | none | plain | measured | untested | 13 instances, 120 sections |
| `BLDG_Accessories` | own | plain | measured | untested | 67 instances, 3,112 sections |
| `BLDG_Floors` | own | fracturing | measured | untested | 48 instances, 361 sections |
| `BLDG_Floors` | own | plain | measured | untested | 62 instances, 298 sections |
| `BLDG_Floors` | none | any | untested | untested | the game has no such instance |

Nothing in this table has **failed** yet. Every row but the first is a material of the game's own; a written one (a
recipe rather than a copy) is untested on every base.

Over every material of the install (stage M1's index of the game's materials, F-461), each one whose root a map
holds has a shader map with FLocalVertexFactory shaders, so no cell is incompatible on LWR. The index gives each game
material its support from this table's **played** and **failed** rows (`tools/viewer/material_rows.py` `RUNS`, held to
this table by `test_material_index.py`), else `measured` or `untested` by its uses, else `unknown`.

## A model's slots on the Build's bases (stage L1d)

What the Build writes for a placed model's slot, by base, the kind of slot it draws and how the instance is written
(`copy`: the played control copied; `recipe`: written from names and values, F-697), and a double-sided slot's backs.
`material_bases.OFFERED` is this table (held to it by `tools/bake/tests/test_model_bases.py`): only **played** is
offered. **Built** means checked offline. **Inconclusive** means a game run left the result in doubt.
An unavailable glass slot builds opaque on the control's base with a warning naming its base. Every base is
Firaxis's own master; nothing of it is Long War's (a plain Enemy Within install would need its URB_Bar, the five masters
and `PhysicalMaterials.PM_Metal` checked present, which no plain install here could show).

| Base | Kind | Route | LWR | EW | Evidence |
| --- | --- | --- | --- | --- | --- |
| `PROP_Objects` | opaque | copy | **played** | untested | EXP-146, EXP-190 to EXP-192 |
| `PROP_Objects` | opaque | recipe | **played** | untested | EXP-196: drawn as the copy beside it, glow 1 and 3 (F-740); the control's 760 bytes made again exactly (F-697) |
| `PROP_Objects` | cutout | copy | **played** | untested | EXP-196: cut as the other base's beside it; the packed mask DXT5 with the cut-out's alpha (F-698) |
| `PROP_DifOpc_Nrm` | cutout | recipe | **played** | untested | EXP-196: the street seen through the gaps from both sides, near and far, clean edges; DXT5 colour, cut at the folded 1/3 (F-698) |
| `PROP_DifEms_Nrm` | opaque | recipe | **played** | untested | EXP-196: glows as the control's lamp beside it; no packed mask, glow by the colour's alpha (F-699) |
| `PROP_Glass` | glass | recipe | inconclusive | untested | EXP-196 drew it see-through and tinted on the lit side. It nearly disappeared on the shaded side. EXP-199's reference was on a different map (F-742, F-817). The recipe has one tint and fixed opacity 0.1 (F-692). |
| `BLDG_Enterable` | opaque | recipe | built offline, not yet played | untested | EXP-196 drew the trial's hand-written made pieces on it as meant; the Build has no path to it yet (F-701) |
| backs | any | any | **played** | untested | EXP-196: a lit back from behind where the sheet without backs is gone; faces turned round in charts of their own (F-700) |

## What the editor's page draws of each (the Game look)

From the same audits (A7): the page's slice of each base's compiled program, at the master's defaults. A case here
is "sliced" (the page draws that output from the game's program), "falls back" (the page draws it the older way,
with the reason) or "untested" (no material of ours drawn by the page yet: today the page draws a model's skin in
its base's own textures, EXP-146).

| Base | Map | Sliced | Falls back |
| --- | --- | --- | --- |
| `PROP_Objects` | no switches, or EmsFlicker on | colour, cut-out, glow, highlight and its power, normal | nothing |
| `PROP_Objects` | Reflect on | colour, cut-out, glow, normal | the highlight (an engine light term) |
| `PROP_DifEms_Nrm`, `PROP_DifOpc_Nrm`, `ALIEN_Base`, `ALIEN_Exterior`, `BLDG_Accessories`, `BLDG_Floors` | every used map | all their outputs | nothing |
| `BLDG_Enterable` | Disable_Normals off | all its outputs | nothing |
| `BLDG_Enterable` | Disable_Normals on | colour, highlight | the normal |
| `VEH_Objects` | its one map | colour, glow, normal; its highlight a constant 0 | nothing |
| `PROP_Glass` | every map | colour (the reflection), opacity as a constant | the normal |

## Materials on made pieces (stage M2)

A game material named by its path on a made wall, floor or roof (a fracturing piece cloned from its donor), a ground
shape or a made shape (plain pieces), in place of its look's own. The statuses are the table's above; "played" names
the run. Started 18 December 2026 from audit A5 ([asset-library-a5-destroyed-materials-2026-12-18.md](asset-library-a5-destroyed-materials-2026-12-18.md),
F-590 to F-592). EXP-193 (19 December, the baked build, at night) played the rows marked so, F-597 to F-605.

| Piece | Material | After a break | LWR | EW | Evidence |
| --- | --- | --- | --- | --- | --- |
| made wall | its look's own (the donor's slots) | the donor's `_Destroyed` twins | **played** | untested | EXP-90, EXP-110 and the earlier made-wall runs; EXP-193's twins |
| made wall | a face showing another look's side, its materials brought from another map | its intact material (no entry) | **played** | untested | EXP-110 (F-284): both faces kept their look round the break |
| made wall | a game material by name in place of the look's, its slot's entry its twin | the named look kept round the hole | **played** | untested | EXP-193 C8A (BLDG_Enterable brick), F-600 |
| made wall | a game material by name, its slot's entry empty | the named look kept round the hole | **played** | untested | EXP-193 C8B, C1 (ENV_Terrain grass), C6 (BLDG_Enterable brick), F-600 |
| made wall | a game material by name, the donor's entry left | the donor's look over the whole wall (the hazard) | **failed** (as expected) | untested | EXP-193 C8C, F-599 |
| made wall | a ground material (ENV_Terrain) on the faces | as above | **played** | untested | EXP-193 C1, F-598 |
| made wall | a prop's material (PROP_Objects, masked, no permutation) on the faces | not broken | **played** | untested | EXP-193 C2, F-598: opaque, no holes |
| made wall | a building material (BLDG_Enterable), world-mapped, long and across a join | not broken (C9); kept (C6) | **played** | untested | EXP-193 C6, C9L, C9J, F-598: no seam at the join |
| made wall | the map's own inside wall material on one side | not broken | **played** | untested | EXP-193 C5, F-598 |
| made wall | a material without the static lighting usage (refused by the fitness rule) | not broken | **failed** (as expected: the default material) | untested | EXP-193 C7, F-597 |
| made wall | a game material by name on the inside faces (slot 5) | drawn flat and dark, as the look's own | unclear | untested | EXP-193 C8A to C8C, F-601 |
| made floor or roof | a game material by name on its top (ENV_ForestGround dirt) | not broken under 35 or 1000 lying on the ground | **played** (drawn, walked on); its break unclear | untested | EXP-193 C3, F-603, F-604 |
| ground shape | a game material by name (BLDG_Enterable stucco) | (no list: plain pieces don't break) | **played** | untested | EXP-193 C4, F-604: low cover kept |
| made shape | a game material by name | (no list) | untested | untested | not in EXP-193 |

Cut-away: no free-standing made wall cut down or faded for a unit behind it, its look's own or named (F-602); the
building cut-down with a named material was not played. Everything above survived a save and a reload (F-605).
The base table at the top is unchanged by EXP-193: its played rows stand for `material_rows.RUNS`, which this run did
not change.

### What the editor offers since stage M2's second half (19 December 2026)

The rows above became the project format's: a made piece names a material on a zone (project schema 24, prefab
schema 12; [the contracts, section 25a](../editor-contracts.md)), and the fitness rule decides what the Build puts there
(F-653). What each zone offers, and the run that settles each row still open (EXP-195, built offline on a day map:
F-654):

| Zone | Offered | After a break | Built | Played | Open, for EXP-195 |
| --- | --- | --- | --- | --- | --- |
| a wall face's surface (both slots, or the main one where the band is named apart) | any material `fitness(fracturing)` offers | its twin where the index has one, else none | quick and baked | EXP-193 (C1, C6, C8A, C8B); EXP-195 by day, kept round holes (F-780, F-782) | |
| a wall face's band | as the surface | as the surface | quick and baked | not apart (EXP-193 and EXP-195 named both) | the band apart, `modeV: fit` |
| a wall's trim (the crown) | as the surface | as the surface | quick and baked | EXP-195: a cream crown on the prefab's wall, kept at a break (F-780, F-782) | |
| a wall's inside faces | `fitness(fracturing)`, since stage M3a; since stage M3b mapped by the material's own repeat, each face by its own plane (`insideMapping`, KB-153's fix) | as the surface | quick and baked | flat black on every wall by day too, grass named included (F-781): the relight's light, fixed in stage M3a (F-830, F-831); EXP-200 by day: lit where the sun falls, as the game's walls' (F-837, F-838); a named material drawn stretched in the look's mapping, grass as an olive smear (F-839, KB-153) | the material's own repeat on the cut faces (EXP-203) |
| a floor's or roof's top (with its edges) | `fitness(fracturing)` | twin, else none | quick and baked | lying on the ground, unbroken (F-603, F-604); EXP-195: a raised floor breaks from below and above as its twin, its top black from above in a made room, its twin's too (F-783, F-784): a closed room with no light inside, which the game's bake leaves dark too (F-832); a roof's brown brick drawn and kept round its hole (F-780, F-784); EXP-200: with a light in each storey the tops draw lit from above (F-840), one blast took the whole floor (F-842) | a raised floor's named top round its hole (a larger room or a smaller blast) |
| a floor's or roof's underside | `fitness(fracturing)` | twin, else none | quick and baked | no | |
| a ground shape's top (with its sides) | `fitness(ground)` | (a plain piece: no list) | quick and baked | EXP-193 C4; EXP-195 the prefab's block (F-780) | |
| a wall of a building (a ground and a prop material) | as the surface | as the surface | quick and baked | EXP-195: grass outside cuts down as its twin room's, full cover (F-785, F-787); the prop's sheet on the room side not seen (dark, F-783); EXP-200, a light inside: the sheet seen, lit (F-841) | |

Plain Enemy Within: none of this is Long War's own. The fitness rule reads the install's own index; EW's maps hold the
same materials EXP-193 and the trial name, but its holders and its index are its own and were not built here.

### Materials made from the user's pictures (stage L4a, 19 December 2026)

A material made from the user's own pictures (asset kind `material`, [the contracts, section 27g](../editor-contracts.md))
is written by the Build as its own textures and one instance on `PROP_Objects` by the recipe, for every use (F-800),
its physical material its surface's. Its destroyed entry is left empty (F-801). Built offline for EXP-199 on
URB_TruckStop_EWI by day (F-803 to F-806); played in EXP-199 by day (F-810 to F-817): every use drew, lit and broke
as its twin, the colours the pictures' under the map's warm light (F-812).

| Use | Base, route | After a break | Built | Played | Open |
| --- | --- | --- | --- | --- | --- |
| a wall face's surface | `PROP_Objects`, recipe | its material kept (no entry) | quick and baked (EXP-199 W1, W2) | EXP-199: drawn beside its twin, kept round holes, cover as the twin (F-810, F-814, F-816) | the plaster's and sandstone's relief not measured |
| a wall face's band, fitted once (a dado) | as above | as above | quick and baked (W1, the prefab) | EXP-199: one band at the foot, no repeat (F-811) | the end returns a few units off (KB-149); the diamonds on a shaded face |
| a wall's trim | as above | as above | quick and baked (W3) | EXP-199: the crown in limewash, kept round holes (F-810) | none |
| a floor's or roof's top | as above | as above | quick and baked (R1) | EXP-199: the roof's top drawn in the sun and kept over a break (F-815) | a floor's top in a lit room (a closed one is dark, F-832) |
| a ground shape's top | as above | (a plain piece: no list) | quick and baked (G1, G2, the prefab's step) | EXP-199: drawn, walked on, its normal map lit from the sun's side (F-810, F-813) | footsteps on PM_Dirt not told |
| a model's slot | as above | (the model's own break) | quick and baked (M1) | EXP-199: drawn and lit as a prop beside the file's own (F-810) | none |

Not offered: a wall's inside faces (as for game materials). Plain Enemy Within: the base and the physical materials
are the game's own in every install; nothing here was built for one.
