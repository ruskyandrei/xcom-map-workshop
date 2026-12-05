# How XComWorldData makes ladder links (XComEW.exe, read-only)

> Copied into the repo on 4 November 2026 from the lab folder `<lab>\re\ladder`. The helper scripts it names are now in
> `tools/re/`; the disassembly dumps (`*.txt`) stay in the lab, since they are decoded game code.

4 November 2026. Static reading of `<lab>\re\XComEW-copy.exe`. Nothing was run or patched.
Disassembly dumps are in this folder (`dis_*.txt`). `clsname.py` maps `PrivateStaticClass` pointers to class names
(`python clsname.py -a dump.txt` annotates a dump).

## Summary

- **One function makes every ladder link: `0x777580`.** The notes called it "DropDown". It is a
  `UXComWorldData` thiscall taking `const TTile*`. Both the full build and the runtime rebuild call it:
  - full build: `UXComWorldData` vtable slot `0x144` = `0x988D40`, reached from `execBuildWorldData` `0x68FFB0`;
  - runtime rebuild: consumer `0x46C700`, step 5, at `0x46D99E`.
- **It finds ladders with an actor iterator, `TActorIterator<AXComLadder>`** (`operator++` = `0x8329A0`).
  - The iterator walks every actor of every level in `GWorld->Levels`: the persistent map and every streamed level
    that has been added to the world.
  - It keeps `IsA(XComLadder)` actors (subclasses too) and skips objects with ObjectFlags bit `0x2_00000000`,
    most likely RF_PendingKill.
  - It does **not** check bHidden, collision, bStatic, Tag, eType, Outer/level or the rebuild box. There is no
    ladder list.
- **Tiles:** with `fwd` = the ladder's rotated local X axis and `h` = `GetHeight()`:
  - top point `T = Location + 76·fwd + (0,0,h+8)`;
  - bottom point `B = Location − 16·fwd + (0,0,8)`.
- **Conditions:**
  - The top tile needs static flag `0x2000` (floor), either in tile(T) or in the tile below it (Z−1, only when
    Z−1 ≥ 1).
  - The bottom tile, tile(B), needs `0x2000` itself. There is no fallback for the bottom.
  - Nothing is checked for blocking.
- **Runtime versus bake:**
  - The bake calls the function once, with tile (−1,−1,−1) meaning "all ladders", after every tile's Neighbors are
    built.
  - The runtime rebuild calls it once for every tile in its work set, right after `0x905780` rebuilds that tile's
    Neighbors. It handles **only ladders whose bottom tile is that tile**.

## Addresses

| What | Address |
| --- | --- |
| `AXComLadder` StaticClass pointer | `0x1D422C4` (GetPrivateStaticClass `0xF515C0`, init `0xB22C30`) |
| `AXComLadder` vtable | `0x1AC6BA0` (InternalConstructor `0xF11430`) |
| `GetHeight` (vtable slot `0x3DC`) | `0xBD6AB0`; exec stub `0x977470` |
| Bounds helper used by GetHeight | `0x104E4D0`: component `[ladder+0x208]` Bounds (Origin `+0x5C`, Extent `+0x68`) united with Location `[+0x54]` |
| Local top point `(0,0,h)` / world if arg | `0xC3ADD0(out, bWorld)` |
| Local origin `(0,0,0)` / world Location if arg | `0x5FB270(out, bWorld)` |
| LocalToWorld from Location `+0x54`, Rotation `+0x60`, DrawScale `+0x6C`, DrawScale3D `+0x70` | `0xB3ACC0` |
| `TActorIterator<AXComLadder>::operator++` | `0x8329A0` |
| **Ladder link builder** | **`0x777580`** (to `0x77832E`) |
| Full build (BuildWorldData, vtable `0x144`) | `0x988D40`; ladder call at `0x98A415` with (−1,−1,−1) (`or esi,-1` at `0x98A217`) |
| Runtime consumer step 5 per tile | `0x46D965` → `0x905780(tile)`, then `0x46D99E` → `0x777580(tile)` |
| IsPositionOnFloor implementation (vtable `0x16C`) | `0x56E7B0`: returns `staticflags(tile(pos)) & 0x2000` |
| Static floats | `(76,0,8)` at `0x1D42DA0` (from `0x186A008`, `0x186C780`); `(−16,0,8)` at `0x1D42D94` (`0x18722D8`) |

