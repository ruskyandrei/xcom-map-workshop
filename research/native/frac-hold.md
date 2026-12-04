# How a fracturing piece can hold: health, the keep-whole setting and the columns in the executable

4 December 2026. The holding floors and joint posts plan, step A0 (the plan is private). Read-only:
- a disassembly of `XComEW.exe` (`<lab>\re\XComEW-copy.exe`, with the helpers in `tools/re/`);
- EW's `Engine.upk` class property chains, read in chain order for the field offsets;
- the decompiled XComGame scripts of plain Enemy Within (its `(LW Backup) XComGame.upk`), LWR 2.x and LWR v3 beta 22;
- the UDK 2011-09 sources, for names;
- a census of every fracturing actor of the 153 maps the editor's library lists (4,126 actors, 3,658 placed in a
  persistent level), read with `tools/upk`.

Nothing was run in the game. Builds on [frac-neighbours.md](frac-neighbours.md), whose addresses are kept, with two
corrections (section 5). Findings register F-294 (the report this answers), F-68 (how much a hit counts).

## Short answer

- **Health.** `ResetHealth` gives every fragment its toughness's `Health`, or 1 with no toughness or a `bFragile` one.
  It runs from `PostBeginPlay` at every map or save load (health is not saved). `bInvincible` is never read for a
  fracturing piece, natively or in its scripts. `DamageColumn` subtracts the hit from every fragment its column's
  `FragCache` lists, testing no destroyable flag, root, top or bottom setting or toughness; a fragment listed by several
  damaged columns loses the hit once per listing.
- **What can be spared.** A fragment that reaches 0 is queued whatever its record says, and the damage resolution
  hides every queued fragment except the mesh's core (`CoreFragmentIndex`). The record's `bCanBeDestroyed`, the
  component's `bTopFragmentsRootNonDestroyable` and `bBottomFragmentsRootNonDestroyable` and the island routine belong
  to engine paths the battle never takes.
- **Only listed fragments are ever hidden.** A piece with no `FragmentColumns` takes no damage at all, and a fragment
  no column lists can never be hidden, by any hit: a 1000-point hit, `bAlwaysFracture` and `TakeDirectDamage` all go
  through the columns. Columns are never made again in the game (the one native builder runs from the editor's
  "Generating World Data").
