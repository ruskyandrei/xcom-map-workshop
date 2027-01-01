# The cover audit: directional cover, blocks and breakable groups

Read this towards the end of every map and every prefab, after the last change to anything that gives cover, and
again on the saved state of a project the user has edited by hand (pieces moved with Snap off are where it finds
most). It answers one question: will each thing that looks like cover give the cover a player expects, on every
side? It also covers cover blocks, Blockers and invisible floors, groups that break together, and diagonal cover.

## A shot into a corner

Use `mapmaker tactical pair <key> --from 3 8 0 --to 4 3 0 --both-directions --json`.
Keep the target fixed and change the standing shooter. The best-facing side can be low even with
a high side present. Compare targetFaces, selectedFace, effectiveCover and coverReason.
`standingVisible` means the shooter can stay put. The sight test also checks positions the
target can lean into. Native flank geometry can disagree with the LWR flanker list,
especially up close. Adjacent shots may show Point Blank instead of Flanking in LWR. Ask for a fresh battle on the same build, mission and intact tiles and compare
the actual shot summary. Do not infer cover from a shield or hit chance alone.
If only a lean gives sight, repeat the query with --occupied on its firingTile. A teammate there
can remove the shot even when the squad sees the target. For an elevated check confirm the
height in the shot view. Selecting a different unit can return a test flyer to the ground.

For diagonal cover, read the rotated vector in each target face's `direction`. A diagonal N
faces -X,+Y. Its left lean looks from the tile at +Y. Check the reverse shot too and compare
`standingVisible`, `shooterLean` and `firingTile`. These are predictions for the intact map.

An intent can add `"pairs":[{"from":[3,8,0],"to":[4,3,0],"los":"clear","effectiveCover":"low"}]`.
This uses the package. The existing sight assertions still trace collision. Unknown evidence is skipped.

## Low cover along a roof edge

Test each position behind a long sign or railing against the same exposed target below.
Use `mapmaker tactical pair <key> --from 12 8 3 --to 4 8 0 --both-directions --json`
with the actual tiles. Compare `standingVisible`, `shooterLean` and the first `blocker` across
the row. A soldier at either end can lean around a sign that blocks every shot from the middle.
All four positions can show the same half shield.

If the sign itself blocks a shot that should clear it, try switching off only **Blocks sight**
on that piece in a working copy. Rebuild and repeat the pairs. Check low cover on the return
shot, the movement links along the roof and a target that should stay hidden under the roof.
Keep sight blocking on solid parts that need it. In a battle, check the selected soldier's
Standard Shot against the same target from the middle and an end.

## A low barrier soldiers should vault

Align the visible barrier along the shared edge of two tiles. Keep a legal stop on each side.
An invisible low block inside a barrier can prevent a vault even when both shields look right.
Test the barrier's own walking and cover flags without the extra block on a working copy.
After building, use `mapmaker cover why <key> 3 8 0 --hits --json` on both sides and
`mapmaker tactical route <key> --from 3 8 0 --to 4 8 0 --mobility-tiles 8.0 --basis predicted --json`
across the edge. Substitute the actual tiles and repeat in reverse along the full length.
Look for low cover facing the barrier and one direct ClimbOver step. A path around an end
does not count. Keep the block if the visible mesh alone fails to provide the intended cover.

## Cover inside a raised room

Rebuild older projects before diagnosing missing interior cover. On a flat, intact
made floor that holds in battle, Build can use the slab's solid thickness for the
cover check while keeping the walking surface at the drawn height. It preserves
openings. A second road under the room is unnecessary for this case.

Compare opposing faces of the same obstacle. Pick an interior tile and one over
pavement, substituting their indices in `mapmaker cover why <key> 25 20 0 28 20 0 --hits --json`.
Check the floor height and both `stored` and `rule` for the face toward the obstacle.
A saved shield alone cannot prove that a soldier gains cover after the game's tile
rebuild. Ask for a battle check where the two disagree or a player reports a loss.
Breakable and blast-cut floors still use their fragments so a hole can stay open.

## A soldier loses cover on arrival

Even on flat ground, a cover block can give a legal stop a full shield while the prop
beside it crowds the soldier. Compare `floorPoint` and `coverPoint` with
`mapmaker cover why <key> 48 16 0 --hits --json`. Check clearance at the cover point
against the visible prop's collision as well as the block. Turning off **Gives cover**
on the prop can leave physical collision in place. Check rotated copies individually.

