# Objectives, patch levels, damage and diagonal cover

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
so the compiler can check the minimum. The following are fragments for a data recovery.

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
