# Objectives, patch levels, durability, damage and diagonal cover

Prepare the project base, then use `mapmaker features <key> --json`. Its copy has the same project,
revision and sha256 as inspect. Use the operation examples below inside one
[change list](editing-a-project.md), replacing the example targets with those actually listed.
`mapmaker patch apply --help` gives the full fields. A generator can call the same operations with
`ctx.doc.feature(op, **fields)` on its own project. The declared tiles are whole and counted from zero.
World coordinates and yaw use the list's Snap setting. Use off for continuous edits.

## Diagonal cover

`mapmaker features <key> diagonal --json` lists the map's marks, the project's marks and removals.
Choose the corners by signs along X and Y. The following mark has half cover toward one corner and
full toward the other. An action of remove clears the tile, including a mark on the map itself.
Restore removes the edit. To move a mark, remove it and set the destination in the same change list.

<!-- api -->
```python
def generate(ctx):
    ctx.doc.feature('diagonal', tile=[12, 14, 0], toward=[[1, 1], [-1, 1]], low=[[1, 1]])
```

Build and run `mapmaker cover why <key> 12 14 0 --diagonal`. Check both corners, the floor and the
door beside it. A patch area can override cover in the game.

## Long War patches

`mapmaker features <key> patches --json` lists the switches, script change IDs and editable actors.
Check each level's `baseMissions` before editing. Its record numbers distinguish missions with the same label.
Compare them with the project's mission choices. A shared level's edits affect every mission that loads it.
The editor remembers the selected level separately for each mission while the map is open.
A whole script can only be switched as a whole. A cleared map can already omit all patches.
Review the compiler's patch notes and the rework area after changing a part.

```json
[
  {"op":"patch-level","level":"patch_bar","enabled":true,"script":false},
  {"op":"patch-part","target":"stream:patch_bar:XComRebuildWorldDataVolume_0","radius":130.25},
  {"op":"patch-part","target":"stream:patch_bar:XComLadder_11","at":[-912,450.5,12.25],"yaw":90}
]
```

Use skip with a list of change IDs to replace individual script exclusions or an empty list to clear
them. A part also accepts an action of delete or restore. Only a rework area has a radius.

## EXALT

Use `mapmaker features <key> exalt --json` for level names, their parts, original transforms, saved edits,
wave sets and array numbers. Set the mission and tick its level on one normal landing zone with
zone or zone-set. Place the operative, both hold volumes for data recovery, the required arrays for
extraction and at least one destination in each wave set. Submit all required placements together
so the compiler can check the minimum.

To start over on one mission, find its level under `data.exalt` with `layout` set to `kept` or
`added`. A null layout means the project does not serve that mission. Start the change list with
`{"op":"exalt-clear","level":"URB_PoliceStation_CNH"}`, substituting the selected level. A generator
can use `ctx.doc.feature('exalt-clear', level=level)`. This clears the hold areas and their groups,
operative starts, radar arrays and reinforcement points on that level, including copies. The landing,
evac, dressing choices and other levels stay. Follow with the required placements in the same list.
The compiler rejects a layout missing required parts. Check `parts[].edit` and `copies` with
`mapmaker features <key> exalt --json` again. Cleared originals on a kept level have `deleted`
set to true. Unplaced donor parts have no edit.

The following are fragments for a data recovery.

```json
[
  {"op":"exalt","target":"stream:URB_PoliceStation_CNH:XComCapturePointVolume_0","tile":[8,21,0],"values":{"turnsToCapture":3}},
  {"op":"exalt","target":"stream:URB_PoliceStation_CNH:XComSpawnPoint_6","tile":[20,16,0]},
  {"op":"exalt-cleanup","mode":"keep"}
]
```

The hold tile is its low corner. Its point and camera follow it. Its default width and depth
come from the original volume and its height is four levels. Size is whole tiles across and
whole levels up. A radar stands on the floor, a spawn point 48 above it. Use floor to name the
actual surface height within the chosen level. A target with reset true restores its whole group.
A cleanup exception uses the full actor path with keep, remove or null to clear the exception.
Inspect the hold and wave warnings and test mission events in a user-controlled battle.

## Durability in battle