In battle, walk the last step from a clear tile and check the soldier's own shield
before changing selection. Watch for the soldier rising as they settle into position.
Compare another copy from the same side. A full shield in the tile data, even in
a tactical save, cannot establish what the soldier received after moving.

When the engine sweep meets the prop before the block, compare their collision
shapes. For a one-tile rock, try aligning its collision with the block and reducing
only its width and depth. Re-centre the collision after turning or sizing a piece
with an offset pivot. Keep the block and the breakable pairing in place. Check
the engine sweep from each side and repeat the four walks. Early contact alone
does not prove a fault, so leave working copies alone.

## Cover on a slope

1. **Check every adjacent tile.** On a fresh build, trace both flanks of each rock and both sides
   of each barricade, including the tile just past each tip. Revisit every tile the audit excluded.
   Run `mapmaker tactical tile <key> 3 8 0 --explain --json` at each position. In `data.result`,
   check `levels`, `status`, `blockers`, `links` and `predictedLinks`. An occupied ramp tile can have
   a floor and walking links. Identify what fills it before treating it as a solid obstruction.
   Distinguish a through step from a legal stop and investigate any missing stop beside visible cover.
   Run `mapmaker cover why <key> 3 8 0 --hits --json` on each candidate level.
   In `data.tiles` read the floor height, flags and the way pointing into the obstacle. The ramp bit
   (`0x4000`) skips the shield even when the hit would give cover. Check `stored` as well as `rule`.
   A taller rock or a forced cover block alone cannot fix that skip.
   Compare `floorPoint` and `coverPoint` in world units. A filled tile can retain a floor sample,
   so check the stop status first. A shield can appear in the move preview
   even when the soldier takes a final step uphill off a small invisible floor and loses cover.
   Check where the cover point falls in XY relative to the footing. Its stored Z can be below the
   visible slope. Try bringing the face slightly nearer the tile centre, then recheck the opposite
   side, both flanks and all approaches. In battle, read the shield after walking to the tile.
   Keep an explicit list of expected faces, including tiles with no stop. A reachable stop with
   a stored shield is an offline prediction. Report any remaining exclusions and what physically
   blocks each one.
2. **Keep the visible slope.** Try an invisible floor under the soldier's feet on the affected tile
   only. Fit each top just above the measured surface at that tile's centre. Leave the intervening
   slopes walkable. For example, if the floor is at 34.5 world units, try a top at 36.5. Use the
   current project and copy from `mapmaker inspect <key>` in a [patch](editing-a-project.md).

<!-- changes -->
```json
{"format": "mapmaker-changes", "version": 1,
 "project": "b3d62c40-96b0-4108-846e-a42dd244be4f",
 "copy": {"sha256": "4f55762b22365320fe97efb22ec755804f365d1e23dc339dbe9a517de5c3abc5", "revision": 7},
 "operation": "slope-footing", "snap": "off",
 "changes": [{"op": "cover", "kind": "floor", "tile": [3, 8], "z": 36.5, "size": [96, 96]}]}
```

3. **Rebuild and compare.** Check the same faces and neighbouring leans. If a full tile interferes
   with a step out, try a 48 by 48 floor centred on the tile. Use `at` in place of `tile` and `z`,
   adding 24 to both world coordinates of the tile's low corner and keeping the measured top.
   If the ramp flag clears but the sweep misses, check for buried collision. Adjust the prop only
   enough to match its visible height, keeping its base seated in the slope.
   When only the sand fills the standing space, a small change to the slope can clear it. Move
   shared corners together to keep the seam closed. Recheck nearby foot heights and diagonal
   steps. Switching off Blocks walking for an entire bank can expose paths beneath it.
