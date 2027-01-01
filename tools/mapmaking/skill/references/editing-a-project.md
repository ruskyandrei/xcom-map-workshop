# Editing a project the user already has

A project the user has (fetched from their editor, or published from here) is changed by a change list: a JSON file
that says what to change, which `mapmaker patch apply` makes on the working copy whole or not at all. Use it for any
change the focused `mapmaker patch ...` commands don't make: pieces added, moved, turned, sized, flagged, deleted or
replaced, groups made or ended, cover blocks and blockers added, sized, deleted or paired. Never a generator:
`mapmaker generate` refuses such a map.
The workspace's `examples/depot-gate` is every step below on a user's project, with its change list, the whole diff,
the put's preview, a save of the user's that stops the put, and a put cut short and recovered.

## 1. Inspect

`mapmaker prepare <map>` first when the project's base map is not prepared in this workspace (the map's own pieces
are listed and targeted from its export). Then `mapmaker inspect <key>` lists what the working copy holds, each thing
with its target:

- `added:<id>`: what the project added (a copy, a cover block, a made wall, a light...), by its id;
- `base:<actor>`: one of the base map's own things (a piece, an effect, a sound, a light, a spawn point);
- `group:<id>`, `building:<id>`, `zone:<id>` (a landing zone), `mission:<n>`.

Each comes with its kind, names, place, turn, tile, its box in the world where it is known, the group holding it, the
assembly it is part of, its flags, and whether the project keeps, moves or deletes a base thing. Narrow it with
`mapmaker inspect <key> --kind cover`, `mapmaker inspect <key> --text fence`, `mapmaker inspect <key> --tiles
2,10,5,10` (tiles i0,j0,i1,j1) or `mapmaker inspect <key> --box x0,y0,z0,x1,y1,z1`.

For a warning naming an actor, use `mapmaker inspect <key> --text XComDestructibleActor_70`
with that actor's name. In the editor, use the magnifying glass on the left toolbar or Ctrl+F
to find and frame an actor in the map or prefab. Part of the displayed mesh name works too,
as in `mapmaker inspect <key> --text CarWagon`. After two characters the editor lists matches.
Click a row or press Up or Down to select and frame a match while the list stays open.
Click outside or press Esc to close it.
An exact actor name takes priority in the editor.
A finished Build log links names it recognises to the same selection.

`--text` reads a piece's mesh and archetype too, and a copy's are those of the piece it copies (a copy is named after
its source actor, such as `XComDestructibleActor_1_copy9`, and shows its mesh in its row); a word may drop a plural or
-e ending, so `fence` finds `Urb_PG_FencingD`. A copy of a map not prepared here is matched by its own names alone,
and the answer names the `mapmaker prepare <map>` that lets it match by mesh.

`mapmaker inspect <key> --target <target>` reads one thing whole: the project's record of it (a cover block's kind and
box, a light's values, a piece's flags) and a base thing's record in the map's export, as JSON in the answer (whole in
`data.entries` with `--json`), and why it has no box where it has none (for a copy of a map not prepared here, the
`mapmaker prepare <map>` that gives it). A user's words ("the west fence") find candidates; a change needs the one
target each names. The answer's `data.copy` gives the project's id and the copy's `revision` and `sha256`. It writes
nothing.

## 2. Write the change list