Other `XComLadder` class users, not needed here:
- `0x6855F0` and `0x9BA250`: trace-hit filters inside the world-data trace `0x619670`. `0x9BA250` rejects ladders;
  `0x6855F0` accepts them.
- `0xA58810`: a similar trace filter.
- `0xBD6D40`: `Cast<AXComLadder>`.
- `0x848950`: a vtable entry at `0x1AEC850`; not read.

## Pseudo-C of `0x777580`

The lab copy has a pseudo-C reconstruction of the function. It is left out here, since it is
decoded game code; the summary above and the answers below say what it does.

**Checked against the bake (high confidence).** URB_Bar's baked XComLadder_4 links are
`(432,1312,24)→(432,1220,402)` (up) and `(432,1220,500.872)→(432,1312,24)` (down). XComLadder_3 has the same
pattern along X. They match the code exactly:
- Location ≈ (432, 1296, 16), yaw −90°, so fwd = −Y;
- h = 476.872;
- the top point at z 500.9 falls in tile Z 7, which has no floor, so the code steps down to Z 6;
- the up link lands at the top tile's FloorLocation.Z, 402.

So the bake used this same function.

## Answers

### 1. How ladders are found (high confidence)

`TActorIterator<AXComLadder>` (`0x8329A0`):
- It walks `GWorld->Levels` (`[GWorld+0x44]` data, `+0x48` count) and each level's `Actors` (`[level+0x3C]`,
  `+0x40`).
