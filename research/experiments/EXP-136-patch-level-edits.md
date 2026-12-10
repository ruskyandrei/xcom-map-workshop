# EXP-136: a Long War patch level's parts moved and deleted, and its script cut, in the variant's own copy

Date: 10 December 2026. Status: **played** on the LWR v3 lab copy (beta 27), two variants in hidden sessions.
Plan: `private/plans/todo/patch-levels-plan.md`, Part A (the game facts G1 to G6). Findings: F-371 (verified),
F-368 (verified), F-372, T-55, T-56. The offline reads of the same part are F-366, F-367, F-369 and F-370.

## The question

The editor is to let a project edit a patch level Long War streams into a map: move and delete its own parts
(hidden cover blocks, ladders, lights, the areas whose tiles the battle reworks) and switch off single changes of
its script, all in the variant's own copy of the level, the base map's tiles rebuilt where needed. The compiler
does not allow it yet. Before any of it is built: does the game play such a copy as the editor would mean it?

1. Hidden cover blocks moved to open ground: do they give cover there?
2. A block deleted: is it out of the battle, with nothing else broken?
3. A light moved: does it light the new place?
4. A hidden ladder moved one tile: does a soldier climb at the new place?
5. An area moved off a diagonal cover mark, and another sized down past one: do the marks keep their cover (KB-22's
   way round)?
6. A change of the script skipped by a re-pointed link, and one cut where it ends its branch by a link written
   None: does the rest of the script still run, with no crash?

## What was built (offline)

[exp136_project.py](../../tools/editor/examples/exp136_project.py) makes two projects on URB_Bar and builds each
quick (no relight) from the lab copy named on its command line, into `<lab>\scratch\exp136`. It reaches what the
compiler refuses by a subclass of the Build: the patch level's moves and hides are put into the native edit
(`streamMoves`, `streamHides` for `patch_bar`), so the Build's own stages work out the base map's tiles
(`stream_copy.tile_boxes`, `native_copy.stream_tile_edits`) and write `patch_bar_<variant>.upk`
(`stream_copy.make`); the areas and the script's links are written into the copy inside the copy stage, before
the Build compresses and hashes it. A deleted block's own box is added to the tiles to rebuild by the script (the
copy tool gives a hidden actor a box only for a footprint class).

**Variant a (`Patch136a`):**

- **Blocks moved.** The four one-tile hidden cover blocks of the third moving van (`XComLevelActor_31`, `_37`,
  `_38`, `_39`) moved 384 south, from tiles (48..49, 33..34), inside the van's own filled tiles, to (48..49,
  29..30), open ground in no rework area. 60 tiles seeded.
- **Block deleted.** `XComLevelActor_3`, the 2 by 2 block on the dumpster `XComDestructibleActor_62`, out of the
  copy's actor list; the dumpster kept. The other dumpster, `_61`, keeps its block `XComLevelActor_1`.
- **Light moved.** `PointLight_4` from (-1681, 335, 80), by the west ladder, to (-2161, 335, 80), over the street.
- **Ladder moved.** The hidden `XComLadder_15` from (436, 1276, 14) to (532, 1276, 14), one tile east along the
  bar's north wall: foot (34, 33, 0), top (34, 32, 6) on the roof, floor at both. The bar's own `XComLadder_4`
  stays at the old place.