- **The keep-whole setting** (`bPreventChunkRemoval`, bit 2 of the component's dword at +0x300) never touches the
  damage: such a piece breaks as any other. It makes the resolution skip working out the tiles over the broken
  fragments, keeps every triangle in the drawn mesh, and makes `IsFragmentVisible` answer true for every fragment.
- **So the report's floor** (F-294): the rocket broke it as it would any floor; its tiles were never worked out again
  and its geometry still counts (high confidence). Its look's `_Destroyed` materials, with the component's
  `bUseVertexColorDestruction` and `bUsesDestroyedMaterials`, most likely cut the broken parts out of the picture
  (medium: from the materials' static switches `Damaged` and `UseDestructionAlpha` and the attach code; the shader was
  not read). A rocket may break what a grenade does not because a slab's column lists every fragment its cell
  touches: a blast reaching more columns takes its 35 from one fragment several times, past masonry's 80.

| Lever | Supported | Confidence |
| --- | --- | --- |
| L1: no columns on a slab that holds; a post's fragments in no column's FragCache | yes (other pieces' links to an empty piece's columns dropped) | high |
| L2: fragments saved not destroyable in the mesh's record | no: never read in battle | high |
| L2b: a post as the mesh's core | in part: never hidden, but one core a mesh, drawn only once something is hidden | high (code), not played |
| L3: the component's bottom or top root setting and threshold | no | high |
| L4: a toughness with `bInvincible` | no | high |
| L4: a toughness with a huge `Health` | yes | high |

## 1. The natives (addresses in the exe copy)

| What | Address | Note |
| --- | --- | --- |
| XComFracLevelActor vtable / XComDecoFracLevelActor vtable | `0x01AB9AA0` / `0x01AB9EA8` | `ApplyDamage` +0x3F8, `DamageColumn` +0x3FC, cover debris +0x400 (`0x00A1D080`, returns 0 for the plain class) |
| FracturedStaticMeshActor vtable | `0x0194CC38` | `BreakOffIsolatedIslands` base `0x009B7AF0` at +0x3DC |
| FracturedStaticMeshComponent vtable | `0x0194C900` | +0x314 `IsFragmentVisible`, +0x32C `IsElementFragmentVisible`, +0x330 `UpdateVisibleFragments` |
| `ResetHealth` (+0x3D8) / its exec | `0x007CE570` / `0x00DAE710` | the engine's base `0x00DC1770` is not used |
| `ApplyDamage` / `DamageColumn` | `0x00E60F50` / `0x009F9BC0` | |
| The damage resolution | `0x00D83380` | the IDestructible interface's slot +8 (`this` = actor + 0x250) |
| The deco piece's resolution | `0x00EB36A0` | the resolution, then its debris update `0x0055A460` |
| The end of a damage frame | `0x00CBD110` | slot +8 on each actor listed; called from `DealDamage` (`0x00611CA0`) |
| XComWorldData / `RebuildTileDataExtents` | `0x00922BF0` / slot +0x210 (exec `0x006A68C0`) | |
| `SetVisibleFragments` | `0x00465620` | called by its exec and the resolution only |
| `IsFragmentVisible` / `IsElementFragmentVisible` | `0x0062B1F0` / `0x0105B910` | each: UE3's rule OR the keep-whole setting |
| The component's `IsFragmentDestroyable` / `IsRootFragment` | `0x00BBE410` / `0x0056C710` | called by their execs only |
| The mesh's `IsFragmentDestroyable` / support test / core | `0x004D43E0` / `0x007BF680` / `0x00C793C0` | record +0xA4; component +0x370 bits 4 and 8, +0x374; mesh +0x274 |
| The engine's native `BreakOffPartsInRadius` | `0x00FD9F80` | never reached: the XCom script's event overrides it |
| The editor's column builder | `0x00930EE0` | only from "Generating World Data" |

Offsets: `ChunkHealth` this+0x1D8, `BreakOffPartsResults` (the fragments queued) +0x234, `BreakOffColumnResults`
+0x240; on XComFracLevelActor its IDestructible table +0x250, bools +0x258, `LastFilterBox` +0x278, `Toughness`
+0x294, `FragmentColumns` +0x2C8. The toughness: `Health` +0x3C, bools +0x40 (1 `bFragile`, 2 `bInvincible`). The
component's dword at +0x300: 1 `bUseVertexColorDestruction`, 2 `bPreventChunkRemoval`, 4 `bRequiresVertexColorInit`,
8 `bUsesDestroyedMaterials`; `VisibleFragments` +0x310, `DestroyedChunks` +0x328. The mesh record's last field (+0xBC)
is the fragment's column index (`0x00CA2A90`), which frac-neighbours section 2.3 called EW's index.

### 1.1 `ResetHealth` and `DamageColumn` (high)

- `ResetHealth` sizes `ChunkHealth` to the mesh's fragments and gives each `Toughness && !bFragile ? Health : 1`. It
  is the only native read of the toughness. `ChunkHealthScale` is ignored.
- `DamageColumn`, for each FragCache entry: the height filter and the column-index pass of frac-neighbours section
  2.3; a `FragIndex` past `ChunkHealth` logs "CachedFrag.FragIndex >= ChunkHealth.Num" and "REBUILD PATHING!" and
  drops the rest of the column; otherwise the hit is taken off, and a fragment newly at 0 or under is queued and marks
  its column damaged (destroyed within 30 of the column's bottom). Nothing reads the mesh's record, the component's
  root settings or the toughness here.

### 1.2 The keep-whole setting (high for where it is read; medium for what is drawn)

An addition of EW's to FracturedBaseComponent. A scan of the whole exe found three readers and no writer:
1. the resolution (at `0x00D83632`): with the setting on it skips both the box round the newly hidden fragments and
   `XComWorldData.RebuildTileDataExtents(centre, half size + (96, 96, 64))`;
2. `IsElementFragmentVisible`: the index buffer is built from it, so every triangle stays drawn;
3. `IsFragmentVisible`.

It is not read by `ApplyDamage`, `DamageColumn`, `RecordDamageEvent`, `TakeDirectDamage` or `TakeSplashDamage`. The
scripts read it four times, for a dying unit's body not to smash such a piece (`XComUnitPawn`, `XGAction_Death`).
After a break the component is attached again: `DestroyedChunks` is made from every hidden fragment, and the vertex
colour destruction is painted again when bit 1 is set. URB_PoliceStation's `XComFracLevelActor_1` (Core 512 SFloor B)
saves bits 1, 2 and 8, with `_Destroyed` materials.

### 1.3 The damage resolution (high)

After sending the events, `DealDamage` and the other damage dealers end the frame (`0x00CBD110`), which runs each
listed actor's resolution. It is not `Tick` and not a script event. The resolution:
1. returns at once when the queue or `FragmentColumns` is empty;
2. sets each queued fragment that is still visible and is not the core to hidden; drops the rest from the queue;
3. if any is left, calls `SetVisibleFragments` (an update and a deferred attach), then the impact effects and the
   fracture sound;
4. unless the setting is on, works the tiles out again over the broken fragments' box;
5. clears `bNeedsDamageResolution`.

Not followed: whether a piece damaged only through a neighbour's listing, outside the blast, is in the frame's list.

The island routine never runs in battle: no native damage path and no XComGame script calls
`BreakOffIsolatedIslands`; its one native caller is the touch breaking of `TickSpecial`, only with
`bBreakChunksOnActorTouch`.

### 1.4 A piece with no columns, and a fragment in none (high, but medium for "nothing else reads them")

Nothing happens in `ApplyDamage` or the resolution; the plain class makes no cover debris anyway; the piece is not
saved for a checkpoint (`ShouldSaveForCheckpoint` false), and the debris instancing registers nothing for it. A scan
for code indexing `FragmentColumns` found the damage path, the deco piece's debris updates, that registration and the
editor's builders: no tile or cover builder. The one trap: another piece's `FracActorCache` naming a column of a piece
with none logs "ColumnIdx >= FragmentColumns.Num" and "REBUILD PATHING!" and returns (harmless; the Build lists none).

A fragment no column lists is never queued or hidden; it stays drawn and present to the tiles worked out round it.

### 1.5 The 1000-point hit and other breakers (high)

`RecordDamageEvent` counts 1000 for a causer that is not a projectile and for a `bAlwaysFracture` piece; that hit
still goes through the columns. The routes that hide fragments without them (the engine's native
`BreakOffPartsInRadius`, touch breaking, a radial impulse's own path, a checkpoint's restored visibility) do not reach
XCom pieces or only restore what was saved.

## 2. The game's own pieces (the census)

- **Column cores.** 21 meshes save one fragment not destroyable, always the last, which is the mesh's core; no other
  mesh names a core. 122 of their 129 placed pieces list the core in a `FragCache`, always in column 0 (the bottom
  storey's) at its foot. So the game keeps a core standing by its being the core (1.3, step 2), not by leaving it out
  of the columns.
- **Fragments in no column** are common: 247 of the 3,572 placed pieces with a mesh leave some fragment out of every
  column (PoliceStation2ndFloor 27 of 108), visible ones among them.
- **No component** of the 4,126 saves the bottom or top root setting or its threshold.
- **Every placed piece that draws a mesh saves columns.** The 86 that save none draw nothing (no mesh, no toughness).
  A slab with no columns has no forerunner among the game's pieces.
- **Floors and roofs.** 179 placed in all: 164 keep their fragments (every full floor or roof that names a toughness),
  15 do not (corner trims, URB_Bar's upstairs strip `XComFracLevelActor_17` and its copies, the fish shack's and the
  subway cars' roofs). None is `bAlwaysFracture`; none names an invincible toughness. Masonry 130, metal 34, none 12,
  wood 3.

## 3. The scripts side by side

- **The same in plain EW, LWR 2.x and LWR v3:** `XComFracLevelActor`'s `TakeDirectDamage`, `RecordDamageEvent`,
  `BreakOffPartsInRadius` and `TakeCollateralDamage`; `XComProjectile`'s `DealSplashDamage`, `ProcessTouch` and
  `Explode`. LWR adds perk and ability checks to `TakeSplashDamage` only.
- **What a hit counts:** `(DamagingProjectile != none && !bAlwaysFracture) ? DamagingProjectile.WorldDamage : 1000`.
  A rocket or grenade counts its `WorldDamage`: in LWR its `iEnvironmentDamage` times `DASHING_REACTION_MODIFIER`
  (1.0), 35 for the rocket and the HE grenade; in plain EW `iEnvironmentDamage` plus the weapon's damage, from plain
  EW's config: rocket 500 (radius 336), HE grenade 250 (radius 240), blaster launcher 500. So on plain EW a blast
  breaks far more of a fracturing piece than on LWR.
- **LWR v3** sets `bCausesFracture` on `XComDamageType_Bullet` (stray shots now break pieces), and its mutator's
  Demo Charge calls `DamageColumn(column, feet + 192, 1000, false)` on the columns meeting the charge's box, skipping
  floor pieces, pieces with no mesh and invincible toughnesses, then works the tiles out again itself. Both reach a
  piece through its columns only.

## 4. What it means for made pieces

- A made floor or roof that holds saves no columns (L1): no blast, bullet, Demo Charge or exploding prop takes any of
  its fragments, on plain EW or Long War. The keep-whole setting is harmless on it.
- A made floor or roof that breaks in battle keeps its columns and has the keep-whole setting off, so the tiles over
  a broken part are worked out again.
- A post in a made wall is a set of fragments no column lists (L1). Saving them not destroyable (L2) changes nothing
  in battle; it marks them as the game marks its column cores.

## 5. Corrections to frac-neighbours.md

- The vtables are `0x01AB9AA0` (XComFracLevelActor) and `0x01AB9EA8` (XComDecoFracLevelActor); `0x01AB9E98` and
  `0x01ABA2A0` there are the slots' addresses.
- The list that takes the centres of columns outside the filter box (its section 2.1) is the XComWorldData object's
  (+0x230), not the piece's.
- LWR's own config gives the HE grenade a radius of 240; the 288 of its section 2.3 was read from a lab copy whose
  config had been changed.