The [paint operation](ground.md#paint-a-ground-patch) appends a stroke to a supported added
piece or resets its paint. Use local XY for an added piece, including the editable New map patch
`added:starter-ground`. Use world XY for the [original LWR starter planes](ground.md#paint-the-original-new-map-ground).
On ramps X measures distance uphill. With `targets`
use the first top's frame. Check the bounds and read a point before and after.
For [floor wear](ground.md#floor-wear) choose the layer that fits the original floor.
For [scripted high ground](ground.md#scripted-high-ground) choose a `chart` from inspection.
Review any change list with `mapmaker patch apply <key> <changes.json> --dry-run --json`
without saving the working copy or consuming the operation name.

`mapmaker patch apply --help` gives the list's form and every operation with its fields, read from the code. The list
is tied to the project (`project`) and to the copy it was written against (`copy`: the sha256 and revision inspect
gave); `operation` names it once and for all. `was` on a change says what its target holds now (as inspect shows it):
found otherwise, the list stops as a conflict. `ref` names what a change makes, so a later change targets it as
`ref:<name>`. Places are game units, turns degrees from +x toward +y.

A gate in place of two fence sections, the cover block that broke with them paired with the gate, and a crate group
moved off the grid by an exact amount:

<!-- changes -->
```json
{"format": "mapmaker-changes", "version": 1,
 "project": "6f2b8c1e-4d7a-4e3b-9c5f-2a1d8e7b6c40",
 "copy": {"sha256": "4f55762b22365320fe97efb22ec755804f365d1e23dc339dbe9a517de5c3abc5", "revision": 7},
 "operation": "west-gate",
 "snap": "off",
 "changes": [
   {"op": "replace", "targets": ["base:XComDestructibleActor_71", "base:XComDestructibleActor_72"],
    "with": [{"ref": "gate", "piece": "FenceGate", "as": "base:XComDestructibleActor_71"}]},
   {"op": "pair-cover", "block": "added:00000000-0000-4000-8000-000000000003", "pieces": ["ref:gate"]},
   {"op": "move", "target": "group:c0000000-0000-4000-8000-000000000001", "by": [10.5, 0, 0],
    "was": {"location": [109.37, 2789.5, -32]}}]}
```

What the editor does is what a change does:

- A piece in a group moves and turns with its group: target the group, or end the group first (`ungroup`).
- A copied assembly (a car's parts), and one of the base map's own, moves, turns and goes whole.
- [Durability](features.md#durability-in-battle) changes one piece's HP in battle.
  Use `{"op":"durability","target":"base:XComDestructibleActor_70","value":45}` or set the value to
  `"indestructible"` or `"default"`. Inspect the target again to check `effectiveDurability`.
- A deleted thing leaves its groups. A cover block that breaks with a piece is not left standing alone when the piece
  goes: delete the block too, pair it with what replaces the piece (`pair-cover`), or say `keepCover` on the delete.
- A new piece is resolved and named as a generator's is (`mapmaker sources resolve <key> <piece>` shows what a name
  gives), and placed by its pivot (`at`), by its box's middle on a tile (`tile`) or where a target stands (`as`).
- Cover blocks are invisible: `cover` adds one as a generator's `d.cover` does (`kind` low, high, block for a blocker
  that stops movement and gives no cover, or floor; its corner, `size` across from it, `heights` about its floor),
  `cover-set` sets one's `size`, `heights`, `kind` or its `box` in the world, and `delete` takes one away. Each is
  held to the compiler's rule for a block. `mapmaker inspect <key> --kind cover` lists them with their kind, size,
  heights and box.
- A light is made from the editor's recipe (`light`, point or spot); `values` sets a light's, an effect's or a sound's
  values, the project's or the map's own (a map light the editor shows as view only is refused with why); `effect`
  copies one of a prepared map's effects or ambient sounds.
- Made pieces use `wall`, `slab`, `ground` (a look from `mapmaker looks wall brick` and the like) and `shell`
  (the shape tools' numbers). Use `made` for the numbers of a wall, slab or ground, `opening` for a wall's
  opening or a floor's hole, and `shell-collision` for a made shape's collision.
- Buildings: `building` adds one from its floor boxes, `floors` sets them (the cutaway's floors), `merge-buildings`
  makes two one. Use [hidesWithFloor](buildings.md#how-the-cutaway-works) in a `flags` change to include a
  copied piece or a base piece that its building left off a floor list.
- `paste` places a prefab of the workspace's library (`mapmaker prefab list`) by the editor's own paste: the page
  pastes it into a disposable copy of the project, and what it made (pieces, links, buildings, the prefab's group) is
  taken in only when every piece was placed.
- What a mission plays on: `spawn` copies one of the map's plain pods or Meld points onto a tile, `volume` adds a
  no-spawn volume over a box and `box` sets one's box; `values` sets a spawn point's values (a pod's commander,
  secondary, use; a Meld point's difficulty, destroyedOnTurn, spawnGroup; a volume's aliens, civilians), held to the
  compiler's own rule. To bring no-spawn volumes from another map, use one `volume` per box and omit `from`.
  Translate both corners of every box by the same amount and set both `spawn.aliens` and `spawn.civilians`
  to the source's effective values. Check the added boxes and switches in the destination project.
  `zone` adds a landing zone and `zone-set` sets its fields (a mission level lands at one zone at
  most); move, rotate (quarter turns) and delete take zones too. `missions` sets the missions the map serves, or adds
  and drops entries. Use `{"op":"intro","kind":"rope"}` for all zones on maps with dropship or fast-rope intros.
  Switch back with `{"op":"intro","kind":"default"}`. Check the compile report's `skyranger.flight`.
- Snap is the list's (`off`, `fine` or `tile`, the editor's settings). Off, every value stays as given; on, a move, a
  turn or a cover block's side is taken in the setting's steps from where it stood, and every value a step changed is
  said. A spawn
  point is kept per tile by the game: it moves by whole tiles (96) and levels (64), and an amount that is not is
  refused with the reason. A building turns by quarter turns only. `sizeBy` is a multiplier, kept exactly.

### A gate in a fence with a blocker behind it

A fence often has one long blocker behind all its sections (an invisible block that stops movement, in no group),
and maybe a low cover block that breaks with some sections. A gate in the middle takes a section's place, and the
gate's tile must be left open. Read the blocker whole first (`mapmaker inspect <key> --target <target>`: its kind,
size, heights and box). Then, in one list: replace the section with the gate (`as` it); pair a cover block that broke
with the section with the gate (`pair-cover`); shorten the blocker to the sections before the gate with `cover-set`
(here by its box, which keeps its floor; `was` holds it to the box inspect gave); and make the rest of it again past the
gate with `cover`, of the same kind, depth and heights. A blocker whose gap is at one end is only shortened.

<!-- changes -->
```json
{"format": "mapmaker-changes", "version": 1,
 "project": "6f2b8c1e-4d7a-4e3b-9c5f-2a1d8e7b6c40",
 "copy": {"sha256": "4f55762b22365320fe97efb22ec755804f365d1e23dc339dbe9a517de5c3abc5", "revision": 8},
 "operation": "gate-in-blocked-fence", "snap": "off",
 "changes": [
   {"op": "replace", "targets": ["base:XComDestructibleActor_71"],
    "with": [{"ref": "gate", "piece": "FenceGate", "as": "base:XComDestructibleActor_71"}]},
   {"op": "pair-cover", "block": "added:00000000-0000-4000-8000-000000000003",
    "pieces": ["ref:gate", "base:XComDestructibleActor_72"]},
   {"op": "cover-set", "target": "added:Blocker_copy5", "box": [-912, 3364, -44, -816, 3376, 64],
    "was": {"box": [-912, 3364, -44, -624, 3376, 64]}},
   {"op": "cover", "ref": "blocker-rest", "kind": "block", "at": [-720, 3364, -32], "size": [96, 12]}]}
```

After it, `mapmaker inspect <key> --kind cover --tiles 3,10,3,10` (the gate's tile) lists no blocker, and a quick
build's `mapmaker check play <key>` walks through the gate.

### Changing a made shape's collision

Read the whole shape with `mapmaker inspect <key> --target <target>`. Copy its
`generated.shell.collision` and edit the solids in the shape's local coordinates. The change replaces
the complete collision record. Keep every solid you still need, including those on other faces.
The drawing, id, groups, flags and placement stay as they were. Check the flags too if cover is off.

For a two-tile shape with a tall face beside a low shelf, the first box here reaches 120 and the
second 76. Each box gives the low and high limits of x, then y, then z. Use the actual dimensions,
target and copy from the project. Build and run the [directional cover checks](cover-audit.md).

<!-- changes -->
```json
{"format": "mapmaker-changes", "version": 1,
 "project": "6f2b8c1e-4d7a-4e3b-9c5f-2a1d8e7b6c40",
 "copy": {"sha256": "4f55762b22365320fe97efb22ec755804f365d1e23dc339dbe9a517de5c3abc5", "revision": 7},
 "operation": "fit-rock-face", "snap": "off",
 "changes": [{"op": "shell-collision", "target": "added:00000000-0000-4000-8000-000000000005",
              "collision": {"mode": "given", "solids": [
                {"box": [0, 96, 0, 96, -8, 120]}, {"box": [96, 192, 0, 96, -8, 76]}]}}]}
```

## 3. Apply

`mapmaker patch apply <key> <changes.json>`. Every change is made on one candidate, the candidate is checked (each
change's rules, the server's, and the editor's compiler where the map's export and the game are at hand: an error or a
record the Build would leave out that the change brings stops it), and it is saved in the workspace with the copy's
own revision. Any refusal names the change (`changes[2]`) and keeps nothing. The answer lists what each change did,
each value a snap step changed, the whole diff (`data.diff`), the refs made, and the run that keeps the copy before,
the list, the saved file and the diff.

Giving the same list again is safe: one applied already answers what it did and changes nothing; one cut short is
finished, or applied once if its save was never made, so a move by an amount is never made twice. The same operation
name with other contents is a conflict: give a new list a new name. A copy saved since the list was written is a
conflict too: inspect again and write the list against the copy as it is.

## 4. Review

- `mapmaker review <key>` compiles the baseline fetched from the user's editor and the copy, and says each error,
  warning and record left out as new with the change, there before (the user's own, often: report them, don't change
  them) or gone.
- `mapmaker diff <key>@baseline <key>` gives the whole difference; it must hold the asked changes and what they need
  (a deletion's group links, a new piece's serial) and nothing else.
- Review automatically keeps matching before and after pictures with a numbered overview and a closer view.
  The comparison also marks cover (C), soldier movement (M) or both (*) when both exact saves have play evidence.
  Run the play check before editing the fetched copy and after rebuilding the edited one for that comparison.
  Read comparison.json for all positions and changed tiles. A missing comparison is never proof the routes stayed
  the same. Compare two variants with `mapmaker review crash --against landed`. Use --no-pictures for data alone.
  After an upgrade, pictures can still use the original baseline. The page opens a disposable
  copy of each readable snapshot. Keep the baseline intact for the next comparison and put.
- Look: `mapmaker shots top <key>` and the shots of the places changed.
- `mapmaker build <key> --quick`, then the checks the change touches: `mapmaker check build <key>`,
  `mapmaker check cover <key>` and `mapmaker check play <key>`. The baked build (`mapmaker build <key>`) for the light.
- Tell the user what would be sent and what they still need to see in the game.

## 5. Return

`mapmaker put <key> --editor` shows what would be sent, and `mapmaker put <key> --editor --proposal <reference> --apply` sends it on the
user's word ([published-projects.md](published-projects.md)). If the user saved in between it stops: fetch again by
the key (`mapmaker fetch --from-key <key> --editor`: the baseline becomes their save, and the working copy, which holds
the change, is kept), carry their edits onto it (`mapmaker patch carry-edits <key>`), and review and preview again.
After a put the user reloads the project in their editor; a Build is theirs to start.

## Split a blocker

Use one change such as `{"op":"cover-split","target":"added:Blocker_copy5","axis":"x","at":96,"gap":96}`.
Measure from the low corner along the blocker's own axis. The first segment ends at the cut and the
second begins after the optional gap. Both keep the original turn and height. Choose an ungrouped
blocker. Snap applies to the cut and gap. The width and depth of each new block or invisible floor,
and a block's height, must each reach 8 units. Map and prefab generators check these limits too.
Check both segments with `mapmaker inspect <key> --kind cover` before building.

When an exact description such as chain-link finds nothing, try a broader mesh term with
`mapmaker inspect <key> --text fence`. Check each result before choosing its target.

Use `mapmaker inspect <key> --kind mission` to list mission entries and the prepared levels' own
targets. Check that the mission uses the selected level. A `stream:<level>:<actor>` drop-in moves
by whole tiles and levels with `move`. Use [EXALT](features.md) for grouped hold areas and extra
wave points. EXALT landing and evacuation groups follow their zone. For a paired Council rescue,
moving the squad start leaves the scripted exit in place. Keep a clear route to it.