- In levels other than `[GWorld+0x50]` it starts at actor index 1 (it skips each sublevel's first actor).
- It filters with `IsA(AXComLadder)` (class chain at `+0x34`/`+0x48`) and `!(ObjectFlags & 0x2_00000000)`.

So every ladder in the base map, `patch_bar` and our patch level is visited, as long as its level is in the world.
XComWorldData keeps no ladder list.

### 2. What a ladder must meet (high confidence)

Only the tile tests below. Not checked: bHidden, bCollideActors/SetCollision, bStatic, Tag, eType, which level it is in,
and whether it lies inside the rebuild box.
- In the runtime rebuild, the ladder's **bottom tile must be a tile of the work set**.
- That tile must sit at level 0 or carry one of the low 12 bits (those bits are what queue a tile).

Pending-kill (destroyed) ladders are skipped.

### 3. Top and bottom tiles (high confidence)

`h = GetHeight()`, which is `max(Bounds.Max.Z, Loc.Z) − min(Bounds.Min.Z, Loc.Z)` of the component at `+0x208`.
Points are local offsets put through LocalToWorld:

> 4 December 2026 (EXP-119, findings register F-322): whether the actor's scale enters these points was never seen:
> the game's maps scale no ladder, and Long War's map patches set every ladder of the map's kinds to DrawScale3D
> (1, 1, 1.001) when the battle loads. The Build puts a sized ladder's size on its mesh component's Scale3D instead
> (native_copy.py `mesh_sized`), which leaves the actor unscaled: its points are then 76 along its facing and h + 8
> up, h being its component's scaled bounds' (a ladder sized 1.15 as tall gave no climb to the roof its unsized self
> climbs to; one half as deep climbed). The editor's checks and the bake's link predictor (tile_links.py
> `ladder_points`) count them so.
>
> 5 December 2026 (F-325): the height sets the link's ends only. The climb itself is the unit's animations with root
> motion, get-on, `LoopAnimations` half loops and get-off, after which `XGAction_ClimbLadder` sets the unit at the
> link's end. A ladder sized taller with its donor's count played the donor's climb and jumped the rest, so the Build
> writes a sized ladder's count for its new height (native_copy.py `ladder_loops`). The get-off is picked at the top
> by the native `XGUnitNativeBase.DoClimbOverCheck(destination, bUseDestinationZ)`: up, `StopB` when it says there
> is something to climb over (URB_Bar's ladder to a roof behind a parapet, 4 loops for a roof 378 up), else `StopA`.

| Point | Formula |
| --- | --- |
| Top | `Location + 76·fwd + (0,0,h+8)` |
| Bottom | `Location − 16·fwd + (0,0,8)` |

The script's ±52 in GetPath is used only for the unit's movement, not here.

Requirements, all on **static flag `0x2000`**, which is what `IsPositionOnFloor` returns:
- **Top:** tile(Top) has `0x2000`, or, if not, the tile one below has it (only when that tile's Z is at least 1). The
  link then targets the lower tile.
- **Bottom:** tile(Bottom) has `0x2000`.

Nothing is checked for blocking, cover or line of sight.

Both links have cost 1.0 and the types `[ClimbLadder, Landing]`. (22 November 2026: only the first DropDown link of
the top tile goes, and the ladder's height is its component's Bounds' (neighbour-links.md, sections 0 and 6).)
Adding the down link removes every DropDown link on
the top tile.

### 4. Bake versus runtime (high confidence on the code, medium on the effect)

| | Full build (`0x988D40`, BuildWorldData) | Runtime rebuild (step 5 of `0x46C700`) |
| --- | --- | --- |
| How it calls the builder | once, `(−1,−1,−1)` = all ladders | once per tile in the work set, with that tile |
| When | after the Neighbors of every tile are built | right after `0x905780` rebuilds that tile's Neighbors |
| Which ladders | all | only those whose bottom tile is that tile |

Consequences at runtime:
- **Ladders are relinked only when their bottom tile is rebuilt.** A ladder whose top tile is rebuilt but whose
  bottom tile isn't loses its down link for good.
- **Order hazard.** The work set is filled X outer, Y middle, Z inner (`0xE6ECB0`). If the top tile comes later in
  the work set than the bottom tile, `0x905780` empties the top tile's Neighbors afterwards, and the down link
  (top → bottom) is lost. The up link survives.
  - XComLadder_15: the top tile (33,32,6) has a smaller Y than the bottom tile (33,33,0), so the top is processed
    first and both links survive.
  - At the new place, the bottom (34,20,0) comes before the top (34,21,6), so the down link would be lost. The up
    link would not.
  - Medium confidence: this assumes the TSet keeps insertion order.

## The runs, read against this

| Run | Result | Explained? |
| --- | --- | --- |
| 13 | Links at (33,33,0) survive | Yes. They are rebuilt by XComLadder_4 itself and by `patch_bar`'s XComLadder_15, whose bottom tile is (33,33,0) and is in the work set. |
| 15/16 | Moved links at (34,20,0) are wiped and nothing remakes them | Yes. `0x905780` empties them, and no ladder has its bottom tile at (34,20,0). |
| 17 | North climb is remade by the hidden, non-colliding XComLadder_15 | Yes. Hidden and collision are not checked, and its own tiles give (33,33,0) ↔ (33,32,6) exactly. |
| 17/18 | XComLadder_4 at (528,48,16) yaw +90 and XComLadder_905 at (524,68,14) yaw +90 get no climb | See below. |

For the last row, both ladders give the bottom tile (34,20,0) and a top point at z ≈ 500, in tile (34,21,7), which
steps down to (34,21,6). Both ladders are visited, and the bottom tile is processed: its baked link was wiped, which
shows that. So the only test left that can fail is a floor test:
- most likely **no `0x2000` on (34,21,7) or (34,21,6) after the rebuild**, meaning the copied roof gives no floor
  there;
- or, less likely, no `0x2000` on (34,20,0).

Run 18 changed the ladder and nothing changed, which fits a cause in the tiles, not in the ladder. This is an
inference: the flags at the new place were not read.

## What is left

- Not checked: why the rebuild does or doesn't give the copied roof a floor bit. The leads are:
  - the floor and trace steps `0xA0A2B0`, `0xF0D8F0` and `0xE1F390`;
  - the world-data trace `0x619670`, which has a switch on trace type and class filters for XComCoverInterface,
    XComInteractiveLevelActor, XComDestructibleActor and XComLadder;
  - the trace filter `0xA58810`, which checks XComLevelActor, XComFracLevelActor and XComPawn.
- What the byte at Actor `+0x9D` means. When it equals 1, both trace filters ignore the actor. Not identified.
- `0x848950` was not read.

## Recommendation

1. **Probe the exact native conditions** after `IsRebuildingTiles()` turns false. Use the ladder's own numbers:
   `fwd = vector(Rotation)`, `T = Location + 76*fwd + vect(0,0,8) + vect(0,0,1)*GetHeight()`,
   `B = Location - 16*fwd + vect(0,0,8)`.
   - Log `IsPositionOnFloor(T)`, `IsPositionOnFloor(T - vect(0,0,64))` and `IsPositionOnFloor(B)`.
   - The link exists only if the last one is true and either of the first two is true.
2. **If the top is false:** make the copied roof give tile (34,21,6) a floor.
   - The tile must be in the work set (seeded) and the rebuild's floor step must accept the copy.
   - Or turn the ladder so that its top point lands over a tile that already has a floor.
3. **To make sure of the down link:** once the main rebuild has finished, call `RebuildTileDataExtents` again on a
   box that holds only the bottom tile. Centre it on the bottom tile with extent about (16,16,16).
   - This reruns `0x905780` and `0x777580` for that tile with the final flags and makes both links.
   - It leaves the top tile alone.

## The rebuild's work set, and a ladder copy's order (8 November 2026, step G5)

> 22 November 2026: `SphereRadius` below is the volume's brush's sphere times the volume's largest scale, not the
> diagonal of its scaled box (findings register F-150). The Build's reading of it (`native_copy.volume_sphere`) was
> corrected that day, and the small volume over T′ is placed by its sphere since.

Read from the executable copy for the cars, doors and ladders plan (step G5), by a
helper agent and reviewed here; its full notes and dumps stayed in the session's scratch folder. Nothing was run in
the game. It corrects recommendation 3 above for copies made in the map: there, every rebuild is queued by
`XGBattle.DoWorldDataRebuild` in one frame, and a second request for the foot tile changes nothing.

**One shared work set** (high confidence):
- `execRebuildTileData` (`0x9C26B0`) → vtable `+0x214` (`0x9E9B00`), which only builds the extents (XY, XY, Z) →
  `0xE6ECB0`. That loops X outer, Y middle, Z inner over the clamped box and adds each tile whose static flags have a
  bit in `0xFFF` to one `TSet` at native world data `+0x48450`. It does nothing else.
- A tile already in the set is found (`0xE3A160`, `TSet::FindId`) and written back in its own slot
  (`0xE6F019`–`0xE6F036`): not moved, not added twice. A new tile is appended (`0xBA2850`, `TSparseArray::Add`).
- Nothing removes single elements (a scan of every use of the set's offsets: add, iterate, empty, reset,
  destructor, constructor, serialise), so the set never has holes and **its order is the order in which each tile
  was first added**. Nothing re-sorts it.
- When a call makes the set grow, it logs `WorldData: Restarting work queue (was %d, now %d tiles)` and restarts the
  consumer at stage 1 over the whole set (`0xE6F080`–`0xE6F0C4`). `IsRebuildingTiles()` (`0x85F5D0`) is `Num > 0`.

**The consumer** `0x46C700`, called only from the world data's tick (`0xCD1ED0`) while the set isn't empty, at most
`RebuildTileProcessRate` (native `+0x50534`) tiles a tick across its stages. Each stage is a full pass over the set in
slot order:
1. setup;
2. clear each tile's stores (`0x8670E0`), then re-add its interaction points (`0x5AD910`);
3. static flags and floor;
4. `0x7E8E30` (probably cover);
5. Neighbors (`0x905780`), then ladders (`0x777580`);
6. notify, then empty the set (`0x434F50`) and go back to stage 0.

Stages 2 to 4 finish for every tile before stage 5 begins, so the floor flags the ladder step tests are final; only
the order of tiles within stage 5 matters.

**What that means for a ladder** (inferred from the above, high confidence):
- The ladder keeps both links when its linked top tile T′ (tile(T), or the tile below it) is first added **before**
  its foot tile F, or is never in the set.
- When one volume adds both, T′ comes first for a ladder facing −X, or −Y; it comes after for +X or +Y, and when T′
  and F fall in one tile column (Z runs inner, and the foot is lower).
- **A second volume over the foot tile, after the copy's own, does nothing**: the copy's volume (a cube of half-size
  `SphereRadius`, bigger than its brush) has already added F.
- **A small volume over T′ alone, before every volume that reaches F in the level's actor list, works**: T′ takes the
  earlier slot whatever comes after. The Build can check the order exactly, from the volumes in actor order and the
  baked flags (only tiles with a bit in `0xFFF` are added).
- Calls before `DoWorldDataRebuild` come first: after a saved game loads, a broken door's
  `XComInteractiveLevelActor.OnLoadInteract` queues its tiles. The map's container saves the set too (taken to be
  the `u32 0` at 882,752 in URB_Bar, so empty there; inferred, medium-high).

**Interaction points** (store 5, native `+0x2025C`): stage 2 clears a tile's points (`0x82E1D0`), then `0x5AD910` adds
points back from a radius query of the world's collision hash around the tile's centre (radius 135.76; taken to be
`ActorRadiusCheck`), not from an actor iterator. A hit counts only if it is an `XComInteractiveLevelActor` in
`'_Pristine'`. So a door taken out of the level's actor list, never put in the collision hash, should get no points
back (inferred, medium-high; F-26's check in the game confirms it).

## The climb itself: DoClimbOverCheck and the start height (5 December 2026, invisible ladder plan L0)

Static reading of `<lab>\re\XComEW-copy.exe` and of the decompiled scripts (`XGAction_ClimbLadder.uc`,
`XComLadder.uc`, `XComTacticalController.uc`, `XComGameReplicationInfo.uc`), for the invisible ladder plan's stage L0
(its decision D10 and finding 8). The root motion of the climb's animations was read from the install's cooked
packages: the soldiers' AnimSet `CHH_SoldierMale_ANIMSET.Anims.AS_SoldierRifle`, whose ladder sequences are in
`GameUnit_XComCivilians_SF.upk` and the EXALT units' packages. Nothing was run or patched. The dumps and the scratch
readers (`root.py`, the per-track decoder) stay in `<lab>\re\ladder\l0`.

### Addresses

| What | Address |
| --- | --- |
| `execDoClimbOverCheck` (reads the vector and the optional bool, calls vtable `+0x638`) | `0xEC4550` |
| `XGUnitNativeBase` vtable (InternalConstructor `0xD0D140` → `0xDCC210`; objects `0x1BC8` bytes) | `0x1AEC218` |
| **`DoClimbOverCheck`** (the `0x848950` listed above as not read) | **`0x848950`** (to `0x848CDA`) |
| The unit's pawn | unit `+0x2BC` (as in line-of-sight.md) |
| `UWorld::MultiLineCheck(Mem, End, Start, Extent, TraceFlags, SourceActor, SourceLight)` | `0x9F2630` |
| `execComputePath2` → `XComPathingPawn` vtable `0x1AD2428` slot `+0x548` | `0x59A1D0` → `0xC58380` |
| The path builder: tiles and links to path points | `0x73B830` |
| A typed link's two path points | `0x9701D0(path, link, &offset, 0)` |
| `PathPoint` constructor (Position, Traversal, Actor; 0x14 bytes) | `0x6DC810` |
| `XComPath.Path` array; the pathing pawn's path; its unit pawn | path `+0x3C`; pathing pawn `+0x704`; `+0x6E4` |
| Tile position: centre in X and Y, `z·64 + 32` over the grid's bottom | world data vtable `0x158` = `0xD5B5E0` |
| The path search's test of one link for one unit (the lift rule, answer 5) | in `0xC26910`, `0xC270E4`–`0xC2712D` |
| Animation names of `ESingleAnim` | `XComGameReplicationInfo` defaults, `AnimMapping[19..46]` |

### 1. What `DoClimbOverCheck(Destination, bUseDestinationZ)` does (high)

- L = the unit's pawn's Location. With `bUseDestinationZ`, L.Z is replaced by Destination.Z + 32.
- d = the direction from L to Destination in X and Y only, made unit length (zero when they are closer than 0.0001).
- One `MultiLineCheck`: zero extent, trace flags `0x2082`, source actor the unit (not its pawn), no light, from
  (L.X, L.Y, L.Z − 32) to that point + 64·d. A level line, 64 long.
- It returns true when any hit's actor is not an `XComLadder` (or a subclass). Ladders are passed over.
- No tile data, floor flags or cover data are read. Nothing of the ladder itself is read: not its height, its loops or
  its place.
- The flags, by stock UE3's values, are movers (`0x2`), world geometry (`0x80`) and terrain (`0x2000`). So the line
  meets the map's `bWorldGeometry` pieces, movers and terrain, not pawns and not other actors (medium: the values are
  UE3's, not read here; the cover step's `0x860C0` line meets only `bWorldGeometry` actors, F-153).

How `XGAction_ClimbLadder.ChooseAnims` uses it, at the start of the action, before the unit has moved:

| Way | Call | True | False |
| --- | --- | --- | --- |
| Up | `DoClimbOverCheck(m_vDestination, true)` | get-off 23, `AC_NO_ClimbLadderUp_StopB` | get-off 22, `AC_NO_ClimbLadderUp_StopA` |
| Down | `DoClimbOverCheck(m_vDestination)` | get-on 25, `AC_NO_ClimbLadderDwn_StartB` | get-on 24, `AC_NO_ClimbLadderDwn_StartA` |

The other parts: up, get-on 19 `AC_NO_ClimbLadderUp_StartA`, loop 20 `MV_ClimbLadderUp_LoopA` (21
`MV_ClimbDrainUp_LoopA` for a pipe); down, loop 26 `MV_ClimbLadderDwn_LoopA` (27 for a pipe), get-off 28
`AC_NO_ClimbLadderDwn_StopA`. The lift has its own three each way (41 to 46) and no parapet choice.

So the two lines, along the ladder's facing from its place, with the path points of answer 4:
- **Up:** from the foot point's X and Y (16 behind the place, where the soldier stands) toward the top point, so
  from −16 to +48, at **32 over the top floor** (Destination is the top floor + 32, and the + 32 and − 32 cancel).
- **Down:** from the top point (+76, where the soldier stands on the roof) back toward the foot point, so from +76
  to +12, at the pawn's Location − 32, which is **32 over the top floor** for a soldier (its Location stands 64 over
  its floor: `CollisionHeight` 64 in `XComUnitPawnNativeBase`'s defaults, the mesh translated down by it).
- So the check asks: does a world-geometry piece stand at least 32 high over the roof's floor at the roof's edge? For
  a ladder at the middle of its foot tile, the edge is at +48: the up line ends on it, the down line crosses it.
  Something only in −16 to +12, or only in +48 to +76, is seen one way and not the other.

### 2. How far each animation moves the unit (high)

Root bone translation, in the unit's own frame (forward is the way it faces, toward the link's far end):

| Animation | Forward | Up | Shape |
| --- | --- | --- | --- |
| Up get-on `StartA` | 0 | **+96** | rises; cut at a third when `GetHeight` < 192 (below) |
| Up loop, whole | 0 | **+128** | the script's half loop is half of it: **+64**, one storey |
| Up get-off `StopA` | **92** | **+96** | rises 96 (frames 0–22), then steps forward 92 |
| Up get-off `StopB` | **116** | **+32** | rises 96 (0–20), forward 116 (20–26), drops 64 (30–36) |
| Down get-on `StartA` | **92** | **−96** | steps forward 92 (0–12), then down 96 |
| Down get-on `StartB` | **116** | **−32** | up 64 (1–9), forward 116 (9–19), down 96 (19–46) |
| Down loop, whole | 0 | **−128** | half: −64 |
| Down get-off `StopA` | 0 | **−96** | |

- The forward 92 is exactly the foot point to the top point (16 + 76). `StopB` and `StartB` go 24 further, and the
  end's set location takes the 24 back.
- The same numbers are in the soldiers' pistol set and in the Sectoid's and the Muton's sets (the Muton's get-on
  rises 93). The Zombie's differ (get-on 128, get-off 64), but its `StopB` and `StartB` also take exactly 64 off its
  `StopA` and `StartA`. EXALT units use the soldiers' set.
- So the climb's animated rise is **96 + 64·LoopAnimations + 96 with `StopA`**, and **96 + 64·LoopAnimations + 32
  with `StopB`**; going down, the same with `StartA` and `StartB`. The first is the census rule (LoopAnimations =
  nominal height / 64 − 3) exactly.
- **URB_Bar's ladder to a roof behind a parapet** fits the second: 6 storeys from its foot tile to its top tile (the
  roof 378 over the foot point), 4 loops, `StopB`: 96 + 256 + 32 = 384. The climb goes up 448, its nominal height,
  a storey over the roof, then over the parapet and 64 down onto the roof.