Find a destructible prop, door, fracturing piece, made wall or slab with `mapmaker inspect <key>`.
Use `mapmaker inspect <key> --target <target> --json` before and after the edit. In `data.entries`,
`durability` is the chosen setting, `defaultDurability` is the original value and `effectiveDurability`
is the result. A null value means unknown. For a copy or made piece, prepare its donor map with
`mapmaker prepare <map>` if needed. A toughness imported from another package can still lack a known HP value.
Scenery and self-destructing collectibles have no durability setting.

This [change list](editing-a-project.md) sets three pieces. Replace the copy details and targets with
those from inspect.

<!-- changes -->
```json
{"format":"mapmaker-changes","version":1,"operation":"fence-durability",
 "project":"6f2b8c1e-4d7a-4e3b-9c5f-2a1d8e7b6c40",
 "copy":{"sha256":"4f55762b22365320fe97efb22ec755804f365d1e23dc339dbe9a517de5c3abc5","revision":7},
 "changes":[
   {"op":"durability","target":"base:XComDestructibleActor_71","value":45},
   {"op":"durability","target":"added:00000000-0000-4000-8000-000000000004","value":"indestructible"},
   {"op":"durability","target":"base:XComDestructibleActor_72","value":"default"}]}
```

Custom HP is a whole number from 1 to 2147483647. It applies to the whole prop or door, or to
each fragment of a wall, window or slab. One blast may hit a fragment several times. Fragile
fragments and those without toughness start at 1 HP by default. A made slab normally holds.
Custom HP lets it break in battle. Default removes the override and restores any previous battle
break settings. The initial damage and openings stay as authored. Indestructible pieces skip new
Break together links. An existing vehicle link or mission script can still force a change of state.
Review the diff and compile.

When a wall should survive a grenade, check `effectiveDurability` for the actual wall and
ask the user to compare throws at the same spot in fresh battles with the intended perks.
In LWR 3.00.01, one HE grenade hit an 80 HP wall fragment twice for 35 each. It survived
with 10 HP. With Sapper the same throw dealt 70 twice and broke it. The result depends on
the wall and where the grenade lands.

The `add`, `wall` and `slab` changes also take a `durability` field. In a generator, use the same
keyword on `d.piece`, `p.copy`, `wall` or `slab`. For an assembly it applies to the first piece.
Use individual inspect targets or `p.durability(actor, value)` in a prefab for the other parts.
For example, on a map with the named base
piece and a matching slab look, a generator can do the following.

<!-- api -->
```python
def generate(ctx):
    d = ctx.doc
    d.feature('durability', target='base:XComDestructibleActor_71', value='indestructible')
    look = ctx.sources.look('slab', 'Concrete Floor')
    d.slab(look, d.x(4), d.y(6), d.z(3), 384, 192, durability=80)
```

## A crashed version

Use the [variant commands](missions.md#variants-on-a-shared-layout). To break a selected piece on
the crash copy, give its inspect target to damage with state damaged or destroyed, or restore to undo.
For example, `{"op":"damage","target":"base:XComDestructibleActor_71","state":"destroyed"}`.
For a base prop, check `mapmaker inspect <key> --target <target> --json` first. In the entry's
`export.destruction.states`, Break can use a material change or a mesh with a mesh key. A look of
`gone` means the piece disappears. To leave out a standalone prop, use `delete` and check that
target again. Check `assembly` before deleting. The change list deletes the whole assembly.
For a wreck, target the van's cab or the car's body with `damage` instead.
Choose parts from a matching game crash layout. Check every changed hull section and diagonal mark.

## Additional reinforcement points and arrays

Use `mapmaker features <key> exalt --json` to choose a drop-in template and a wave system and set
on that same level. Use the radar template and a listed array number for an extraction array.
The examples below are fragments. Substitute actual targets, waves and tiles.

```json
[
  {"op":"exalt-copy","target":"stream:Depot_EXT:Drop_0","tile":[8,12,0],"stage":{"system":"Waves","set":4}},
  {"op":"exalt-copy","target":"stream:Depot_EXT:Array_0","tile":[6,8,0],"array":3}
]
```

Use `exalt` to place an existing mission target. The new copies appear in the level's `copies`.
A generator can use `ctx.doc.feature('exalt-copy', **fields)`. Check the saved points and compile
before building. Ordinary base drop-ins can move on the tile grid. A base drop-in cannot be copied
as a pod. Only a plain, listed pod with readable values and no links can serve as a pod template.