4. **Check movement and sight.** Compare stops and return paths from each landing, including the tiles
   just beyond the fix. Recheck the same column one level down. Follow the links on the lower slope
   both ways to rule out a second route beneath the new footing.
   Check [both directions on the slope](#sloping-roofs-and-ramps) and inspect
   from the side for floating feet, visible ledges or a second floor. If the grade is too steep for a
   convincing stance, move the cover to a natural shoulder and repeat the checks.

## Sloping roofs and ramps

Whenever you add or change stairs or a ramp, check sight as well as movement. On a fresh quick
build run `mapmaker tactical ramps <key> --json`. For a ready prefab stage use
`mapmaker tactical ramps --prefab <name> --prefab-space --json` for builder coordinates.
The check follows up to six straight or diagonal steps over a ramp flag, including approaches
and landings. It needs plain walking links both ways. A step can be transit-only, but the two
units must be able to stop. Some stairs mark all their steps occupied but still link both
landings. The scan skips pairs with less than 12 world units of rise or a step dropping more
than 10 units on the way up. If links changed or `unsampled.count` is nonzero,
also try `mapmaker tactical ramps <key> --basis predicted --json` to rebuild movement links.

Read `data.result.checkedPairs`, `counts` and `candidates`. Each candidate runs from the lower
stop to the higher one. Compare `uphill` and `downhill`. A one-way shot can fail even between
adjacent steps. Unknowns need inspection. When ramp tiles or qualifying walks are missing,
the scan cannot establish sight there. A rail or other intentional obstruction can explain
a blocked pair. Inspect the reported blocker and the pieces in the editor before changing them.

Use the actual tiles in a check like
`mapmaker tactical pair <key> --from 57 68 2 --to 58 68 3 --both-directions --json`.
Check the first and last steps, an expected clear line along the flight, and a target that
should stay hidden under the landing. Also pick diagonal and side shots manually, including
from flat ground beside the slope. Those shots can cross the stairs without a straight walking
path. Repeat after editing. Confirm a surprising result in play with the user's permission.

When the sloped piece itself closes an otherwise open view, first make a trial on a copy.
Leave its walking, floor and cover settings alone. Turn off only Blocks sight and fit high
cover blocks inside the solid part of the steps. Keep each dimension at least eight units.
Check the result on the built grid. A shallow block used only for sight may give a short-cover
warning. Compare the stored shields, step-outs, stops and direct movement links before accepting
it. If the same tile edge shields a unit underneath, opening it can also allow shots through the
stairs. Keep that protection unless you can block the unwanted path separately.

When a stepped row of cover blocks takes over sight from a slope, check through the middle
and both ends, straight through the roof, and along the slope. Use the pair command above in
both directions. Compare shots through the roof with the original map. Keep a clear uphill
shot as a control. Change the top of the strip that misses a sight check first. Lifting the
whole row can block sight along the slope and take away a step.

For a mirrored slope, compare each side with its original **and** compare the two sides
with each other. Match the actual floor levels and lean options. Hold the target still
and move the viewer one row in each direction. At a corner the game can cross the
horizontal edge before the vertical one on one side and after it on the other.
Check the tile nearer the wall and an uphill shot before adjusting a strip. Those
shots may use the same edges as the one you want to open.

On a quick build, compare a straight and a diagonal step uphill and downhill with the original.
Check the route cost and first step. A long detour can reach the same tile. Run
`mapmaker check build <key>` and check every ladder in both directions. A long cover block
can cause tiles beyond its ends to be rebuilt. Read the startup warnings too. The spawn
check can run before the battle restores a ladder link.

## The procedure

1. **Build the project as it is saved,** quick: `mapmaker build <key> --quick`. For a prefab, its test build
   (`mapmaker prefab test <prefab>`). The audit reads the built map, never the project's boxes: cover is what the
   game's rule finds between two tiles' middles, with the cover blocks, flags and collision as the Build wrote them.
   It reads only a build of the project as saved now: after a save it answers a conflict until you build again, and
   a baked build is audited on its own (the quick build's audit is not its).
2. **Run `mapmaker check cover <key>`** (`mapmaker check cover --prefab <prefab>` for a prefab's test).
   Read any `cover-scale` warning even when every side passes. It identifies a copy whose
   [uneven scaling](pieces.md) can remove collision in battle. The build can still show a
   blocked tile and shields beside it. Inspect the named meshes, restore the original size
   or scale equally on all axes, then rebuild. Check whether the piece blocks its own tile
   and protects adjacent soldiers in a fresh battle. The four lists cover the following.
   - the game's cover rule over the tiles beside every piece that looks like cover: each piece with a side tile that
     reads none, and the step that stopped it (`no hit`: nothing the cover sweep meets stands between the tiles;
     `location outside the tile`: the face is too far and the hit lies in another tile; `facing`: the piece is
     turned);
   - every cover block against the tile lines: how far its sides lie off them, how far it is turned;
   - every cover block against the breakable piece under it: a block not grouped to break with its piece would
     outlive it (a fault), one grouped and breaking together is right, one over nothing breakable stands free;
   - corner leans: every full shield the build stores along a side, whatever gives it, with no lean down an open
     lane because a corner catches the game's probe (`corner-lean`, an item to review; [below](#corner-leans)).
3. **Read each fault for its cause before moving anything:**
   - *a block or piece off its tiles:* a one-tile block 5 to 11 units off still read cover on all four sides; 14 to
     18 off lost one side; 43 off (across four tiles) lost seven of eight. Move it onto the nearest tile **with every
     member of its group** (the drift or rock it stands for), by the same vector;
   - *a piece with cover switched off in its own map* (`no hit` on every side though it stands on its tiles): read
     its flags and set the copy's as the game's ordinary ones have them (cover and walking on), or copy an ordinary
     one;
   - *a piece that collides with nothing:* even with Gives cover on, the piece itself gives none. For cover,
     [choose a matching actor with collision](pieces.md#what-a-piece-does-in-battle) or fit a low or high
     [cover block](#cover-blocks) to its occupied tiles. Check for an existing block first. Pair the block with a
     breakable prop using Break together so it goes when the prop breaks. A Blocker stops movement only.
   - *a thin piece off a tile line, or a long one ending inside a row:* move it along its length onto the rows;
   - *a piece meant to give no cover* (a thin lamp post, a sign on a pole: `no hit` on its sides, the cover sweep
     passing it): place it with its cover off, `flags={'cover': False}` on `d.piece`, `d.like` or `d.at_tile`. The
     Build writes it to give none (its Gives cover off), and the audit passes it over (`its cover switched off`). A
     lamp post's own settings close the tile under its pole; with a flag set, the compile warns of that
     (`flags-closes-tile`): stand the pole on a tile line or corner, or accept it and say so.

     <!-- api -->
     ```python
     lamp = ctx.sources.name('Lamp')                     # a street lamp, 383 high
     for i in (4, 12, 20):
         ctx.doc.at_tile(lamp, i, 2, flags={'cover': False}, tag='lamp post')
     ```
4. **An assembly is judged as one thing:** a copied car with its doors and glass (copies made by `d.like` or `d.piece`
   of one assembly) is audited by its parts' collision together, labelled by its first part ("... with its 3 other
   part(s)"); a door's assembly is left to the door checks.
5. **Know what the first list leaves out,** and check it elsewhere: a pasted prefab's members (in the prefab's own
   test), doors and windows, made walls and shapes (the compile's notes and the [shape checks](shapes.md)), a UFO's
   hull and its diagonal cover (below), pieces under 40 high, and pieces past the grid. The corner leans read every
   full shield the build stores, made walls and hulls too, and leave out low and diagonal cover. A cover block over a piece the audit
   does not judge (a plain rock family such as `RocksNoWalk96B`, a made shape, scenery that collides with nothing) is
   not in its first list: read the four tiles beside the block with `mapmaker cover why <key> <i> <j> <level>`; each
   must name the block, and a high block must read full cover.
6. **The project check's off-grid list is a hint, not the verdict.** `mapmaker check project <key>` lists every piece
   whose box is off its tiles (91 of 290 pieces on one map: trunks a few units off inside an on-tile block, drifts
   wider than their block), most of which read cover correctly on the build. Use it to find what to look at when the
   build's audit names a kind.
7. **Fix, build again, run again** until the first list is empty or each line left is a thing meant to give no cover
   that can't be flagged so (say which and why: a hollow counter, a glass pane). On a project the user has edited, list the faults with their
   tiles, causes and the fix proposed, and change their pieces only on their word, as a patch
   (`mapmaker patch pair-cover <key> <block> <piece>` groups a block with its piece;
   `mapmaker patch to-grid <key> <piece>` and `mapmaker patch move <key> <piece>=<dx>,<dy>,<dz>` move pieces; see [published-projects.md](published-projects.md)).
8. **Report** how many pieces were judged, what was found and fixed, and what the audit does not cover.

## The game's cover rule

- **Check the first walkable tile beyond each face.** A one-tile-wide obstacle centred on a grid line
  can fill two rows. The side check skips fully occupied positions, so the obstacle can go unreported even
  when the next row has no shield. Use `mapmaker tactical tile <key> 26 29 9 --explain --json` on the
  blocked row and `mapmaker cover why <key> 26 30 9 --hits --json` on the approach, substituting
  the actual tiles. If the face is too far away, check whether a soldier can step closer and get the
  intended shield. When that step is blocked, compare the collision with a correctly aligned copy of the same
  piece. Try centring the narrow dimension in one row. Rebuild and test both ends, both long sides
  and the route past each corner. For shelves against a wall, check the free space behind them first.
- **Check the floor under the soldier first.** A ramp can be a destination but gets no cover. In
  `mapmaker cover why <key> <i> <j> <level>`, check the stored flags for the ramp bit (`0x4000`).
  A directional sweep can hit a face even when the game skips cover on that tile. Follow the
  [slope repair and checks](#cover-on-a-slope) for a hillside, ramp or pitched roof.
- **Check made outcrops one exposed tile edge at a time.** The piece list skips made shapes. Read the
  occupied tiles on the build and check each neighbouring stop facing the rock. If a sloping face misses,
  keep the drawing and fit upright collision faces to the occupied tiles using the shape's `given` solids.
  Keep low edges low and the spaces between rocks open. Compare the stops **reached from the landing**
  before and after with `mapmaker check play <key>`. A tile can stay a destination and lose its only
  approach when a corner blocks the diagonal step. A clear sweep alone is insufficient if the cover
  itself blocks the step. Leave a walkable approach and check the route in both directions.
- **Check the grade along each continuous face.** A row can give cover everywhere yet alternate
  between half and full. Read `mapmaker cover why <key> <i> <j> <level>` on adjacent stops facing
  the same way. For ordinary collision the game checks height again about 96 units above the floor.
  A low collision cap on one tile can give half cover beside a visibly tall rock.
  - Judge the drawn face across a soldier's width. A useful check is to look straight toward the rock
    at standing eye height from the tile centre and 20 units either side. Look only as far as the rock
    in the next tile. These three samples are a placement aid. Verify the result on the build.
  - Where most of that width meets tall stone, carry full cover across the face. Review a lone half
    shield against its neighbours. Keep half cover on a visible shelf or tapered end. Check the other
    sides of the same solid before raising it. A whole high box over a low ledge can block a clear view.
  - Keep the footprint and drawing where they already fit. On an existing made shape use
    [shell-collision](editing-a-project.md#changing-a-made-shapes-collision). After building, compare
    the shield in each direction, the leans at the ends, standing and crouched sight, and the reachable
    stops. Check both the original and each mission variant.
- **Check the lean separately at an exposed corner.** The audit's corner leans find them
  ([below](#corner-leans)); `mapmaker cover why <key> <i> <j> <level>` explains both sides of each way of the
  soldier's tile. Its first line's hexadecimal `cover` value is the stored word. For straight walls, N, S, E and W
  have direction bits 1, 2, 4 and 8. The same bit in the third hexadecimal digit from the right is a left step-out,
  in the fourth a right one. For example, `0000001` gives full cover toward +Y with no lean. `0000101` also gives
  the lean toward +X. A corner can catch the forward check 68 units sideways from the cover point even when the
  next tile's middle is clear. Confirm sight to the intended target in play.
- **A tile reads cover from a face that lies between 28 past the tile line it looks across and 40 short of it.** The
  cover location, 40 back from the face, must fall inside the tile: more than 88 from the tile's middle and there is
  none; nearer than 20 and the tile itself is taken.
- **The cover sweep runs at about 44 to 60 over the floor:** a thin lamp post or a low stand under it is no cover.
- **A soldier diagonal to a piece reads no cover from it.** Test from a tile beside it. Diagonal cover is a separate
  mark (below).
- **The collision is not the drawn box.** `RocksNoWalk96` has its collision hull a tile from its pivot's corner (the
  mesh hangs over: set by the mesh's box it stood half a tile off both ways and gave nothing); a tree's hull is a
  one-tile box round its trunk under a crown 200 across; `TreeStumpA` and the pines have theirs from a corner; a
  bulldozer's is 10 off its mesh's middle. The audit reads collision as the Build does; the project check's boxes
  only hint.
- **The stored tiles of a build are not the game's last word.** The battle works the tiles near changes out again at
  its start. The audit works the rule out afresh against the built pieces; if it disagrees with what was seen in the
  game, check the rule against the piece in its own map first.
- **Sizing changes cover:** a face ending more than 32 and less than 56 into a tile gives no cover beyond it
  (`cover-gap`; see [pieces](pieces.md#sized-and-mirrored-pieces)).

## Corner leans

A soldier can have a full shield at the last tile of a wall and still be unable to lean down the open lane beside
it: the game tests the lean with a probe 68 to the side at eye height, and the end of the wall, or of the wall
joined to it, can catch that probe a few units before it clears, though the next tile's middle is clear. A wall a
few units too long, a joint off the tile line or a ship's corner panel does it.

1. **When:** run `mapmaker check cover <key>` after the last change to geometry (a wall, a hull, a building, a piece
   that gives cover moved or sized), and again after a fetched project changes, on a build of it, before the map is
   handed over. Check every variant (a landed and a crashed ship, each map of a set) and each prefab's test
   (`mapmaker check cover --prefab <prefab>`): one variant's fix is not another's.
2. **Read the fourth list.** Each `corner-lean` item is a standing tile with full cover one way and no lean to one
   side, where the tile beside it is a floor, the lane ahead is open, and the game's rule finds the lean held only
   by the forward probe. `data.leans` has a row for every such side, with the build it read (project, revision,
   projectSha256, packageSha256, buildRun, attempt, mode), the tile, the face, the side, the lean's tile, the stored
   word, what blocks the probe (`blocker`: the built piece and the project's record), where the probe first clears
   (`clearAt`, up to 96: a measurement, never a distance to move anything), the lane's open tiles up to six and how
   many the soldier sees now and with that lean (`seen`, by the game's tile walk over the stored flags in memory),
   its `kind` and `confidence`:
   - `overrun`, high confidence when it opens sight: a square face a few units too long;
   - `turned`: a face at an angle (a diagonal or shaped piece); `wide`: something wider (a container, a rock);
   - a side held by a lateral obstruction, a floor test (missing ground, a floor the build's visiting order
     rejects, a height difference) or a probe still blocked at 96 is counted under the note's "Left out", never
     listed as a corner; `lean-stored-differs` items are sides where the stored tiles and the rule disagree.
     Rebuild older cleared maps so deleted props no longer leave their old cover on floors that remain.
     Run `mapmaker check cover <key>` again and review any remaining differences against the stored tiles.
   The scan reads low and diagonal cover as left out. A unit standing on the lean's tile, destruction, sight range
   and where an enemy really stands are the battle's: the lane count is no promise of a shot.
3. **Explain each with `mapmaker cover why <key> <i> <j> <level>`** (`mapmaker cover why --prefab <prefab> <i> <j>
   <level>` on a prefab's test): it gives both sides of each way, what each lateral line and the probe meet, the
   lean's ground and its height, and the stored bit beside the rule's.
4. **Never fix one on your own.** A corner can be meant (a doorway's frame, a ship's hull, a pillar). Moving a hull,
   shortening a wall, forcing a lean or taking a blocker away needs the user's word. List the items with their
   tiles, their blockers and the fix you would propose, and say which you take to be meant.
5. **A fix the user agrees to** is made on a copy (`mapmaker patch ...` on the fetched project, or the generator on
   a map of your own): bring the joint back the least that clears the probe, keep doors, frames and the adjoining
   walls aligned with it (a wall shortened at one end still meets the wall it joins), then build it and run the
   audit again. Its `cover-changes` note and `data.coverChanges` compare the build's stored cover with the build
   before it: the lean you meant to gain should be the only gain, and any `cover-lost` item (cover lost, high turned
   low, a lean or a floor lost) is a cost to read with `mapmaker cover why` before calling the fix done. A wall moved
   too far from a low prop can turn the prop's tile from full cover to low: the height sweep from that tile no
   longer reaches the wall. Compare movement too (`mapmaker check build <key>`, `mapmaker check play <key>`), look
   at the joins in pictures (`mapmaker shots eye <key>`), and rebuild and rerun until the list holds only what is
   meant.
6. **Report** what was saved, what was built and checked, and what was played, apart: a lean seen restored on a
   quick build is not a lean seen in the game.

## Cover blocks

A cover block is an invisible box that gives low or high cover and fills its tiles; it is how a piece that collides
with nothing, or collides wrongly, is made to give the cover it looks like.

<!-- api -->
```python
d = ctx.doc
drift = d.at_tile('SnowDrift_A', i, j)                  # the drift's box middle on the tile's middle
x, y = d.x(i), d.y(j)                                   # the tile's low corner, in world units
d.cover('low', x, y, z, 96, 96, [-12, 84], on=drift)    # one tile of low cover, breaking with the drift
d.cover('high', x2, y2, z, 2 * 96, 96, [-12, 192])      # a high block over two tiles of scenery that can't break
```

- **Heights are relative to the block's place:** `[-12, 84]` for low cover, `[-12, 192]` for high.
- **Blocks stay on the tile lines,** whole tiles in size; one dragged 7 off its lines was put back.
- **Block only what does not collide, and only the body's own tiles.** Read the piece's collision in its own map
  before blocking it (see [pieces](pieces.md#what-a-piece-does-in-battle)).
- **A snow drift is one tile of cover.** `SnowDrift_A` is wider than a tile (162 by 145 at its own size, 180 by 161
  as the hive's copies stand) and collides with nothing. Stand its box's middle on a tile's middle and give it a low
  block of that one tile, the two a group of their own. Its thin ends reach into the tiles beside it, which is fine;
  keep doors and other cover out of the tile it stands on. Two tiles of low cover per drift was too much.
- **A two-tile rock reads no cover beside its far half,** even on its tiles (`RocksVertPaint96x192`): give it a low
  block of its two tiles, laid along the rock's long side. It can't break, so the block stands free.
- **A copied power core gave no cover on two of its sides:** give it a block where it should give cover.

## Groups that break together

- **A lamp, hologram or sound can switch off with a prop.** Include it directly with the prop
  and check the [light and effect links](light-weather.md#lamps-and-room-lights) in the compile report.
- **A cover block on anything that can be destroyed is grouped with it, Break together ticked.** The block is
  invisible: shoot the piece away and the cover stays where nothing stands. This holds for every breakable piece
  (class `XComDestructibleActor` or `XComCollectible`: drifts, crates, barrels, hedges, fences, furniture). The Build
  then makes the block a hidden prop that goes when its piece is destroyed.
- **The group holds only the block and the piece it is for,** and neither is in any other group: a piece is in one
  group, so a larger group must leave them out. In a generator, give the block's piece in `cover(..., on=...)`: the
  document makes those groups last, so no other id moves.
- **Scenery that cannot break** (a level actor, a static mesh, a made hill) needs no group.
- **A wall alone cannot remove a block.** High and low cover and Blockers can still stop movement after
  a wall disappears. A drawn floor or roof cannot remove them either. Remove the block or include a
  breakable prop directly in the same group beside that wall section. A nested or indestructible prop
  cannot do this. Use `mapmaker patch pair-cover <key> <block> <piece>` for a prop, never a wall.
  Read `mapmaker compile <key> --json` for `group-block-no-parent` and the report's `groups` for
  `blockParents`. A link shows which prop can remove a block. It cannot prove a wall break will
  destroy that prop. Ask the map maker to check movement and cover after breaking the wall in battle.
- **A plant in its planter, a load on its pallet:** group the two to break together too, so no plant floats over a
  broken tub. The Build's log has a `break group` line for each such group.
- **Check:** the cover check's third list (no fault), and the compile report's `groups` (each such group one block
  and its copies).

## Groups

- **A group holds what must move together, nothing more.** Moving or turning one member of a locked group moves them
  all: one group holding every abduction site of a map was turned 34 degrees round one pod when a single pod was
  meant, and pods, bodies and vapour ended in walls and off a roof.
- **Group only what needs it or is one thing.**
  - Needs it: a cover block with the piece it breaks with (Break together).
  - Is one thing: a fog pod with the cracked ground and debris of its impact; a lamp post with its light; a piece
    with the cover block that stands for it; a fallen trunk's lengths; an invisible ladder with what it climbs onto;
    a pasted building (the page's own group).
  - Nothing else: no group for a zone, a cover site, a fence line, a made building with its dressing, a stand of
    trees, scattered clumps, a row of effects or a backdrop. Groups by zone were dissolved by hand one by one in the
    editor. A generator makes no groups by zone, and a patch groups nothing it adds.
- **Check:** list the groups by size and contents (`mapmaker check project <key>`); any group that is not a
  break-together pair, a piece with its block or light, a pod's own or a pasted building has to be explained or
  dissolved.

## Standing on vehicles and decks

- **Compare like cabs from the front and both sides.** A vehicle can have separate cover blocks for
  the body and bonnet. A low block forces half cover even when it reaches above the height check.
  Compare the block's type and height with the collision of a matching cab. Check each adjacent stop
  with `mapmaker cover why <key> <i> <j> <level>` and test standing sight across the bonnet.
- **No cover block on a piece a soldier stands on.** A block's top becomes the tile's floor: a low block laid along a
  flat car put the deck's floor at 84 over the ground and nobody could climb it.
- **The train yard's flat car** (`flatCar`) collides, gives its own low cover and is stepped onto; its walkable deck
  is 64.3 over its pivot. Stand it so the deck is no more than 64 over the ground beside it (the train yard's is 62; a
  car set by its box's bottom stood 66 over and needed lowering). The tanker and the hopper (`tanker`, `carryCar`)
  collide too and need no block; a block over a whole car also covered the couplings, where nothing stands.
- **A cover block's top is a floor no unit can end a move on.** The Build makes every block not a valid destination,
  so its top has the floor bit but not the destination bit: soldiers can't be ordered or grappled onto it, yet it
  takes the tile's floor and is walked across. A block raised to a roof made 22 linked floor tiles and no place to
  stop. To make a top standable, lay an invisible floor (a valid destination) and keep any block under it at least a
  level lower.
- **A locomotive** (`Engine_LOD`) collides with nothing: without a block its tiles are open floor and it gives no
  cover. Give it a high block over its body (twelve tiles by two, ending at the body's ends). Its drawn roof is nearly
  flat (the hood's top 255 over the pivot, the cab's 257); past the cab's front the nose stands lower (195) and then
  the front walkway (96). A soldier stands on the roof only on an invisible floor: ten tiles by two, its top 1 over the
  cab's, stopping a tile short of the cab's front; the high block over the body a level under it (top 259) so it
  never takes the floor's place; the front tile's block at the walkway (top 166). Engine, blocks and floor are one
  locked group, not breaking together; save the assembly as a prefab (see [prefabs](prefabs.md)).
- **Check:** on a quick build, `mapmaker check build <key>` gives the tiles' floor heights and destination flags over
  the piece; compare them with the same piece in its own map.

## Blockers and invisible floors

- **A Blocker fills tiles and gives no cover, and is seen and shot past.** Use one to make a see-through barrier
  stop units: a fence panel copied from outside its map's play area is walked through though its panel says Blocks
  walking. Lay the Blocker along it, as thin as the piece (16) and about 200 high, turned with it.
- **Check:** on a quick build, the walking sweep from each side of the fence must meet the Blocker and the sight
  sweep stay free (`mapmaker check build <key>`). Trust the sweeps over the Build's own tile flags, which can mark a
  bare fence's row taken all the same.
- **An invisible floor is a valid destination:** use it where soldiers should stand on something whose own top is
  not a floor (a vehicle's roof, a deck over nothing).

## Diagonal cover

Use `mapmaker features <key> diagonal --json` to inspect original and saved marks. Author or remove
them with the [diagonal operation](features.md). Check the build before reporting their effect.

- **A cleared map loses a kept ship's diagonal cover.** The Build reworks the tiles round every change and the
  battle's rebuild never gives diagonal cover back; the compiler notes `diagonal-cover-rewritten`. Mark the base's own
  diagonal cover in the project (the Diagonal cover view; each mark on a tile's middle, toward one to four corners,
  low or full) and check every marked tile's cover on a build against the base map's.
- **Compare a ship with the same layout in the game.** The same hull can have different cover across
  maps. `LSmallScout_Rivervalley` has eight full diagonal shields at the pillars. `CSmallScout_DirtRoad`
  has four on the intact corners. `LSmallScout_River` and `CSmallScout_Badlands` have none. Count the
  directions with cover, since a tile can have the diagonal flag alone.
- **Check where the pillars stand.** Turn both the tile offsets from the ship's centre and the directions
  with the ship. Inspect each target with `mapmaker cover why <key> <i> <j> <level> --diagonal`. Check
  the stored direction, height, hit on the pillar and available leans. A mark can give a shield without
  a wall hit. Give each marked tile its own route from the landing in the play intent. That checks
  the way there and back. A room check can miss a lost stop because it only counts destinations that
  still exist. If a mark has no floor, check the space above it for an obstruction. A diagonal mark
  replaces straight cover on the tile, so check the door jambs separately and walk through the door
  both ways.
- **A crashed version drops the marks whose wall it breaks or takes out.**
- **A mark inside the rework area of one of Long War's patch levels gets no cover** in the game (the Diagonal cover
  view shows a warning triangle on it). Move the mark off the area, or move, shrink or switch off that area in the
  Patches view. A cleared map streams no patch levels and is free of it.

## Cover along crossings and in assemblies

- **Check a crossing along its length from both sides.** Shields along a bridge against fire from the channel gave
  nothing against fire from the other bank. A plausible fixture (a valve beside a rail near midspan) with a protected
  stop at each end of it and a free way round helps; count the moves a soldier needs to reach it and go on to the far
  bank (a span split into five and nine left a soldier a tile short; moving the fixture a tile gave six and eight).
- **Check every exposed side of an assembled piece:** a fallen trunk of several lengths, a stall's rear panels,
  doorway, counter and wings. The audit sees a box; test the parts separately where they differ.