- The tracks: the get-ons and get-offs are stored as plain floats (exact). The loops are stored as 16-bit words
  (255 and 383 for the up loop); reading them as 128 per whole loop is inferred from the Muton's loop, stored as
  floats (+128 and −128), and from the census rule (high).

**The cut get-on.** When `GetHeight` is under 192 the script leaves the get-on after a third of its length. The
soldier's up `StartA` has then risen about 20 of its 96; the down `StartA` has stepped its 92 forward and gone
about 9 down. So for such a ladder, up plays about 20 + 64·LoopAnimations + 96 (or + 32 with `StopB`), and down
about 9 + 64·LoopAnimations + 96. A cut `StartB` stops before its forward step is done, about 64 up and 75 forward
(from the track's keys, not seen).

### 3. What that means for D10: a roof behind a parapet (high)

- **Yes, the loops need the extra storey there.** `StopB` does not climb the parapet's height on its own: it rises
  the same 96 as `StopA`, then drops 64. A climb of n storeys (foot tile to top tile) lands on the roof with
  **LoopAnimations = n − 3 when the get-off is `StopA`, and n − 2 when it is `StopB`**. The game's own parapet
  ladder does exactly that.
- With n − 3 and a parapet, the soldier's feet go forward at the roof's own height, through the parapet, drop 64
  below the roof, and are set 64 up onto it at the end. With n − 2 and no parapet, the soldier steps off a storey
  over the roof and is set 64 down.
- What picks `StopB` is the map's geometry at the top, not the ladder: the lines of answer 1. The Build can predict
  them with its own trace engine (`tile_world`): a zero-extent line against the world-geometry pieces, 32 over the
  top floor, from the foot point 64 toward the top point, and from the top point 64 back. The rule then is n − 2
  when the line meets something, n − 3 when not, for the invisible ladders and the sized ladders alike (F-325's
  gap). Where the two lines disagree, one count can't fit both ways; that can be warned about.
- Where the top handle stands (on the roof, or up to a storey over it) changes nothing here: the check and n come
  from the floors and the geometry.
- `StopB` lifts the feet a storey over the roof, so it clears a parapet up to about 64 high.
- Checkable offline: the census (`audit_ladders.py`) can run the same line on every game ladder and confirm that
  the ladders with n − 2 loops are those where it meets something.

### 4. The start height for `IsAtBottom` (high on the code)

`SimulatedInit` sets `m_bAscending = m_kLadder.IsAtBottom(m_vSource.Z)`, which is `m_vSource.Z < Location.Z +
GetHeight() / 2`. `m_vSource` is the path point of the climb (`XComTacticalController.ClimbLadderTraversalPoint`:
`m_vSource = Path.GetPoint(Index)`, `m_vDestination = Path.GetPoint(Index + 1)`). It is not the soldier's Location.

How the path points are made (`0x73B830`):
- A plain step's point is its tile's centre in X and Y, and its floor + 24 in Z (+ 32 more in the main loop).
- A typed link (ladder, drop, climb over) adds two points through `0x9701D0`: **the link's two positions + (0, 0,
  32)**, of its first and second traversal types (ClimbLadder, then Landing), with the link's PathObject (the
  ladder) as their actor. The point before is dropped if it lies within 48 of the first position.