- **Marks and areas.** Three diagonal cover marks: A on (1, 27, 0) inside area 9 (the second van's), which is
  moved 672 south so that A lies in no area; B on (9, 22, 0) inside area 7 (the west ladder's), whose reach is cut
  from 350.4 to 190 (a uniform scale of 0.542264) so that B lies outside it; C on (33, 35, 0) inside area 6, left
  alone, as the control. Written cover flags: A 65544, B 65540, C 82948. The compile's warning that a mark lies in
  a reworked area names all three: it reads the areas as shipped.
- **A change skipped.** The link from the first Get All Actors to the dumpster blocks' change re-pointed to the
  fences' first op (`LinkedOp` and `InputLinkIdx` written in place): the six ops of the dumpster blocks' change
  are reached by nothing; the ladders' and the fences' changes are.

**Variant b (`Patch136b`):** `patch_bar` as shipped but for one link: the output of the last op of the dumpster
blocks' change, which leads into the fences' change, has its `LinkedOp` written None in place. The nine ops of
the fences' change are reached by nothing. Object by object, only that one op differs from `patch_bar`.

Offline, every read-back held: the copies' actor lists, the moved actors' places, the areas' centres and radii,
the marks against every area of every level streamed and against the rebuild volumes the Build added, the ops
reached from the event, and the variants' records (each streams its copy in `patch_bar`'s place).

## The run

`hidden_game.py --game lab3 --map Patch136a` (then `Patch136b`), the default LWR squad, `--saving --no-aliens`,
the console's key after the battle loaded. The lab copy's map pack whose line shares the test slot's display name
was moved aside for the run and put back after (EXP-132's trap). Neither game crashed; no script warning in
either log names a sequence object or the copy.

- **The copies streamed: passed.** Each log streams its `CIN_DropshipIntros_<variant>`, `patch_bar_<variant>` and
  `patch_hide_randomized_objects`; no line streams plain `patch_bar`.
- **1. Moved blocks: passed.** The copy's four blocks read at their new places. A soldier on (48, 28), south of
  them, is in high cover to the north (flags 4097, value 50); one on (47, 29), west of them, in high cover (flags
  2056, value 50); the baked tiles give both tiles no cover at all. A move ordered onto a block's tile (48, 29)
  did not happen. At the old place a soldier south of the van, on (49, 35), is in high cover (flags 8194): the van
  alone gives it, as its baked tiles already did, so the old place shows nothing either way.
- **2. Deleted block: passed.** The block's static mesh component reads not attached (`bAttached` False; the kept
  block's and a moved block's read True). `getall` still lists the actor by name with its old place: the copy
  keeps its export and the console walks every loaded object (T-56). Side by side, the tile north of each
  dumpster gives high cover (value 50 at both; flags 514 at the one whose block is gone, 8194 at the other), and a
  move onto either dumpster's tile is refused: the dumpster's own baked tiles already fill them, so the block
  changes nothing a soldier can see there.
- **3. Moved light: it lights nothing, at either place.** The copy's light reads at (-2161, 335, 80) in a and at
  (-1681, 335, 80) in b: radius 1024, brightness 1, enabled, its actor hidden (as the copy's other two lights
  are). The first pictures differed in fog, cutaway and framing and told nothing. A second take in two short
  sessions, the fog lifted, the same three cameras in both variants (on the old place, the new place and halfway
  between) and nothing else touched: each pair of pictures is the same but for a meld canister's glow and a
  street lamp's flicker (330 to 562 of 921,600 pixels differ by more than 12 grey levels; the mean brightness is
  equal to 0.01). The street at the new place is no brighter in a, the wall and pavement at the old place no
  brighter in b. The light is a plain static point light in a level with no baked lighting (F-372).
- **4. Moved ladder: passed.** In a, a soldier on the new foot (34, 33) ordered to the roof tile above it climbed
  at x 529.5 (read mid-climb); in b, the same order went round and up the bar's own ladder at x 434.5. The bar's
  own ladder climbs with the hidden one gone from beside it (a, from (33, 33): x 433.5). An order to the roof
  tile east of the new top, (35, 32, 6), went by the bar's ladder.
- **5. Marks and areas: passed.** The copy's area 9 reads at (-2492, 196, 16) and area 7 at scale 0.542264. After
  a full round of the soldiers, the one on A is in cover with flags 65544 and the one on B with 65540, value 50
  each, as written; the one on C, inside the area left alone, has no cover (flags 0).
- **6a. A change skipped by a re-pointed link: passed.** The map's two ladders read a scale of (1, 1, 1.001): the
  ladders' change ran. No destroy-actor action exists on any destructible: the dumpster blocks' change did not
  run. All nine metal fence pieces read `bBlockUnitVisibility` False: the fences' change, after the skipped one,
  ran. From (2, 7) a Sectoid on (2, 2), across the south fence, is seen and can be shot (the shot view: 5.0
  tiles, a full chance to hit).
- **6b. A change cut by a None link: passed.** No crash at load. The ladders read 1.001. Two destroy-actor
  actions exist, on the dumpsters `_62` and `_61`, their targets the copy's `XComLevelActor_3` and `_1`: the
  dumpster blocks' change ran up to its last op. All nine fences read `bBlockUnitVisibility` True. From (2, 7)
  the shot view says there is no target and lists the Sectoid as hidden: the fence blocks sight as built.

## What it means

- A patch level's blocks, ladders and areas can be moved, sized and deleted in the copy with the machinery the
  Build has (F-371). A moved block needs its new tiles seeded, which the Build's stream stage already does.
- Moving or sizing an area takes a diagonal mark out of the battle's rework: the way round KB-22 that the
  Patches view will give.
- A change is switched off in place: a link re-pointed where something follows it, `LinkedOp` None where it ends
  its branch (F-368, now played).
- Where a patch's block stands inside tiles its map piece already fills (the vans, the dumpsters on this map),
  deleting or moving it away changes nothing that can be seen: the editor should not promise a difference there.
- A ladder moved one tile is climbed only for the tile at its top; the route to the next roof tile still took
  the bar's own ladder.
- A patch level's lights are not worth editing: this one lights nothing where it stands or where it is put.

## Not shown

- Whether a patch level's light lights a unit beside it (no soldier stood by it in the pictures), and the other
  237 lights of the other levels (the same class, in levels with no baked lighting: told from the files only).
- A block deleted while its change still names it (the change was skipped in the same variant; EXP-132 saw only
  script warnings from the reverse case, a dumpster gone and its block kept).
- A change followed by a fork cut out (links added to an output): `patch_bar` has none.
- Marked editor shots: not made (the worktree had no browser library folder for a test server). The run's
  pictures are in `private/shots/exp136`: the two shot views of 6a and 6b, and the light's pictures of both
  takes.