- Large units add (48, 48, 0) as well.
- A later pass drops only Normal points that lie in line. The ladder's points stay.

The ladder's links (above): up from the foot point B = Location − 16·fwd + (0, 0, 8) to the top floor; down from
the top point T = Location + 76·fwd + (0, 0, GetHeight + 8) to B. So:
- **Up:** `m_vSource.Z` = **Location.Z + 40**, whatever the floor's height.
- **Down:** `m_vSource.Z` = **Location.Z + GetHeight + 40**.
- The middle is Location.Z + GetHeight / 2. **Up is taken as up only when GetHeight is over 80.** Down is always
  taken as down.

With the plan's mesh (`GetHeight` = h + 16, the ladder's place on the foot floor):

| Path | h | GetHeight | Middle | Up start | Taken as | Down start | Taken as |
| --- | --- | --- | --- | --- | --- | --- | --- |
| 1 storey | 64 | 80 | 40 | 40 | **down: `40 < 40` is false** (an exact tie) | 120 | down |
| 2 storeys | 128 | 144 | 72 | 40 | up, 32 to spare | 184 | down |
| 3 storeys | 192 | 208 | 104 | 40 | up, 64 to spare | 248 | down |

(Heights over the ladder's place.) For the one-storey path, a soldier at the foot is taken as being at the top.
The script then plays the down animations going up and sets the soldier on the roof at the end (inferred from the
script). The game never meets this: its shortest ladders (128 and the APC's 140) have `GetHeight` well over 80.

A one-storey path needs `GetHeight` clearly over 80, for example 96: the mesh up to h + 30 rather than h + 14.
Its top point is then 104 over its place, 40 over the top floor, so in the top floor's tile or the tile above it,
from which the game steps down, for any foot height within its tile.

### 5. What else the climb reads from the ladder (high for the script, medium for the native)

- **Script** (`XGAction_ClimbLadder`, `XComLadder`):
  - Location: the middle test, and the lift effect's place;
  - Rotation: `m_vFacing`, which the script sets and never uses, and the lift effect;
  - `GetHeight`: the middle test, the get-on cut under 192, the lift effect's `Height`, and the action's time cost
    (`int(GetHeight / 100)`);
  - `LoopAnimations` and `eType`;
  - the lift effect's three properties.

  The soldier's facing comes from `TurnTowards(NextPoint)` before the action starts: the link's far end, which lies
  on the ladder's facing line. The root motion plays in that frame.
- **Native:**
  - the link builder: Location, Rotation, DrawScale and DrawScale3D, and `GetHeight`, which is the bounds of the
    component at `+0x208`;
  - `DoClimbOverCheck`: skips ladders;
  - the world traces' filters (`0x6855F0`, `0x9BA250`, `0xA58810`): for a ladder that collides;
  - **the path search's unit test** (in `0xC26910`) reads `eType` through `Cast<AXComLadder>(link.PathObject)`
    (`0xBD6D40`). For a unit whose `+0x1DC` is 21 or 22 (`eChar_Mechtoid`, `eChar_Mechtoid_Alt`), or whose
    `+0x7A4` is 6 (taken to be the soldier class, 6 = MEC trooper; not checked), a ClimbLadder link is usable only
    when its ladder is of type AirLift. Every other unit goes by its traversal table. So mechtoids can ride an
    invisible lift, as they ride the game's lifts.
- **Nothing reads** the ladder's mesh asset, its collision, `bHidden`, a socket, its Tag or its archetype in the
  climb. A hidden ladder with its collision off and a plain box mesh changes nothing above, as long as its
  component's Bounds give the intended `GetHeight`. LWR's hidden ladders climb (EXP-07), so the bounds are there
  for a hidden actor. `XComTacticalGRI.FindLadder`, which would read the ladder's move points, has no caller.

### What stays unknown

- Whether the climbing pawn's movement (`EnableRMAInteractPhysics`) is stopped by world collision, for example by a
  parapet higher than `StopB` lifts the feet.
- What the unit's `+0x7A4` is (6 for MEC troopers is a guess from the soldier classes' numbering).
- How often the up and down lines disagree on the game's maps (the census can count it).
- The per-track word format of the loops was inferred (answer 2), not read from the engine's decoder.
- The units whose collision height is not 64 run the down line at another height (their Location − 32). Not
  surveyed.
