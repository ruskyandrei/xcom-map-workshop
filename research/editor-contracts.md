# Editor contracts (E0)

Written 6 November 2026 for slice E0 of the first-editor plan (section 9), alongside the
first implementation of E1 (projects). It fixes what an edit refers to, how a pose is recorded, and the project file
format. The viewer ([project.js](../tools/viewer/web/project.js), [app.js](../tools/viewer/web/app.js)) and the
server ([projects.py](../tools/viewer/projects.py)) implement it. Later slices (the compiler, E3; packaging, E4) read
the same document.

What E0 still lacks is listed at the end.

## 1. Piece identity

A piece is identified by its **source package, level, actor and component**, all as the export records them:

| Field | Export field | Example |
| --- | --- | --- |
| package | `sourcePackage` | `URB_Bar` |
| level | `layer` | `base` (the map itself) or `inherited` (a patch a preview layout streams) |
| actor | `actor`, the full path | `TheWorld.PersistentLevel.XComDestructibleActor_20` |
| component | `component`, the full path | `TheWorld.PersistentLevel.XComDestructibleActor_20.StaticMeshComponent_12` |

- Edits to originals are per **actor**: (package, level, actor). Moving or deleting an actor takes all its components;
  the viewer's selection already works on whole actors.
- Added pieces name their **template** by actor and list the template's components.
- The key is unique and stable:
  - **Unique:** no duplicate (package, level, actor, component) on the Bar (1,078 components in 969 actors) or the
    Temple Ship (1,678 in 1,678).
  - **Stable:** every key of a test project saved on the Bar's version 12 export resolves in its version 10 and 11
    exports, which share the same source SHA-256. Re-exporting therefore loses no edits.
- **Not identity:**
  - **Short names.** `XComLevelActor_44` exists in both the base level and `patch_bar`; EXP-07 found one hider
    removing both.
  - **Export ids** (`2545:8364`): they belong to one export.
  - The viewer's render ids for copies (`added:<uuid>`).
- **The map** is identified by the SHA-256 of its source package. A project records it. A project opened on another
  package with the same name still shows its edits where keys match, but says so: building must be blocked until the
  project is rebound (E4).

## 2. Assemblies (linked pieces)

Actors placed by one prefab instance are one assembly: a car's body, glass and light bar, or a moving van's 14 parts.
So are actors that name each other through `HidingPartner` (export field `partner`).

- **Grouping:** the viewer groups actors with the same `prefab` within one package and level, and actors linked by a
  partner that is present. The grouping runs in one pass ([gizmo.js](../tools/viewer/web/gizmo.js) `linkFinder`).
  Two actors naming the same *missing* partner stay apart.
- **Copies keep their links inside the copy:**
  - a copied part's `prefab` becomes `copy<serial>:<source prefab>`; each set of linked pieces in one paste gets a
    serial of its own (12 November 2026), so two copies of one car pasted together are two assemblies;
  - the copies of an assembly whose pieces share no prefab (a door's leaf and frame, 8 November 2026) share
    `copy<serial>:<the assembly's pivot>`, the leaf's actor name;
  - its `partner` becomes the output name of its partner's copy, made in the same paste, or nothing.
  - So a copied car moves as one car, apart from the original.
- **Pivot:** an assembly's pivot is the actor the user picked. In the piece list it is the largest part (a car's body).
- **The map's assemblies** (8 November 2026, the cars, doors and ladders plan 3.3): the
  compiler's `assemblies()` joins a car's parts, a van's, a door's leaf and its frame, and gives a ladder one of its
  own. The server serves them (`/maps/<id>/families.json`), and the editor moves their pieces together always, with
  Linked pieces on or off, so it never makes an edit the Build refuses as `assembly-split`.

**The user's groups** (6 November 2026) are assemblies the user makes: two or more pieces, originals or added, locked
together in the editor and saved in the project (`groups`, section 4).
- **No unlocking** (11 November 2026). The editor has Group and Ungroup only: every group selects and moves as one,
  the editor writes `locked: true`, and a group saved unlocked before is opened as a group like any other. What the
  next points say of locked and unlocked groups is how it was until then; `locked` stays in the document for older
  files.
- **Lights and buildings are members** (11 November 2026; prefab plan 5.4a). A light is a member as a piece is: an
  original by `{ "package", "level", "actor" }`, an added one by `{ "added": actor }`. One of the project's buildings
  is `{ "building": id }`, its key `building|<id>`, and stands for all of its boxes. In the editor they move, turn,
  copy and go with the group whether drawn or not (outside the Buildings view, where each box is on its own); a
  selection with a building turns by quarter turns about the vertical, and moves as the snap setting says (by whole
  tiles and levels until 29 November 2026, whatever the snap). A copy
  of the group has copies of its lights and a new building with the same floors. A member naming a building that
  is gone is dropped on save. The compiler takes `{building}`, warns of one that is not the project's
  (`group-member`) and passes over buildings in Break together.
- **Groups nest** (11 November 2026; prefab plan 5.4): a member can be another group, `{ "group": id }`. A group is
  a member of one group at most and never inside itself; the compiler notes it otherwise (`group-nesting`, a note
  since 20 November 2026: nothing of nesting reaches the game, so the groups build as they are), and the editor
  carries such a group unapplied. A piece picked selects the outermost locked group it is in; Unlock and
  Ungroup act on that one, so they peel one level; Ctrl+G on pieces and whole groups makes a group that holds the
  groups as members. A group left with fewer than two members ends and its last member takes its place in the group
  it was in (`pruneGroups`). Breaking together is over a group's own pieces: a member that is a group is skipped.
- **Locked:** the group selects and moves as one, whether linked pieces are on or off (`linkFinder` joins a locked
  group's actors always, the map's links only with linked pieces on). **Unlocked:** the group and its options stay,
  and its pieces move one by one. A piece is in one group at most; locking pieces into a new group takes them out of
  their old one, and a group left with fewer than two pieces ends.
- **A deleted member** stays in the group while the editor runs (undo brings it back); a save keeps only the members
  on the map, and drops a group left with fewer than two.
- **Copies:** pasting two or more pieces of a group makes a new group of their copies, with the same lock and options.
- **Options:** `breakTogether`, for the game: the compiler numbers each such group with two or more breakable pieces
  (destructible props and collectibles), and the copier links its copies and the base map's own pieces of it left in
  place (`breakGroups`, `breakOriginals`; tools/patch/README.md). The editor's Build makes a group's copies in the
  map itself and links them there with that same `AffectedChildren`, each member listing every other, the map's own
  pieces left in place included (`native_edit.native_split`, `native_copy.link_children`). A group with a collectible's
  copy stays the copier's whole. In the game a copy that is damaged or destroyed puts
  the rest of its group in the same state. A base-map piece left in place does it through the game's own one-way link,
  `AffectedChildren`. A group whose breakable pieces are all the map's own, left in place, isn't linked yet (the
  compiler warns), unless it holds a cover block, made wall or eligible effect.
- **Switches on destruction.** A map and a prefab use the same `breakTogether` flag. A single
  breakable prop can turn off any number of direct lights, emitters and ambient sounds. The group
  report and the native edit's `breakEffects` list each `{parent, kind, target}` using short actor
  names or copy labels. One owner runs the actions even when several props share damage. A lamp
  marked `breakable` in the light edit becomes a live light. An original static lamp leaves the
  bake. The lamp needs a full bake to remove its old illumination. An inactive or protected member
  is skipped with `group-effect-skipped`. A single prop plus effects needs no damage group number.
- **Switchable shadows.** Quick and full builds trace visibility from the finished level to
  each new switchable lamp, including copied stock lamps. Each mesh with a usable lightmap UV
  layout receives a shadow texture. The lamp still supplies the live colour, range and cone.
  The build stage's `lights.liveShadows` maps each lamp's short name to the receiver count
  and a `withoutUVs` list. Shadow geometry stays fixed through a battle. The editor's live
  preview of local lights omits their shadow textures.
- **Copy scope.** `effectCopyGroups` lists the direct copy labels of each group with props and
  companions. [Staging](../tools/bake/transplant.py) keeps switch source identities while cutting
  references to the donor level. [The writer](../tools/bake/break_links.py) uses those identities,
  the placement group and the transformed source locations to restore existing links even with
  the flag off. Moves preserve the original actors' links. A copy without a matching companion
  drops the reference. The fixture's `nativeCopies.breakEffects` records the decisions.
- **Cover blocks in a group that breaks together** (13 November 2026): a high or low cover block of such a group goes
  when a breakable piece of the group is destroyed, so it leaves no invisible wall where the piece stood. The
  compiler gives the block the group's number (`breakGroup` in the spec's `covers`), and the Build makes it as a
  hidden prop instead of a level actor (`cover_blocks.BREAKING`), listed in each breakable member's
  `AffectedChildren`; the block lists nothing and takes no damage of its own. With a block, one breakable piece is
  enough, and it may be the map's own, left in place (the spec's `breakOriginals` object carries it when the project
  has no copy). An invisible floor in such a group stays (`group-unbreakable`). The piece list's assemblies are the map's own: user groups are not entries there.

## 3. Transforms

- **Space:** game space, as the game stores it. Units are Unreal units, with X and Y horizontal and Z up; a floor tile
  is 96 × 96 and a tile level is 64 high.
  - The viewer draws in three.js's basis (x, z, y) and converts only at the rendering boundary.
  - Its inspector shows game axes and degrees.
- **An actor's pose** is its `location` [X, Y, Z] and `rotation` [pitch, yaw, roll]:
  - The rotation is an Unreal `FRotator` in native units, 65,536 to a turn.
  - It turns the actor as `export_math.transform` and the viewer's `actorMatrix` do: yaw about Z, pitch, then roll.
- **Rotators, not quaternions.** The plan (section 3) suggested quaternions internally; the document stores rotators
  instead:
  - A rotator is what the game stores and what the builder writes.
  - It is unambiguous under that convention.
  - It keeps an untouched rotation bit-exact.
  - The viewer's gizmo works on matrices and converts once.
  - Straight up or down (pitch ±90°), yaw and roll coincide, and the inspector reports the turn as yaw.
- **What is kept:**
  - Scale and component offsets stay the source's. A component follows its actor:
    `render = actorMatrix(new pose) × actorMatrix(source pose)⁻¹ × source render matrix`.
  - A piece sized or mirrored (schema 14, section 19) has its multiplier K between the two:
    `render = actorMatrix(new pose) × K × actorMatrix(source pose)⁻¹ × source render matrix`, K being the
    diagonal of `sizeBy` in the actor's own axes. The pose stays a rotation; K is held beside the matrix, never read
    back from it.
- **Precision:**
  - Locations to 1/10,000 unit.
  - Rotators to 1/1,000 native unit, made whole when within 1/1,000 of a whole number.
  - **A piece that was moved without being turned keeps its source rotator exactly** (for example 70,000 stays
    70,000, not 4,464).
  - The compiler (E3) rounds to the game's integers and must use the same rounding everywhere (plan section 2).
- **One pose per actor.** A pose is never recovered from a mesh: the viewer computes it from the actor's render matrix
  against its own source record, and the document holds only poses.
- **The tile grid** (16 November 2026, private/plans/done/game-grid-plan.md; the export's `tileGrid` since export 26,
  from the map's own record, scene_metadata.game_grid) has two corners, a unit apart on every axis:
  - `origin`, the level volume's box's low corner. The maps' own pieces stand on whole tiles from it, and the editor
    places by it: tile snap, the lines it draws, the turn pivot, the grid rule. Every pose a project or prefab saves
    is on it, as before export 26.
  - `tiles`, the corner the game counts its tiles from (its world data's `WorldBounds`). Which tile a point is in
    counts from it, as the game counts it: a ladder's ends, a mission object's tile, a soldier's spot, the floor under
    a piece being placed. An export older than 26 has no `tiles`: the tools take a unit under `origin`, as on every
    installed map.
  - `dimensions` are the tile data's counts; `source` is `world-data`, or `level-volume` for a map that saves no
    record of its own.
  - The rules for boxes keep `origin`, as they were played: the floor a flat piece gives, the cover block panel's
    tiles, the Build's seeds and rebuild volumes.

## 4. The project document

**Current contract, schema 26.** Read versions 1 through 26 without rewriting the file. Write 26 on an
explicit save. A page that still writes an earlier version gets a conflict and must reload. The older
version notes below describe when each field first appeared.

* An optional base-level script cue in `overrides` uses the existing target, location and rotation fields
  plus `cue: {actorClass, export, sha256}`. The hash identifies the original project source. The actor
  must still be a listed TriggerVolume, XComSquadVisiblePoint or PointInSpace of that export number,
  name and class. The page carries this record unchanged. The compiler rejects other edits in the same
  record, duplicate identities and cleared triggers. The packaging step checks the original turn before
  it translates the actor in place, then reads back the translated bounds and direct Kismet references
  before and after compression. The manifest's `baseCues` holds the intended rows.
  [The command and generator guide](../tools/mapmaking/skill/references/missions.md#base-script-cues)
  describes the inspection and the limits on this record.
* Schema 26 adds optional `starterSurface` on a New map's original ground planes. A New map can also
  store `rain` set to `true` to request the game's runtime weather controller. Leave the field absent to
  keep the original weather. Both builds apply it after lighting. Sound and atmosphere remain separate.
* Schema 25 and prefab schema 13 add optional [surface paint](#25b-ground-paint) beside
  `generated` on a made patch. Older documents cannot contain it. Reset removes that field.
* Schema 24 (prefab schema 12; the asset library plan's stage M2, second half) lets a made wall, floor, roof or
  ground shape (free form) name one of the game's materials by its path on a zone: a wall face's entry in
  `sides.X` (`{base?, surface?, band?}`), `materials.trim` on a wall, `materials.top` and `materials.underside` on a
  slab, `materials.top` on a ground shape, section 25a. A project of schema 23 builds as it did.
  Schema 24 (and prefab schema 12) also grew in place, before their first release (asset library stage B1): a placed
  model's record takes `durability` (section 26.7), read by its shape only; a project or prefab written before it
  reads and builds the same bytes, and no released editor wrote either number.

* Schema 23 (prefab schema 11; the asset library plan's stage L1b) adds a placed model of the user's assets: an
  added piece (a prefab's piece) whose `generated` is `{kind: "model", version: 1, model: {asset, revision},
  scale?}`, section 25. A project of schema 22 builds as it did.

* `durability` on a base piece override, an added piece or a prefab piece (prefab schema 10) is a positive
  signed 32-bit integer for custom HP or `"indestructible"`. Omit it for Default. It belongs to the actor
  alongside any `generated`, `state` or `blasts`. An explicit choice takes precedence over `breaksInBattle`
  and `breaksFurther` without erasing either. [The default](../tools/viewer/piece_durability.py) is per
  destructible prop or door, or per fragment of a fracturing piece. A made wall or slab can split into
  several actors, each with the same setting. The [native edit](../tools/bake/native_durability.py)
  uses `pieceDurability` for originals and `copies[].durability` for copies.
* Omit `mapIdentity` to keep the Variant naming rules. For an independent map use
  `{"mode":"independent","title":"Pier 7","borrowPicture":true,"includeMiniMods":true}`. The title
  and the two true flags are optional. A false flag or a blank title is omitted. Neither flag affects
  assignments of landing zones or authored pictures. MiniMods lines are suggestions in the build notes.
* The family is always the allocated `output.shipAs`. The shared [mission planner](../tools/viewer/map_identity.py)
  checks the exact source records, selection, title and display markers. A structurally valid policy can
  be saved while a mission is being changed. Incompatible missions stop compilation. A build carries the
  policy and the resolved `config.identity` rows, tied to `config.maps` through `config.recordMissions`.
  Use Additional for independent records. Replace is refused before installation or packing.
* Only a New map project carries `blankBase`. Recipes 1 and 2 record `game` (`lwr` or `ew`), `grid`
  (45, 54 or 63 tiles on each horizontal axis and 12 levels), `ground` (`flat`), `mission` (`Abduction`)
  and `inputs` (the two package SHA-256 values keyed by stem). Its canonical JSON determines the source
  name. The SHA-256 in `source` belongs to the generated package. Restoring it checks both the inputs and
  the resulting package before use. Reset keeps the recipe, the starting mission and independent mode.
  Save as retains the recipe and policy and allocates a new output.
* Recipe 2 includes a landing prefab with six soldier starts, a sky and ambient light. The initial
  project names one editable landing. A recipe 1 source keeps its original digest. Its export and Build
  use a temporary copy equipped with the landing. The effective mission uses the first stream slot.
* `skyranger.rope: true` selects the rope cinematic for missions that would use the dropship. Omit it
  for the map default. Keep the authored ship and flight settings in either mode. The compiler emits the
  first landing frame and any LWR branches keyed to distinct evacuation positions. The build places
  the cinematic relative to each frame and keeps separate mission-specific rope streams.

A JSON file, named after the project (`Bar remix.json`, section 5). The server ([projects.py](../tools/viewer/projects.py)) refuses any other `schema` or
`schemaVersion`, with a message naming the version. Schema 2 (16 November 2026; piece flags plan) adds pieces' `flags`;
the page, the server and the compiler read schema 1 and 2, and the page writes 2. The server refuses a **save** of
schema 1: only a page older than the server writes one, and it would drop the flags of a newer document ("Not saved:
This page is older than the editor's server…"). Prefab files are schema 2 the same way, and a prefab imported at 1
is stored as 2.
Schema 3 (17 November 2026; the effects and sounds plan, stage FX3) adds effects' and sounds' records (the rows
`overrides[]` and `added[]` of effects and sounds below): the page, the server and the compiler read 1, 2 and 3, and
the page writes 3; the server refuses a save of 1 or 2 as it did of 1.
Schema 4 (18 November 2026; the editor spawns plan, stage SP8) adds `spawnRules` (below), and the base map's spawn
points' records (stages SP6 and SP7) under the same number: the page, the server and the compiler read 1 to 4, the
page writes 4, and the server refuses a save of 1 to 3.
Schema 5 (22 November 2026) adds `backgroundSound` and `clearKeepsTriggers` (below): the page, the server and the
compiler read 1 to 5, the page writes 5, and the server refuses a save of 1 to 4. A cleared project of schema 1 to 4
has no `clearKeepsTriggers`, so its next Build takes the map's triggers out (F-159).
Schema 6 (23 November 2026) adds `lwrMapInfo` (below): the page, the server and the compiler read 1 to 6, the page
writes 6, and the server refuses a save of 1 to 5.
Schema 7 (23 November 2026) adds `diagonalCover` (below): the page, the server and the compiler read 1 to 7, the page
writes 7, and the server refuses a save of 1 to 6. The Build no longer finds diagonal cover by itself (KB-20), so a
project of schema 1 to 6 with a made wall or a cover block at 45 degrees builds without the corners 0.7.0 found there
until they are marked.
Schema 8 (23 November 2026) adds a building's `cursorFloors` (below, `buildings`): the page, the server and the
compiler read 1 to 8, the page writes 8, and the server refuses a save of 1 to 7. A project of schema 7 builds as it
did.
Schema 9 (24 November 2026; private/plans/done/modular-clear-plan.md) makes `cleared` the parts of the map the project
cleared (below): the page, the server and the compiler read 1 to 9, the page writes 9, and the server refuses a save
of 1 to 8. `cleared: true` of schema 1 to 8 is read as every part, so such a project builds as it did, and the page
saves it in the new form, without `clearKeepsOutside` and `clearKeepsTriggers`.
Schema 10 (27 November 2026; the game-likeness plan, stages C5 and T-S1) adds `atmosphere` and `sun` (below): the page,
the server and the compiler read 1 to 10, the page writes 10, and the server refuses a save of 1 to 9. A project of
schema 9 builds as it did.
Schema 13 (28 November 2026; KNOWN-BUGS.md KB-39) adds `patches` to the parts of `cleared` (below): Long War's patch
levels cleared on their own, from a map whose pieces stay. The page, the server and the compiler read 1 to 13, the
page writes 13, and the server refuses a save of 1 to 12. `cleared: true` of schema 1 to 8 still reads as the first
four parts, so a project of schema 12 builds as it did.
Schema 19 (11 December 2026; the patch levels plan, Part D) adds `patches` (below) and the overrides of a Long War
patch level's parts and rework areas (section 22): the page, the server and the compiler read 1 to 19, the page writes
19, and the server refuses a save of 1 to 18. A project of schema 18 has neither and builds as it did.
Schema 20 (11 December 2026) adds `exaltCleanup`. The page and compiler read schemas 1 through 20.
The page writes 20. An older project with an added EXALT kind opens with Keep dressing, preserving F-343
and F-373. Older projects compiled directly retain their previous handling.
Prefab files are schema 3 since stage FX6a (17 November 2026): a piece with a `kind` is a copy of a map's effect or
ambient sound, `{actor, kind: effect | sound, from: {package, level: base, actor}, location, rotation}` with the
values object of its kind at most (`effect` or `sound`, as an added record of a project has it), a member of the
prefab's groups by its `actor` as any piece is, its map among the `donors`. It has no components, partner, link or
recipe. The server reads prefab schema 1, 2 and 3 and stores 3; an editor before this stage refuses a schema 3 file
by its number ("A newer editor is needed to open it"). Since stage FX6b (17 November 2026) a piece may be a copy of
a map's lens flare, `{actor, kind: flare, from, location, rotation}`, never with a values object; the schema number
stays 3, and an editor of stage FX6a refuses such a file by the piece ("of a kind this editor doesn't know"). The
summary counts `effects`, `sounds` and `flares`.
Prefab files are schema 4 since 20 November 2026 (review finding 6): a copied piece keeps what a project's added
record keeps of it, a piece made from numbers (`generated`: a drawn wall, floor or roof, or ground shape, its own
`blasts` inside it) and a broken copy of a map's fracturing piece (`blasts`, `breaksFurther`), so a selection saved as a
prefab and placed again, and Test in game, make those pieces as the project has them, not as their donors. The page
converts a piece's record one way everywhere (`tools/viewer/web/piece_records.js`: the clipboard, a project, a prefab
saved and placed, the builder). The server reads prefab schema 1 to 4 and stores 4; it checks a made piece's numbers
as data only (its kind, and numbers, words and short texts, bounded), and the compiler checks what they mean.
Prefab schema 5 (23 November 2026; the building cursor floors plan) lets a prefab's building carry `cursorFloors`
(true or false), as a project's does; the server reads 1 to 5 and stores 5, and an editor of before it says such a
prefab is newer.
Only a save is refused at an older number (it comes from a page older than the server). Opening and placing a prefab
read it at any number the server reads, `POST /prefabs/size` and `POST /prefabs/recover-sources` included, and the file
keeps its number until it is saved again; before 24 November 2026 those two refused it as a stale page's save, so a
prefab saved by an earlier editor couldn't be placed until it was saved again in the builder.

**Joined wall caps (20 December 2026).** A free wall may carry `wall.cap` with required `height` and optional
`overhang` (per face), `start` and `end` (length past each end). Each measure is in game units up to 24.
Height is positive and the others default to zero. The cap extends above `z1`, uses the top trim slot,
adds collision, and shares the top fragments of its wall. A split wall carries it on its highest pieces
only. Join cap turns a compatible pair into this single piece. The upper actor is removed. One material
on all of the cap replaces the wall's trim. A separate cap remains independent unless explicitly joined.

On an eligible made masonry wall, the Build writes decoration on the level volume. The manifest's
`wallDebris` lists the built actors and their counts of `brickChunks` and `rubblePiles`.
These count available instances. The game determines which appear at a break.

Since 21 November 2026 a made piece's `generated` may be in the free form: `fracWall` version 5, `fracSlab` version 4,
`ground` version 5, whose numbers carry `free: 1` and say everything in fields: the extents at any size in the piece's
own frame (`x0`..`x1`, `y0`..`y1`, `z0`..`z1`: a wall's ends, faces and bottom and top; a slab's footprint and plate; a
ground shape's footprint and plate or body), a wall's `tall` (`repeat` or `stretch`), openings or holes anywhere
inside, `look` absent (the kind's default), a look id or a donor look with `plain: true` beside it when none was
chosen, a rock's `points`, and a texture `mapping` (`{surfaces: {faces | top | underside | sides: {mode: size | fit |
count, modeV, u, v, turn, flipU, flipV, offsetU, offsetV, world}}}`, `modeV` the mode along v when it differs:
`tools/bake/uv_mapping.py` says what each means). The compiler checks them (`tools/editor/made_edits.py`
`free_valid`) and hands them to the Build as its own free version of the kind (walls 4, slabs and ground 3), less
`plain`, with `mappingOrigin` added where a surface is aligned to the world (`world: true`): `{role: place}`, where
the piece's frame stands in the world, worked out from the record's location and rotation (`made_edits.mapping_origin`;
the page's mesh requests carry the same, `made_mapping.js` `mappingOrigin`, with the cases both read in
`tools/editor/tests/mapping_origin_cases.json`; `tools/bake/uv_mapping.py` `origin_of` reads it): for a wall's faces
`[a0, b0]`, the location along the piece's x (its yaw's rounded step) and its z; for a top or underside, along its x
and along its y; for a ground shape's sides `[x, y, z]`, along its x, along its y and z (a side along x reads x, one
along y reads y); each to a millionth. A three-number place is the Build's for any surface, and the sides take only
that. A record need not carry it, and one it carries is accepted (as `uv_mapping.check_origin` takes it) and not taken:
the Build's is worked out again from the pose. An editor from before refuses these
versions by their number; older versions are read and built as they were, and the page upgrades a piece to the free
form when a size or its texture mapping is edited (`tools/viewer/web/made_free.js`).
Since 4 December 2026 (the made shells plan) a made piece's `generated` may be a made shape: `{kind: "shell",
version: 1, shell: {role, skins, parts, collision, light, tolerance}}` on a copy of a plain piece (an
`XComLevelActor`, `StaticMeshActor` or `XComOpacityFadeLevelActor`, as a ground shape's): its parts (`sweep`, a
profile along a path; `plate`, an outline with holes between two heights) in the record's frame, each skin a slot
(`look: {mesh, material}` naming the material, `map` how its texture lies), `tools/bake/made_shell.py` saying what
every field means. Its numbers are held to the shape's own limits (`made_shell.LIMITS`: 9 deep, 64 parts, 512 points a
line, 16,384 heights a surface, 32,768 values in all; and what its numbers would make, worked out from lengths, radii
and tolerances before anything is made: 2,048 points in a line as drawn (`chords`), 250,000 triangles, 8,000 collision
pieces) by the compiler (`made_edits.shell_valid`, code `shell-limit` with the limit's name) and by the prefab's check
alike (`tools/viewer/prefabs.py` `check_shell`): both ask the one check of a shape's request,
`made_edits.shell_problem` (its version, its limits, a text of at most 400 characters, no blasts, no `cut` of its own,
then `made_shell.check`), so a prefab is refused exactly where the compiler would leave the record out; a prefab's
other made numbers are bounded as before; neither schema changes. A shape whose collision mode is `none` collides with
nothing whatever its role, and its flags are scenery's (`piece_flags.shell_roles`, `shell_collides`). The page asks for its mesh by `POST
/generated/shell.glb` with `{shell}` as the body, and for the materials its skins name that it has none of by `POST
/library/materials.json` with `{package, names}` (the look's `map`, else the open map, and the materials' paths:
`tools/viewer/library.py` `materials`), so a skin is drawn in its own material whether or not a piece of its map is
placed. A made shape doesn't break (`blasts` refused) and is made at
scale 1; its flags are its role's (`piece_flags.MADE_SHELL`: a structure blocks walking, gives cover and blocks
sight and is no floor), the record's own `flags` over them. An editor from before refuses the kind by its name.

Stage S3 (4 December 2026) adds, in version 1: the `turn` part (a profile in (r, z) turned about the part's z axis
between `from` and `to` degrees, its ends `open` or `flat` where it is not turned all the way round); a path point's
`corner: "round"` with its `radius` (an arc tangent to both runs, smooth along it); a sweep's end `{turn: degrees}`
(the profile's half on the right of u = 0 turned outward about the line u = 0, the profile its own mirror). A shape too
large for one mesh (65,535 vertices, or a lightmap over 1,024 texels a side) is made by the compiler as copies
`<actor>_part<k>`, each with `shell.cut: [k, n]` (the k-th of n meshes, from 0): the compiler's own field, refused in
a record (`malformed`, `shape: "cut"`).

Stage S4 (4 December 2026) adds, in version 1: an open sweep path's first or last point may carry `plane: [nx, ny,
nz]`, the normal of a plane through that point (in the record's frame) that the sweep's end is cut by, its flat end
lying in it (an end met to a wall's face at a slant: `tools/shapes/fit.py` `meet`). It is refused (`shape:
"plane"`) on a closed path, on a middle point, with a zero or non-numeric normal, with a turned end, or within 3
degrees of lying along the run. A rounded corner whose arc takes a whole run now ends on that run's point as one
point (before, a run of no length was left there, which folded the sweep).

Stage S5 (4 December 2026) adds, in version 1: the `loft` part (`sections`: two to 128 profiles of one point count,
each `{at, turn, scale, points, crease}` placed in the part's frame, u along the section's own y and v along its z,
the first section's options every section's and a later one's own `arc` alone; `closed`, `sides`, `thickness`,
`liningSkin`, `edgeSkin`, `ends` (`open` or `flat`), `endSkin`, `openings`); a profile's `thickness` (sides 1) with
`liningSkin` and `edgeSkin`, on a sweep's or turn's profile and on a loft; a sweep's, turn's or loft's `openings:
[{s0, s1, t0, t1}]` (s along the surface as its texture runs, t up the profile from its first point), refused where
they overlap, overflow or reach a flat or turned end (`malformed`, `shape: "opening"`); and a skin's `seeThrough`,
`"glass"` (the record's sight off) or `"field"` (its walking, cover, sight and mouse off), the record's own `flags`
over them (`piece_flags.MADE_SHELL.seeThrough`, in the page's contract as `madeShell.seeThrough`). The compiler notes
`shell-see-through` (with `seeThrough`, the kinds) and `shell-openings-solid` (openings whose collision is solid, so
units don't pass them). `tools/bake/made_shell_loft.py`, `made_shell_opening.py` and `made_shell_profile.py` say what
every field means.
Stage S6 (4 December 2026, the ground role) adds, in version 1: the `surface` part (`outline`, `cell` 24 to 48,
`rows`, `columns`, `heights` as one row of rows x columns numbers row by row, `z0`, `edge` [[out, down] ...],
`skin`, `edgeSkin`: `tools/bake/made_shell_surface.py`); any part's `rough` (`{seed, layers: [{grain, depth}],
shading, level: [{outline, z0?, z1?}]}`: `made_shell_rough.py`); a skin's map mode `box` and its `paint` (`{level,
steep, from, to, seed, wobble, grain, edge?: {colour, z, blend}}`: `made_shell_skin.py`); collision mode `land`
(`made_shell_land.py`), which a shape of the ground role takes when its collision names no mode. The compiler notes a
painted skin whose material mixes nothing by painted colour and a ground skin whose material does but has no paint
(`shell-paint`, from the paint catalogue `tools/bake/looks/paint.json`), and a rough ground part with no level area
whose pattern may lift its drawn top off its collision past check P10's 4 units or tilt it past 10 degrees
(`shell-rough-top`). A surface counts toward `heights` (16,384 a surface). A ground shape's mesh bounds take its
collision in (the game's occupancy step passes over a flat, narrow mesh: a top drawn alone over its solid would
leave the tiles under it floors of their own).

```json
{
  "schema": "xcom-map-workshop/project",
  "schemaVersion": 4,
  "id": "5005037f-f7ac-4287-97f6-d1cab95360f9",
  "name": "Bar remix",
  "mode": "edit",
  "revision": 3,
  "created": "2026-11-06T11:24:10Z",
  "savedAt": "2026-11-06T12:02:41Z",
  "source": { "map": "URB_Bar", "package": "URB_Bar.upk",
              "sha256": "a3ae5a73457c3c3f3e490fde9e1ad935f667c4843792fc8d140abc66878e09b5", "exporterVersion": 12 },
  "output": { "shipAs": "BarRemix", "patch": "patch_barremix" },
  "overrides": [
    { "target": { "package": "URB_Bar", "level": "base", "actor": "TheWorld.PersistentLevel.KAsset_6" },
      "location": [-269, 632.9999, 19], "rotation": [0, 5461.333, 0] },
    { "target": { "package": "URB_Bar", "level": "base", "actor": "TheWorld.PersistentLevel.StaticMeshActor_105" },
      "deleted": true },
    { "target": { "package": "URB_Bar", "level": "base", "actor": "TheWorld.PersistentLevel.XComDestructibleActor_470" },
      "flags": { "walking": false } }
  ],
  "added": [
    { "id": "5c2561b9-029a-4dd6-97d1-61e19bfeb31d",
      "actor": "TheWorld.PersistentLevel.XComDestructibleActor_101_copy1",
      "from": { "package": "URB_Bar", "level": "base", "actor": "TheWorld.PersistentLevel.XComDestructibleActor_101" },
      "components": ["TheWorld.PersistentLevel.XComDestructibleActor_101.StaticMeshComponent_139"],
      "location": [-1986.0074, -1140.0933, 181.7296], "rotation": [0, 32768, 0],
      "prefab": "copy1:PrefabInstance_1", "partner": "TheWorld.PersistentLevel.XComFracLevelActor_15_copy1" }
  ],
  "nextSerial": 1,
  "view": { "camera": [0, 0, 0], "target": [0, 0, 0] }
}
```

| Field | Meaning |
| --- | --- |
| `id` | The project's UUID: what the routes, builds and the local state (`.workshop\<id>`) know it by, whatever its file is called. |
| `name` | 1 to 120 characters. |
| `mode` | `edit` only. `blank` is reserved for the later blank-map preset. |
| `revision`, `savedAt`, `created` | Set by the server on each save. |
| `source` | The base map: catalogue id, package file, SHA-256 and the exporter version it was edited on. |
| `output` | The variant's map and edit-patch names. Fixed at the project's first save: the server gives a new project its name as one word, at most 24 characters, numbered when another project, build or package of the game installs has it (`patch_<map in lower case>` for the patch), and refuses a later save that changes them (tools/viewer/outputnames.py, projects.py). Save as under a new name makes a new project with names of its own; replacing a project keeps its own. Projects saved before 16 November 2026 keep theirs (the base map's, the project's and four digits of the id; up to 30 characters). The Build and the installs check them again against everything that holds names, and refuse what another project holds. |
| `overrides` | Originals moved (`location`, `rotation`) or deleted (`deleted: true`), one record per actor, sorted by key. An actor not listed is as exported. Optional `hidesWithFloor: true` (schema 11), alone or with a pose: section 15. Optional `sizeBy` (schema 14), alone or with a pose: section 19. |
| `added` | Added actors, sorted by output name. `id` is the entity's UUID. `actor` is its output name: `<template actor>_copy<serial>`, kept once given. `from` and `components` name the template. Optional `tinted: true` for a tinted spawn's copy (preview layouts only). Optional `hidesWithFloor: true` on a copy of a piece (schema 11): section 15. Optional `sizeBy` on a copy of a piece (schema 14): section 19. An invisible ladder (schema 15) is an added record of its own: section 20. |
| `nextSerial` | The highest copy serial used. A new copy never reuses an output name, even one whose piece was deleted. |
| `view` | The camera at the last save, in the viewer's basis. A convenience only: it never hides or changes pieces. |
| `overrides[].flags`, `added[].flags` | Optional (schema 2, 16 November 2026; piece flags plan): the settings the game reads for a piece, as the user asked for them, only those asked: `walking` (blocks walking), `cover` (gives cover), `sight` (blocks sight), `floor` and `mouse` (the mouse picks it), each strictly `true` or `false`; never empty. An override may be flags alone, with no pose (the piece stays where the map has it), or flags with a pose. A deleted piece's flags are kept for an undo and not built (a note). A cover block, an invisible floor or a light has no flags (refused); a role the piece's class doesn't have is noted and left out. The compiler plans each request against the piece's settings as export 27 has them (`pieceFlags`; [piece_flags.py](../tools/viewer/piece_flags.py)): a flags-only override goes into the spec's `pieceFlags` object, written on the map's own actor by the Build ([native_copy.py](../tools/bake/native_copy.py) `set_roles`); a copy carries its flags to its clone. What each role writes, the prop's pathing gate (opening it writes the roles not asked for so they stay as they were, the companions) and what a role does not decide are in [research/native/piece-flags.md](native/piece-flags.md). |
| `overrides[]` of a Long War level | Optional (schema 19; the patch levels plan, Part D): `{ "target": { "package": "<patch level>", "level": "stream", "actor": ... }, "location", "rotation" }` or `{ target, "deleted": true }` for a piece or ladder of a Long War patch level (the export's `streams[<level>]` of kind `lwr`), and `{ target, "area": { "centre": [x, y, z], "radius": r } }` or `{ target, "deleted": true }` for one of its rework areas (`rebuildSpheres`). Made in the variant's own copy of the level: section 22. |
| `overrides[].target` in a stream | Optional (15 November 2026; mission types plan, Part E): `{ "package": "<stream>", "level": "stream", "actor": ... }` names one of a mission stream's objects (the export's `streams[<stream>].missionObjects`). Its `location` and `rotation` move it in place in the variant's copy of the stream (`<Stream>_<Variant>.upk`), which that mission's records stream instead of the original; the page moves an object with its group, one record per part. `deleted: true` takes it out of the copy, with a warning. A target in a stream that is no mission object is an error. |
| `overrides[].light` | Optional (editor lights, 9 November 2026): a light's changed values, only the keys that differ from the export's: `color` (bytes 0 to 255), `brightness`, `radius`, `falloffExponent`, `innerConeAngle`, `outerConeAngle` (the stored values; the editor shows the effective cones) and `enabled`. A light override can also move, turn or delete the light as a piece's does. See the editor lights plan, sections 3 and 9.4. |
| `added[]` lights | A copied light has `from` and `components` like a piece, and optional `light`. A light made from the editor's recipe has `template: { "kind": "spot", "version": 1 }` and `light` in place of `from` and `components`; its output name is `TheWorld.PersistentLevel.SpotLight_copy<serial>`. |
| `overrides[]` of effects and sounds | Schema 3 (17 November 2026; effects and sounds plan, FX3): an effect's or a sound's actor (the export's `effects`, `sounds`) moved (`location`, `rotation`, the actor's own pose) or deleted (`deleted: true`), as a piece's is. Optional `effect` or `sound`, never both: the effect's or sound's own values, only keys that differ (`effect`: `scale`, `startsOn`, `parameters`, `follow`; `sound`: `radiusMin`, `radiusMax`, `volume`, `pitch`, `startsOn`). `effect.follow`: `"none"` keeps an effect a piece carries where the map has it (or where its own pose puts it) when the piece moves, is copied or deleted, `"auto"` lets it follow (the default, never saved). The other keys are stage FX5's (17 November 2026), built while the `effect-values` and `sound-values` families build (an experiment's build lifts them with `--family`; refused with code `family` otherwise): an effect's `scale` (a multiplier of 1/64 to 64 on the size the map gives it: the Build multiplies the actor's `DrawScale`, its `DrawScale3D` kept), `startsOn` (its component's `bAutoActivate`) and `parameters` (`[{name, value}]`: a number, `[x, y, z]` or a colour `[r, g, b, a]` each 0 to 1, in the type the effect saves that name in, or, for a name it doesn't save, the kind its system's distribution has; a random or untyped entry, a name read as both kinds and a name the system lacks are refused); a sound's `radiusMin`, `radiusMax` (0 to 65,536, inner not beyond outer as the sound then has them), `volume` and `pitch` (`[least, most]`: 0 to 16, 1/16 to 16) and `startsOn` (the actor's `bAutoPlay`), set on its own node, so only where the export's `can.values` (a simple sound's private cue and node). An override may be values alone, with no pose; a deleted one's values are not built. A lens flare and a stream's are view only: the compiler refuses an edit of one. |
| `added[]` effects and sounds | Schema 3: a copy of an effect or a sound has `kind` (`effect`, `sound`; since stage FX6b `flare`, a lens flare's copy, which has no values object and builds where the `flare` family does), `from` (the original's target), `location`, `rotation` and optional `effect` or `sound` values (the same keys as an override's, of its own kind only); no `components`, `template`, `light`, `cover`, `flags`, `prefab`, `partner` or `tinted`. Its output name is `<original actor>_copy<serial>` like a piece's. A copy of an effect a piece carries is its own actor: it follows nothing. Since stage FX4 (17 November 2026) `from` may name another base map's effect or sound (`package` another map, `level` `base`): the library's (section 8). |
| `areaLightBindings` | Optional: the generated area lights' glowing pieces as the project sets them, sorted: `{ "target": <the area light's target>, "owner": { "target": <a base-level piece's target>, "component": <its component> } }`, or `"owner": null` to keep the light where it is. A light not listed follows the export's verified association (`emitterAttachment`). |
| `buildings` | Optional (11 November 2026; prefab plan 5.1, stage B1). Buildings the Build makes from nothing: `{ "id": string, "name": string, "kind": "building" or "ufo", "cursorFloors"?: boolean, "floors": [{ "boxes": [[x0, y0, z0, x1, y1, z1]] }] }`, floor 0 first, the boxes in game units and unturned, at least one box a floor, at most 10 floors (8 until 14 November 2026). Which pieces each floor lists is not saved: the Build works it out from where the pieces stand (tools/bake/buildings.py). The compiler warns of a box outside the tile grid, and of one that overlaps a box of another floor or building (a refusal until 13 November 2026: warn, don't block). The page makes and fits their boxes in the Buildings view (Shift+B); a building it can't read is carried unchanged. Built since EXP-44 passed (11 November 2026). **`cursorFloors`** (23 November 2026, schema 8; the building cursor floors plan): `true` makes the building's floors the cursor's over its boxes, so the mouse wheel stops once a floor there: the Build takes the map's cursor volumes out over its footprint, stands them again round it, and lays one for each floor over each part of it, starting 2 under the bottom of that floor's box there and ending where the next floor starts (the last at its box's top), numbered as the building's floor (tools/bake/made_cursors.py); since 30 November 2026 the Build writes each floor volume of such a building 12 under its box, so the cursor's floor starts inside it (F-281; the lists still go by the boxes). Absent or false: as before. Read on a building made from nothing only; the map's own (`replaces`) bring none. **The map's own buildings** (13 November 2026; map buildings plan, section 2): one the project changed is saved here too, with `replaces`, the map's building volume as a piece's target (`{ "package": "URB_Bar", "level": "base", "actor": "TheWorld.PersistentLevel.XComBuildingVolume_2" }`), and its id made from the actor (`map:PersistentLevel.XComBuildingVolume_2`), the same each time the map is opened, so a group's `{ "building": id }` holds for it with or without a record; each of its floors has `volumes` beside `boxes`, as long and sorted with them: the floor volume (short name) each box came from, `null` for a new box. A deleted one is `{ "id", "replaces", "deleted": true }`, with no floors. A map building with no record is the map's, as exported; the page saves only the ones whose floors, name or kind differ from the export (every box within 0.01 of its volume's), and the deleted ones. Its `name` starts as the actor's short name, its `kind` as `ufo` where the map's has `IsUfo`. A prefab never carries `replaces` or `volumes`: a building saved into one, or copied, is a new one. The buildings of streamed levels, vans' buildings and buildings with a floor that has no floor volume stay fixed (export 21's `van` and floors). |
| `stage` | Optional (11 November 2026; prefab plan 5.11), on any map (13 November 2026: before then the blank map or a cleared project alone): `{ "grid": [tiles across, tiles deep], "ground": false }` or `{ "grid": [tiles across, tiles deep, levels] }`, the tile grid made that large from its own corner and, with the third number, that many levels from its own bottom (1 to 128 tiles, 1 to 30 levels: 18 until 14 November 2026; over 18, the tallest of the game's own maps, the compiler warns `stage-levels-tall`: not played, and the Build gives the grid a cursor storey for each 192 units, ten at 30 levels). A map as it is, the blank map among them, may only grow, across and up (a map other than the blank map grown as it is is warned of: not played; with more levels, the Build adds even cursor storeys over the whole grid above the map's own cursor volumes, and stretches those reaching the old far X or Y side to the new one: shell.py grow_cursors); a cleared project's may also be smaller in any of the three (13 November 2026, Clear map plan, section 6): the corner and the bottom never move. `ground` false lays no ground over the new area (the Build lays the map's ground where it is laid as planes); `lines` and `hideGround` are the blank map's. |
| `cleared` | Optional (13 November 2026; Clear map plan, section 6; parts since 24 November 2026, schema 9: the clear-by-parts plan): the parts of the map the project cleared, `{ "pieces"?: {}, "lights"?: {}, "effects"?: {}, "triggers"?: {}, "patches"?: {} }` (`patches` since schema 13), each `{}` or `{ "keepOutside": true }` (that part's clear kept the scenery outside the play area: the page did not delete what of that part lies wholly outside it, and the Build leaves what of it stands outside it; the play area is the map's level volume and the grid as the project has it together, across: the compiler's `outside_box`, the page's `outsideBox`). For each part the Build's clear_level takes out what the editor never showed (native_copy.py `CLEAR_PARTS`; never an actor of the landing's prefabs): **pieces**, building, floor and cursor volumes, path-blocking, camera-blocking, damage, camera and hide volumes, cover seeds, stains (decals) and the bake's area lights; **lights**, the point and spot lights the editor cannot edit; **effects**, emitters, lens flares and ambient sounds; **triggers**, trigger volumes (touch and water) and sight points, the events of a touch volume switched off (F-159). With the pieces it also puts the grid's cursor volumes and one rebuild volume over the whole grid, lets the grid shrink, lays no ground and streams none of Long War's patch levels (KB-23); without them none of these. **patches** (schema 13; KB-39) takes nothing out of the map: the variant's records stream none of Long War's patch levels (the spec's `dropPatches`, as with the pieces cleared), their hidden cover blocks and ladders, lights, rebuild volumes and load scripts with them, and the map's own pieces stand as the original made them; the compiler notes it (`patches-dropped`, naming the levels) unless the pieces are cleared too, hands the Build's clear_level no part for it, and reads its `keepOutside` as `{}` (a level goes whole). It deletes no piece, light the editor edits, spawn point or landing zone: those a clear takes are `deleted` overrides and the project's `landingZones`, as hand edits make them, so the page shows what the Build leaves. `true` (schema 1 to 8) is the first four parts, `clearKeepsOutside` on each and the triggers left out with `clearKeepsTriggers`. Absent, false or `{}`: nothing cleared. A part the compiler can't read is left out (`cleared-shape`), and the others cleared. |
| `clearKeepsOutside` | Schema 1 to 8 only (13 November 2026, the Clear map window's "Keep the scenery outside the play area"): `true` with `cleared: true` says the clear kept the scenery outside the play area, read as `keepOutside` on every part. Schema 9 says it per part in `cleared`, and the page no longer writes it. |
| `clearKeepsTriggers` | Schema 5 to 8 only (22 November 2026; the Clear map window's "Keep the map's triggers and scripts"): `true` with `cleared: true` says the clear kept the map's triggers, read as every part but `triggers`. Schema 9 leaves the part out of `cleared`, and the page no longer writes it. |
| `backgroundSound` | Optional (22 November 2026; schema 5): the map's background sound, the sound bed its script starts when the level loads (export 39's `backgroundSound`): `{ "cue": <a cue's path> \| null, "volume"?: number }`. `cue` is the map's own or one of the game's beds the editor offers ([background_sounds.json](../tools/viewer/background_sounds.json), 26 rows, each with the base map that plays it); `null` plays none; `volume` (0 to 4) is the sound's VolumeMultiplier. The Build brings a bed of another map from that map (transplant.stage_edit, its cue with its nodes and waves) and points the map's level-loaded `SeqAct_PlaySound` at it (`native_sounds.background`, read back); the manifest's `backgroundSound` says `{ cue, volume?, from? }`. Left out, with the map's own sound kept: another shape (`background-sound-shape`), an export older than 39 (`background-sound-export`), an existing game map that starts no background sound (`background-sound-none`, 9 of the install's 97 base maps), a cue the list doesn't hold (`background-sound-cue`). The map's own cue at its own volume changes nothing (a note). Absent: the map's own. A verified New map starts silent. Choosing a cue adds only a load event and its untargeted sound action, from the starter's pinned Bar package, to its empty main sequence. For a custom volume, the action uses a private copy of the cue with its gain scaled and its original node graph shared (EXP-210). Clearing the setting omits the added script. |
| `landingZones` | Optional (13 November 2026; Clear map plan, section 4): the whole list of landing zones, in order: `{ "id": string, "location": [x, y, z], "direction": "north" \| "east" \| "south" \| "west", "kind": "normal" \| "inside" \| "alternate" \| "noEvac" \| "default", "missionType"?, "councilType"?, "alternate"?: { "location": [x, y, z], "direction" }, "lwr"?: false, "ew"?: true, "other"?: string, "mission"?: [level, ...], "flight"?: "01" ... "08" }`. `location` is an LZArray line's `StartLoc` (the zone's ground is 64 under it; a zone that lands by its line, `spawns.lands_by_line`, is written 0.5 higher, `spawns.line_zone`: F-356), `direction` its `StartDir`, `kind` its `ESpawnLoc` (no line of the install uses the last three), `missionType` and `councilType` the mission it is kept for, as written, `alternate` its `AltSpawnLoc` and `AltSpawnDir`; `lwr` false writes no line for it; `ew` true (13 November 2026, the panel's Plain EW) makes it one of the map's own landings for plain EW; `other` keeps a line's fields the editor does not know, as written. The Build writes every zone with no `lwr: false` as one of the variant's LZArray lines, and the zones marked `ew: true`, in order, as the map's own landings moved in place, one for each landing the map has (the first marked zone is the first landing; marked zones beyond the map's count play under LWR only, a warning). A list with no zone marked goes by order: the first zones that name no mission. The map's landings no zone holds (the last groups) are taken out of the map whole, each with its grounded Skyranger unless a landing kept has the same one: the compiler names their prefab instances in the native edit's `landingZones.takenOut` and notes it (`landing-own-out`; KB-38, F-264), and the page no longer shows them. A list where no zone holds a landing leaves them all where the map has them, warned of (`landing-ew-fewer`). An empty list is no zone at all (a warning). Absent: the base map's lines are copied and its own landings left as they are, as before. A malformed zone is carried in its place, and the Build leaves it out, and a zone whose id an earlier one has; a value that is no list, or whose zones are all left out, builds as an absent list (20 November 2026; a refusal before). `flight` (6 December 2026, schema 18, the Skyranger place plan's stage 2) is the flight the landing intro plays when Long War lands the squad at the zone by its line (absent: the Skyranger's; see `skyranger`); a zone saved before schema 18 with one level's name has none. **The missions that land at a zone** (schema 18, the Skyranger place plan, E1; schema 16's form before it): `"mission": [<level package>, ...]` ticks the mission levels that bring a landing of their own (export 54's `streams[<level>].landings`: ten data recovery and covert extraction levels; an added EXALT kind's donor level, `donors[<kind>]`) as landing at the zone, beside its other marks (its line, Plain EW), on a zone of kind `normal` or `inside` only. Each level's landing is laid out at the zone's offsets: where that puts it elsewhere than its level has it, the Build moves the landing's actors in the level's copy (the native edit's `streamMoves`), and the fast-rope intro's place for the map with it (`levelLandings`). A level is ticked on one zone at most: a later zone's tick for it is left out (`landing-mission`), and so is a tick for a level the variant does not stream or one that brings no landing; the zone stays. A zone saved before schema 18 named one level as a string, with no more than `id`, `location`, `direction`, `kind` and `lwr: false`, and stood for that landing alone: it is read as a zone with that tick, `lwr: false`, no Plain EW mark and a kind a tick can have that lays it out the same (inside for inside, alternate and noEvac, which save no alternate place; normal else: spawns.py `ticked`, web/project.js `tidyLandingZone`), and builds as it did. A list whose zones are all there for missions' landings alone (a tick, `lwr: false`, no Plain EW) builds the map's own landings as an absent list does. The level's evac (its marker, points, emitter and trigger volumes) follows the landing the mission uses: the level's own, else the map's landing the first zone marked Plain EW holds. |
| `skyranger` | Optional (6 December 2026; schema 18; the Skyranger place plan, stage 1): the map's one Skyranger, `{ "location"?: [x, y, z], "yaw"?, "flight"?: "01" ... "08", "shown"?: true }`, every key optional. `location` and `yaw` together are a place set by hand: the grounded Skyranger mesh's pivot and yaw, which the intro's rig takes too. Without them it stands where spawns.py `skyranger_place` reckons it (web/spawns.js `skyrangerPlace`, the shared tools/viewer/tests/skyranger_cases.json): landing 1's grounded Skyranger carried with the zone that holds that landing, else the intro's flight place for group 0 (the export's `intro`, 57), moved as landing 1 is; none where the intro has no case for the map. `flight` is the game's flight the intro plays at every place of the map (tools/viewer/dropship_flights.json; absent: each place keeps its own). `shown: true` keeps it on the map after the landing; absent, it leaves when the squad is out. The compiler (skyranger_edits.py) hands the Build the native edit's `skyranger` lane, `{ "shown", "takenOut": [prefab, ...], "keep"?, "place"?: { "location", "yaw" }, "flight"?, "intro"?: { "location", "yaw", "every" } }`, for every project of a map with a grounded Skyranger: hidden, every grounded Skyranger of the map is taken out (as a landing no zone holds is; those by no landing too, export 58's `skyrangers`: F-354) and relit as gone; kept, landing 1's stays (moved rigidly to the place set by hand, `native_spawns.skyranger_move`) and the others go, the one kept and its dust joining every group's object list in the map's script (`share_skyranger`). `intro` is where the intro's ship lands, the place the editor draws: the dropship intro's copy writes it into every flight place of the map where `every` (set by hand or kept: `--place`), else into the first group's alone after the moves (`--first-place`; the group Long War plays, F-97); it writes the flight behind each (`--flight`), and leaves its end's unload while it is kept (`--keep-ship`); every intro copy's end names the copy (F-344). Stage 2 (the flight lands at the zone Long War lands the squad at): the lane's `chain`, `[{ "zone", "box": [x0, x1, y0, y1, z0, z1], "location", "yaw", "flight"? }]`, lists every zone that lands by its Long War line with an evac (`spawns.lands_by_line`: not `lwr: false`, kind normal, inside or alternate, not kept for an EXALT kind alone, where Long War's mutator does not run): the box round the evac volume Long War's mutator spawns for its line (`spawns.volume_box`: two units across, a quarter of a unit up and down, as three decimals, the line written 0.5 higher than the zone so plain EW's volumes stand off every box), where its flight lands (the Skyranger place for the zone that holds landing 1, with no flight of its own; else `spawns.zone_flight_place`, landing 1's grounded Skyranger, else the intro's group 0 place, carried by the rigid move from landing 1's frame to the zone's, or to the frame at an alternate zone's own place, where its squad stands) and the zone's own `flight`; a zone whose box holds a volume plain EW plays (`spawns.plain_volumes`) or another such zone's volume is left out (`spawns.flight_clashes`; `zone-flight-plain-ew`, `zone-flight-shared`, notes), and the page's panel says so in its place of the Flight row. The intro copy writes a chain in front of the variant's case (`--chain`, `intro_chain.write_chain`): XCOM's Get Extraction Volume, Get Location and Rotation of it, Get Vector Components, six Compare Floats a zone, its Set Location and remote event; no box held falls through to the case (F-356, EXP-131). Kept, the lane's `end` is the Skyranger place, where a Set Location at the intro's end puts the ship that landed at a zone (`--end`). A zone's flight place meeting pieces is a note (`zone-flight-blocked`). Warnings for a kept Skyranger whose box meets pieces or stands over reachable floor tiles (`skyranger-blocked`, `skyranger-tiles`); for a hidden one the same are notes, as is its flight's path through pieces (`skyranger-flight`); the report's `skyranger` says `{ shown, flight, baseFlight, place: { location, yaw, how }, takenOut, keep?, chain?, end? }`. A record of another shape is left out whole (`skyranger-shape`) and the map builds as with none; the page carries it as saved. Absent or null: hidden after the landing, beside zone 1, the map's own flight. A project whose one change is its record builds. |
| `patches` | Optional (11 December 2026; schema 19; the patch levels plan, Part D): Long War's patch levels as the project switches them, `{ "<level>": { "off"?: true, "script"?: false, "skip"?: [change id, ...] } }`, only the levels it changes, each record holding at least one key; `off` (the level's tick in the Patches view) streams none of the level in the variant's records, its parts, script and areas with it, the project's edits of it kept and left out (rule 5). `script` and `skip` (the script off, changes off; Part E) are cut out of the variant's copy of the level by the Build (section 22). Validated by the server (`projects.py valid_patches`, a 422 naming the problem) and the page (`project.js validPatches`) on the shared cases `tools/viewer/tests/project_patches_cases.json`. Absent or null: every level as the map streams it. Clear map's `cleared.patches` is every level off (rule 6): the view's All off and All on write it. Section 22. |
| `exaltCleanup` | Optional since schema 20. `{mode: "game" or "keep", actors?: {<placed actor path>: "keep" or "remove"}}` on the shared map. Absent means game rules. Each choice applies to both EXALT kinds, keyed by the placed name of an original or an addition, even when its Build uses a clone. The donor landing stays separate. The game removes what its level tags (F-328, F-380). The writer pairs the two alien vapour templates with the nearest fog pod within 192 units in 3D, breaking ties by actor path. An emitter's own setting takes priority. Keep protects a tagged actor with `MapWorkshopKept`. Keep dressing protects, with no choice of the actor's own, only what a level removes by a tag the map saves (`FogPod`, `deleteme`, Portent's `EXT_deleteme`); what a level removes by class (the gas station's data recovery level takes the map's own `XComAlienPod_Abduction` pods) it leaves to the game. Wherever the cleanup changes tags, the compile says so in a note (`mission-cleanup`, `{mode, vapour, kept, removed}`): with Game rules, how many alien vapour effects follow their pods (which the game's own map leaves standing) and how to keep them (Keep on the effect, or Keep dressing); with Keep dressing, that the dressing stands; and the project's own choices. It counts as the Build decides (`exalt_choices.choices`) over the fog pods and vapour as the project leaves them (`stream_edits.cleanup_rows`). Remove gives it the common `FogPod` tag. Show removed objects is local to the preview. |
| `missions` | Optional (15 November 2026; mission types plan, Part D): the missions the variant serves, a list of at least one: `{ "record": i }` for the base map's record `i` (the export's `missions` order, its `DefaultMaps.ini` records in file order), or `{ "kind": "Abduction" \| "TerrorSite" \| "Special/Bomb" \| "CaptureAndHold" \| "CovertOpsExtraction" \| "Crash" \| "LandedUFO", "ship"?: "eShip_UFO..." }` for a kind a record alone gives the map (`missions.ADDED_KINDS`: made from the base map's abduction record; `ship` the UFO type, for the two UFO kinds only). The Build writes a record for each (base records in file order, then the added kinds), and nothing else; Play in game plays one of them. Absent: every record of the base map, as before. An entry the Build can't write is left out, and a value that is no list, an empty list or one with no entry it can write builds as an absent list: every record (20 November 2026; an error before). A project whose one change is its list builds: its records are a change of their own. **The EXALT kinds** (schema 16, the EXALT missions plan, Part E): `CaptureAndHold` streams Police Station's data recovery level `URB_PoliceStation_CNH` and `CovertOpsExtraction` Research Outpost's covert extraction level `URB_ResearchOutpost_CovExt`, each a level that brings its own landing (export 54's `donors[<kind>]`: its objects, wave sets and landing); its objects stand where the donor's map has them until moved (`level: "stream"` overrides naming the donor level), its landing is placed by a landing zone that ticks the donor level (`mission`), the minimum's error (`mission-exalt-needs`) saying so while none does, its rebuild volumes are taken out of the variant's copy of the level, and the map's own landings and grounded Skyrangers are tagged in the variant with a tag of the editor's own for each landing (`<group>_MapWorkshopLanding`, its soldier points' tag first so the game numbers the landings as before; a landing the map tags `deleteme` or `EXT_deleteme` keeps that tag: the native edit's `retag`), which the variant's copy of the donor level removes as it loads (the native edit's `streamRemoves`: a Remove Actor for each tag behind the level's own removal of `deleteme`), so the donor's landing is the one that plays there (F-328) and the map's own plays in the variant's other missions (13 December 2026; the tag was `deleteme` before, which a council bomb's, the assaults' and other mission levels remove as they load too: KNOWN-BUGS.md KB-72, F-383). |
| `lwrMapInfo` | Optional (23 November 2026; schema 6): what Long War Rebalance is told of the map, the Map settings window's Long War Rebalance section: `{ "alienDensity"?: "Light" \| "Moderate" \| "Heavy" \| "Swarming", "holdTheLine"?: "No" \| "Yes" }`. LWR 3.00.00 beta 17 reads map info by a map's file name (its `DefaultMaps.ini`, section `[XComMutator.LWRMapInfo]`, and a map pack's lines): `AlienDensity` is the largest abduction the map suits (a larger one is moved to another map), `HoldTheLine` `No` keeps Hold the Line off the map; a key a map has no line for is Unknown (any abduction size, Hold the Line can happen; a pack map that takes a vanilla map's place then uses that map's value). The keys and values are one table on each side ([missions.py](../tools/viewer/missions.py) `MAP_INFO`, [missions.js](../tools/viewer/web/missions.js), pinned by `twin_constants.json`). The compiler reads it into its report's `lwrMapInfo` (the spec is the same without it: nothing in the map changes); the Build writes the variant's lines into the manifest's `config.mapInfo` (`MapInfo=(Map="<variant>", Key="AlienDensity", Value="Moderate")`) and the README; a map pack carries them as `+MapInfo=` lines of its `XComLWRMapPacks.ini` ([pack_lines.py](../tools/upk/pack_lines.py); LWR 3.00.00 beta 18 and later read a pack's folder and its ini), and `pack.json` and the pack's READMEs say them. A campaign install made by the editor writes `DefaultMaps.ini`'s records alone and says in its warnings that the map info is not written. The info alone is work: a project with nothing else builds the map unchanged with it. The page's checkbox writes `No` or leaves `holdTheLine` out; a `Yes` written by hand is kept. Absent, null or empty: no line. A key or value this editor doesn't know is left out whole (`lwr-map-info`); the page carries it as saved. |
| `atmosphere` | Optional (27 November 2026; schema 10; the Map settings window's Fog and colour section): the map's height fog and post-process settings the project changes, `{ "fog"?: {member: value}, "postProcess"?: {member: value} }`, only the members whose value differs from the map's own (the page's atmosphere_rules.js `tidyAtmosphere`), in the export's form (tools/viewer/atmosphere.py): a number, true or false, a colour as four numbers from 0 to 1, a vector as three numbers, an enum member's name. `fog`'s members are XComHeightFogParameters' (bEnabled, FogDensity, FogHeight, FogHeightFalloff, FogMaxOpacity, StartDistance, LightTerminatorAngle, the two colours and their brightnesses), `postProcess`'s PostProcessSettings' (the grade's Scene_Colorize, Scene_Shadows, Scene_MidTones, Scene_HighLights and Scene_Desaturation; the bloom's members; and the rest the struct declares, the LUT, objects and arrays excepted). The page's Game look draws them over the map's own at once; "Take the look of" writes another map's values (/atmospheres.json: tools/viewer/atmospheres.json, made by `atmosphere.py catalogue`). The compiler (atmosphere_edits.py) holds each value to its member's kind (atmosphere_defaults.json `kinds`): one it can't take is left out (`atmosphere-value`), a record of another shape whole (`atmosphere-shape`), and a changed post-process member a volume of the map overrides is warned of (`atmosphere-volume`). It hands the Build `atmosphere`, which writes the map's WorldInfo's `XComHeightFog` and `DefaultPostProcessSettings` again from the members the map saves with these over them, each post-process member with its override flag (tools/bake/native_world.py; F-173). Absent or null: the map's own fog and colour. |
| `sun` | Optional (27 November 2026; schema 10; the game-likeness plan's T-S1, the Map settings window's Sun, moon and sky section): the map's time of day, `{ "time", "heading", "timeOfDay", "light": { "rotation", "color", "brightness" }, "sky"?: { "color", "brightness", "lowerColor", "lowerBrightness" }, "custom"?, "atmosphere"?, "dome"? }`. `time` is the bar's hour (0 to under 24) and `heading` the dial's side in degrees (the side the light stands at its highest, from the game's +X toward its +Y); `timeOfDay` is the game's (`auto`: night while the moon is up by tools/viewer/sun_curve.json's changes, day while the sun is; or `day`, `night`); `light` is the dominant light's rotation (pitch, yaw, roll in the game's units), colour (bytes 0 to 255) and brightness, and `sky` the first sky light's, absent on a map with none. These are the values the project ended with, so a later change of the curve never changes a saved project. `custom` names the values set by hand (`color`, `brightness`, `skyColor`, `skyBrightness`), which the bar leaves as they are; `atmosphere` holds the fog and grade members the time set (`fog.LightInscatteringColor`, `fog.OppositeLightColor`, `postProcess.Scene_Colorize`, `postProcess.Scene_Shadows`, in the form of the project's `atmosphere`), which the project's own `atmosphere` carries while they are not changed by hand. `dome` (stage T-S6, the section's Sky row) is the sky behind the map: `{ "map", "actor" }` names the sky dome of one of the game's maps (the pieces whose mesh is `Skybox.Meshes.SkyDome`; the page offers the curve's `domes`, grouped as day, low sun and night, from T-S0's survey), `"follows": true` beside them when the time of day picks it (the first sky of the group the bar's time is in: night while the moon is up, low sun while the sun is under the curve's `lowSun` degrees, day above), or `{ "follows": true }` alone where the time's pick is a sky the map's own domes show already; absent, the map's own sky. A dome of the map itself is the map's own sky (none). The page saves only a record that differs from the map's own (the page's sun_rules.js `tidySun`). The compiler (light_edits.sun_mark, stage T-S2) checks its shape (sun_curve.py `problem`, the page's validSun on the shared tools/viewer/tests/sun_record_cases.json): one of another shape is left out (`sun-shape`); on a map with no dominant directional light in its base level it is passed over with a warning (`sun-no-light`). Else it hands the Build the native edit's `sun` lane: `{ "actor", "component", "rotation", "color", "brightness", "directionChanged", "sky": { "actor", "component", "color", "brightness", "lowerColor", "lowerBrightness" } or null }`, the lights named by their names in the persistent level (`DominantDirectionalLight_1`, `DominantDirectionalLight_1.DominantDirectionalLightComponent_0`), `rotation` the record's (the map's own where it is within 2 units of it on each of pitch, yaw and roll, the page's rule; `directionChanged` false then), `sky` null where the map has no sky light (warned of: `sun-no-sky`) or the record has none. The Build sets them in place on the map's lights, which keep their names and GUIDs: the DominantDirectionalLight's `Rotation` where the direction changed, its component's `LightColor` and `Brightness`, the SkyLight component's `LightColor`, `Brightness`, `LowerColor` and `LowerBrightness`, each where it differs from the map's (tools/bake/native_lights.py `apply_sun`, read back by `verify_sun`); the dominant light's shadow map of the level and the map's shadow maps stay the old light's, unless a Build with baking finds `directionChanged`: it passes the copy tool `--sun-turned`, which first gives each piece listing the light on its IrrelevantLights that the new direction reaches a shadow map of its own and takes the light off the list (F-198), and the relight traces every shadow map of the light on a piece the level lists again from nothing, and makes the light's map of the level and the lighting samples' marks again for its new direction (relight.py `--sun-turned`, tools/bake/sun_bake.py; the game-likeness plan's T-S4, F-195 to F-198). The report's `sun` (`{ "time", "timeOfDay": "eMissionTime_Day" or "eMissionTime_Night", "directionChanged", "sky" }`, `auto` resolved by sun_curve.py `game_time`, the page's gameTime on the same case file) gives the TimeOfDay the Build writes in each of the variant's records (build.py `config_lines`, through mapsini.py), which Play in game, the campaign install and map packs carry with the records. A quick Build that turns the light adds a warning to its report (`sun-shadows-stale`: the old shadows stay until a Build with baking makes new ones), and a second directional light of the map is warned of (`sun-second-light`: left as it is). The sky (`light_edits.dome_mark`): each of the map's own shown domes is taken out (an exact hide; the Build gives a piece that collides with nothing no rebuild volume, F-201) and a copy of the chosen dome made where it stood, at its rotation, in the chosen dome's own scale, as a piece of another map is copied (the library asked for it as a sky; the Build's transplant stage brings it), named `SkyDome_time<n>` in the report; the report's `sun.dome` says `{ "map", "actor", "replaced", "copies" }`. A dome that can't be had is left out on the record `sun.dome` (`no-library`, `donor-missing`, `sun-dome-shape`, ...) and the map keeps its own sky; a map with no dome of its own (`sun-dome-none`) or a dome of the map itself (`sun-dome-own`) changes nothing (notes). Absent or null: the map's own sun or moon, sky light and time of day. |
| `diagonalCover` | Optional (23 November 2026; schema 7; the Diagonal cover view): the diagonal cover the project marks, `{ "marks": [{ "at": [x, y, z], "toward": [[sx, sy], ...], "low"?: [[sx, sy], ...], "from"?: [x, y, z], "by"?: string }], "removed": [[x, y, z], ...] }`. Each place is a tile's middle in the world, the level's middle in height; the game's tile corner (the export's `tileGrid.tiles`) counts the tiles, so a grid grown by whole tiles leaves it on its tile. A mark gives its tile diagonal cover toward one to four corners, each `[sx, sy]` with 1 or -1 (game axes: the diagonal table's N `[-1, 1]`, S `[1, -1]`, E `[-1, -1]`, W `[1, 1]`), in place of whatever the map has there; `low` names the corners of `toward` that are half cover (the panel's Cover; the game's low bit for each corner), the others full; `from` names the map's marked tile it was (one of the map's marks moved or turned), which loses its own; `by` names the piece a mark follows (a map's mark carried with its moved or copied piece, or with a copy of a piece of another map that gives it at home: saved for the Build, worked out again by the page when the project opens); such a record says `moves: true` when its piece's move takes the map's mark from its home (its `from`), and `gone: true` when its piece is deleted (the home loses its mark, and `at` and `toward` are the home's). `removed` names the map's marked tiles (`tactical.diagonalCover`) the project takes the diagonal cover from. The compiler (diagonal_edits.py) hands the Build `{ marks: [{ at, toward, low? }], removed: [at], pageCarries }`, `pageCarries` for a project of schema 7 or later (the page carried the marks: the Build carries none of its own; an older project's Build still carries the map's marks with copies of their pieces): the Build gives a mark what the game's build gives a seeded tile along the marked corners only, each corner full or half as `low` says (no climb over full cover), a marked corner with no wall cover as marked (its height, no step-outs, no climb), and a removed tile what the game's build gives it without its seed. Absent: the map's own diagonal cover as it is. |
| `spawnRules` | Optional (18 November 2026; schema 4; the editor spawns plan, SP8): `{ "dropIns": "placed" }`, the Spawns flyout's "Scripted drop-ins land where placed". The Build then adds the variant to Long War's drop-in mutator's `ExcludeMaps` list (`DefaultRandomSpawns.ini`, section `[XComLZMutator.XComSpawnAlienMutator]`, after its ExcludeMaps lines, under a comment naming the editor and the project), so every scripted drop-in of every mission of the variant lands at its own point, with none of the mutator's overwatch and reveal; wave systems' drop-ins are never moved by Long War. The manifest's `config.dropInExclusion` says `{ file, section, line }` (and `why` where the build's install can't take it); Play in game and the campaign install plan the line again against the install (ledger keys `playExclusions` and `dropInExclusions`) and take it out only where it stands as written; nothing is written on plain Enemy Within, which plays them where placed already. The rule alone is work: a project with nothing else builds the map unchanged with it. Absent or null: the install's behaviour. Any other value is left out (`spawn-rules`; refused until 20 November 2026): the install's behaviour; the page carries it as saved. |
| `groups` | Optional (6 November 2026; a project without it has none). The user's groups, sorted by `id`: `{ "id": uuid, "locked": true, "breakTogether": false, "members": [...] }`, two or more members, each an original's target `{ "package", "level", "actor" }` (an effect's or a sound's too, since schema 3), an added piece's output name `{ "added": "TheWorld.PersistentLevel.XComDestructibleActor_60_copy9" }` or another group `{ "group": id }`, sorted. See section 2. A group placed from a prefab also has `prefab: { "id", "name", "revision" }` (12 November 2026): a label only, which the Build passes over. Prefab files themselves are described in [tools/viewer/prefabs.py](../tools/viewer/prefabs.py) and the prefab plan, 5.6. |

- A deleted original is only `deleted`. Its pose before deletion is not kept, and restoring it brings it back as
  exported.
- **Records the export lacks are kept.** A record whose target or template is not in the opened export is carried
  unchanged and saved back. The import notes count such records. It is never matched by short name.
- **Malformed records** (wrong shape or non-finite numbers) are carried in the same way, not dropped.
- **Light records** naming a light the opened export lacks, and bindings naming an area light it lacks, are carried the same way.
- **A group** naming a piece the opened export (or the project's own records) lacks is carried whole, unchanged, as is
  a malformed group.

## 5. Storage, saving and recovery

- **Location.** Projects live in the **projects folder**: a setting, by default `Documents\XCOM Map Workshop\projects`.
  Each project is one file, so sharing a project is sending its file (8 November 2026; before, each had a folder named
  by its id):

  | File | Holds |
  | --- | --- |
  | `<name>.json` in the root or a project subfolder | the saved document |
  | `.workshop\<id>\project.prev.json` | the revision before it |
  | `.workshop\<id>\recovery-<owner>.json` | unsaved state of one page session (`owner`: the id the page makes as it loads); removed when that page saves or discards, or when another page restores or discards it |
  | `.workshop\<id>\recovery.json` | the same, kept before drafts had owners (20 November 2026) |

  - **The file name** is the project's name with the characters Windows forbids (`<>:"/\|?*` and control characters)
    replaced by `_`, no leading or trailing dots or spaces, and `_` before a device name (`CON`, `NUL`, `COM1`...).
    When another project's file has that name, ` (2)`, ` (3)`... is added.
  - **A save** writes the file the name gives and removes the one before, so a new name (or only a new case)
    renames the file.
  - **Any file ending `.json`** in the folder is read; the `id` inside it identifies the project. So a file renamed by
    hand, or shared and dropped in, is found. Its next save names it after the project again.
  - **Two files with one id** (a copy made beside it): the one with the highest revision, then the newest `savedAt`,
    then the one named after its project, is the project. The other is listed as a copy and cannot be opened.
  - **Other files** ending `.json` are listed as unreadable. A project of another schema version is found by its id,
    so opening it says which version, and listed with that error. So is a project whose shape the editor can't
    read (`projects.shape_problem`: its name not text, no base map and SHA-256, edits that are not lists of
    records, a revision that is not a whole number), with the reason; opening and building it are refused with
    the same words, and a copy that can be read is the project before one that can't (20 November 2026).
  - **`.workshop`** (hidden on Windows) keeps what stays on this computer, by id, so renaming a file keeps its backup
    and recovery.
- **Saving is atomic:** a temporary file, flushed, then replaced, with the previous revision copied aside first.
- **Each save names the revision it was based on.** A save based on an older revision is refused (409, with the
  current revision); the viewer offers to overwrite it or open the saved one. Two tabs therefore cannot silently
  overwrite each other.
- **Recovery:**
  - The viewer keeps unsaved changes a second after each change, in a draft of its own page session. It never does so
    in the middle of a drag. A draft based on an older revision than the saved one (another tab saved meanwhile) is
    kept too, answered as stale, and the page says so once. A draft write that fails is said in the page.
  - A page deletes only its own draft (on saving, discarding or leaving) and a draft it showed: two tabs never delete
    each other's (review finding 3, 20 November 2026).
  - On opening, it offers back the newest draft ("Restore them", "Discard them"), saying when it was kept, the
    revision it was based on when that is older, and how many more are kept. Restoring makes it this page's own;
    Discard deletes it while it is still the one shown, and offers the next.
  - Undo history is not saved. Opening or restoring starts a fresh history.
- **Routes** (in [viewer.py](../tools/viewer/viewer.py)):

  | Route | Does |
  | --- | --- |
  | `GET /projects.json` | lists projects with relative `path` and `folder` (root is an empty string), all `folders` and `folderWarnings` |
  | `POST /projects/folders` | preview a folder change, or make it with `apply: true`. Use `action: create` with a leaf `name`, `rename` with `folder` and a new leaf `name`, `move` with `moves` of `{id, path, revision, to}`, or `remove` with `folder` and all its moves to the root. A move returns reverse moves with content checks in `undo`. |
  | `POST /projects/output-names` with `folder` | also previews the relative file path. Save as sends `folder` and `expectedPath` with its PUT. Ordinary Save follows the ID. |
  | `POST /projects/map-identity` | A read-only `document` draft with source, output, policy, missions and optional blank recipe. Include both ID and revision for a saved page. A stale binding returns 409. With `provisional: true` an unsaved map can show an example. The result lists old and proposed records, reasons for refusals and the source record digest. |
  | `POST /projects/new-map` | Send a name, optional title and grid, and an explicit `preview` boolean. Preview creates nothing. On creation pass `expectedOutput` from the preview and a fresh project ID. `restore` with a saved ID rebuilds a missing source. Transfers can send a recipe and source with `preview: true` or `prepare: true`. |
  | `GET /projects/<id>/project.json` | opens one |
  | `PUT /projects/<id>/project.json` with `{expectedRevision, document}` | saves |
  | `PUT /projects/<id>/project.json` also takes `owner` | the page session saving: its draft goes |
  | `GET /projects/<id>/recovery.json` | the newest draft (`owner`, `others`), or null |
  | `PUT /projects/<id>/recovery.json` with `{owner, baseRevision, ...}` | keeps that page's draft: `{revision, stale}` |
  | `DELETE /projects/<id>/recovery.json?owner=<id>[&savedAt=<time>]` | that draft alone (a blank owner: the owner-less one), with `savedAt` only while it is still that one: `{dropped}` |
- **Safety of changes.** Changes are accepted only with JSON bodies and only from the viewer's own page: a loopback
  `Host` and a matching `Origin` when the browser sends one. Ids must be UUIDs, and file names come from the
  sanitised project name inside the folder, so no path can leave the projects folder.
- **Settings.** `viewer.py settings` shows and sets the folders: projects, builds, the LWR install, UDK 2011-09 and the
  optional lab copy. `viewer.py doctor` checks each prerequisite:
  - the projects and builds folders are writable;
  - Python 3.10 or later and PowerShell 7 are installed;
  - the LWR install is set, is not the lab copy, and its map packages match the exports' SHA-256. The setting names
    the game folder, or a folder holding game folders (`steamapps\common`). In a folder, the one without
    `XComLab-copy.txt` is taken, preferring Steam's `XCom-Enemy-Unknown`, then `XCom-Enemy-Unknown.LWR`, so it
    follows `switch_install`;
  - UDK has `UDK.com`, the XComGame stubs and a compiled `XComMapEd`.

### Prefab builder documents (12 November 2026, stage W)

`?prefab=new` or `?prefab=<id>` opens the editor on an empty synthetic scene. Its snapping origin stays `[0,0,0]`,
tile size `[96,96,64]`; drawing bounds expand independently. Negative X/Y and temporarily unsupported contents
remain editable. `/families.json` supplies common families and recipes with empty map assemblies and light rules.

Selection and complete builder saves use [prefab_document.js](../tools/viewer/web/prefab_document.js) for
normalization and the same supported-size policy. A builder save reads every live piece/light/box and every kept
unreadable record regardless of selection, visibility or cutaway. Actor, building and group ids, partners,
assembly tags, recipe metadata and donor hashes survive editing; deliberate deletion reconciles references.
Groups in the file carry no stamp provenance. Floor-box-only documents are valid.

Saves record `{key, name}` for a readable source recipe, with an optional `member` key for a member of a linked
assembly. `POST /prefabs/recover-sources {document}` checks the current sources and proposes replacements from
exact catalogue matches. It returns `{document, repaired, unresolved}` and writes no prefab file. Opening or
placing a prefab tries this when a source with a saved recipe can't be read. The builder applies the replacements
as one undoable edit after any pending restore-or-discard choice. Placement uses the replacements in its clip.
Both warn about unresolved pieces. The actor IDs, poses, groups, partners and floor boxes stay with the prefab.
Assemblies require a complete, unambiguous member match. A donor hash changes only when every reference left to
that donor is compatible with the updated hash.

The saved horizontal origin is the footprint's lowest tile corner. One offset applies to all pieces, including
unreadable ones, and every box; it never moves the working scene. Builder z stays zero. A map selection instead
uses the level at or below its lowest physical content. Missing geometry keeps its prior horizontal envelope
in working coordinates, enlarged by new content, never shrunk from visible geometry alone.

When a copied piece and the floor boxes have the same translation and quarter turn from a source building,
the editor and compiler use that source's authored floor entries, including cutdown floors and omissions.
Matching works with existing prefabs and allows the overlapping boxes found in buildings such as the Farm scout.
Independently edited pieces and floor layouts use the spatial membership rule.

The size a map can hold is **256 by 256 tiles (96 units each; 128 before 16 November 2026), z −192 through 2,112**,
with **0.5 unit** boundary tolerance (prefab plan 5.6b; 30 levels since 14 November 2026, 18 before). Height 0 is the builder's drawn grid; the
tile grid is 0 to 1,920 (30 levels of 64; the game's own maps go to 18, and over 1,152 `measure` says `tall`: not
played), and anything may stick out 192 units under or over it, where it has no tiles. A selection is saved with
its map's grid bottom at 0. `measure` also lists what reaches out of the grid (`outside`).
**The limits warn and refuse nothing** (14 November 2026): a prefab over them is saved and placed, `measure` gives
`warnings` (its `errors` is always empty and `supported` always true, kept for older callers), the builder's size
line and the prefab's card say so, and a prefab placed where it reaches out of the map's grid gets a banner.
The test stage is as tall as the prefab needs, from 18 levels to 30 (`prefab_stage.stage_levels`), and warns of a
piece of a grid family or a cover block whose pivot is outside the stage's grid.
Bounds include transformed mesh vertices, cover recipe boxes, building boxes and light positions, excluding light
influence radii and editor markers. [prefab_bounds.py](../tools/viewer/prefab_bounds.py) resolves the library's
geometry on supported saves and `POST /prefabs/size {document}`. Declared size cannot authorize a larger resolved
object. Missing sources are unknown; unreadable records can be preserved with size unverified. Placement compares
the prefab with the destination grid and warns.

**Fields this editor doesn't know** (14 November 2026): a prefab file may carry a field of a newer editor in the
document, a piece, a group, a building, a floor or a map entry when its value is small (a number, true or false,
null, a string of up to 200 characters, or a list of up to 16 such values; at most 8 in one record, the name a
plain word). It is kept through a save, `validate` gives the names, and the prefab's card says "Newer fields".
Anything larger or nested is refused, and so is any unknown field in a source (`from`), a `template`, a `recipe`,
a light's values or a cover's, which the compiler takes exactly.

Schema-1 reading/import/export retains its 512-tile safety bound. Old unsupported files open for repair; recovery
retains over-limit work. Client/server boundary fixtures are in
[prefab_size_cases.json](../tools/viewer/tests/prefab_size_cases.json), and the limits both sides share in
[limits.json](../tools/viewer/tests/limits.json). Ten building floors are the format limit (eight until
14 November 2026); a floor need not be 192 units high, and roofs count inside the physical height limit.

Save writes the next revision under a revision check. Save as normally allocates a new id; it may explicitly
replace a different prefab after confirmation, keeping that target's id and leaving the original unchanged.
It cannot replace the open prefab itself. A conflict offers overwrite or open saved. Dirty state uses stable
working content, not normalized coordinates or newly allocated identities.

`GET`, `PUT` and `DELETE /prefabs/<id>/recovery.json` keep drafts as projects do, one per page session. PUT accepts
`{owner, baseRevision, document, envelope, nextSerial}`: the complete document in working coordinates, the
conservative missing-geometry envelope (or null), and allocation state. Validation checks the full reference graph;
a stale base revision is kept and answered as stale (refused until 20 November 2026), a newer one refused. Client writes are ordered, and saves/discards wait for pending writes before clearing
recovery. Opening a map, project or prefab asks Save/Discard/Cancel; failed, conflicting or cancelled saves retain
the current scene. Approved navigation suppresses the browser's duplicate prompt; reload/tab close still use it.
New unnamed prefabs acquire recovery after their first save.

The T2 [stage converter](../tools/editor/prefab_stage.py) follows the Build's rules (14 November 2026;
plan, part R). A piece it can't build is **left out** and
named, and the test builds the rest: an unresolved actor, component or recipe, a piece the compiler leaves out
(the report's `leftOut`), a piece whose geometry can't be read. A donor map that is not the file the prefab was
saved from (another SHA-256) has its pieces matched by their recipes, with a warning. A pose off the grid and a
grid piece's pivot outside the stage's grid are warnings (a rotation that rounds is said nowhere since 14 November
2026). What it lists (`issues`: the pieces left out first, then the warnings, each with its piece's name) the test's
window shows before Launch, and `POST /prefab-tests/check {snapshot}` answers the same without building (the
builder's Problems chip).

**What refuses a build** (20 November 2026). A Build is refused only when there is nothing to build from: the
document's schema or mode, its source map or a source that doesn't match the export, its output names, an export
without the light data or the tile grid the edit needs, a family switched off; and when the project changes
nothing. Its own missions list and a map picture are changes, so a project that only narrows its missions or only
gives its map a picture builds. Every other part the compiler can't read or build is left out, named in the
report's `leftOut` (and the Build's window and manifest), and the rest builds: a piece's record, an area-light
binding, a group, a building record, the map size (`stage`: the map keeps its own), the spawn rule, `cleared` or a
part of it, `clearKeepsOutside`, a landing zone, and the missions list or an entry of it. A group's nesting is a note. A map
picture that can't be found or written is a note, and the map is built without one.

**Warnings and notes** (14 November 2026: warnings only for what can cause a problem in the game).
The compiler's report keeps `warnings` for what can (a piece that can't be walked on, climbed, covered behind or
hidden as it should, a landing on nothing, a mission script acting on the wrong actor) and `notes`
for what can't (loot counts, how a piece looks, an ignored field, an edit that changes nothing, a building box past
the grid, a piece that can't break with its group). The editor and the prefab test show the warnings only.

**Pieces of a kind the Build has not made before** (14 November 2026: build, don't leave out;
16 November: no message says a thing is untried). What only the editor's own gates held back is built, in a
project's Build and in the prefab test alike, with a warning only where the game shows something odd:

- a move or a copy of a class with no family of its own (`SkeletalMeshActor`, `FracturedStaticMeshActor` and the
  like): made in the map as any copy, with no warning;
- a part of a car, van, door or other assembly edited on its own (`assembly-split`): each part built as a piece
  of its own, the rest of the assembly left where it is;
- a tinted copy (`tint-dropped`: built without its tint) and a copy naming a partner that is not in the edit
  (`partner-dropped`);
- a piece of another map the library holds back as hidden, linked, of a kind not switched on, or waiting for a
  game test (`foreign-held`, a warning only for what shows in the game; the library panel tags such a piece by what
  shows, and lets it be placed).

The compiler marks these copies internally (the spec's copy object carries an `untried` list beside `labels`;
`native_split` passes it on and makes every such copy in the map). When the transplant or copy stage fails with
such copies in the edit, the Build takes out the ones the failure names, with the hide of a moved one (it stays
where the map has it), and runs the stages again: its `leftout` stage and the manifest's `leftOut` name them
(`untried-failed`). A failure that names none of them is the build's own, as before. Still left out by the compiler,
because nothing can be built from them: a piece missing from the export or whose donor map is missing, a broken
record, a piece of a streamed level, an unknown recipe, a piece whose closure can't be brought into another map,
and a volume (`not-a-piece`: the level volume holds the map's tile data). The view-only lights stay view only.

The stage converter still
refuses what is the stage's own: no blank map or a changed one, a prefab that leaves the squad no room on the
256 by 256 stage (`MAX_TILES`), an error of the document's, nothing left to build. It takes the blank map's actual squad positions, reserves their
tiles and a one-tile border, and fits the whole prefab footprint using a single tile-aligned translation.
The ground stays at the blank map's own level and the grid can grow from 36 by 36 to at most 256 by 256.
A footprint can satisfy the prefab size limit and still leave too little room for the squad.

The converter generates an ordinary project and a compiler report with test-local identities. The builder's
Test in game action submits the complete document to [prefab_tests.py](../tools/viewer/prefab_tests.py).
`POST /prefab-tests` accepts `{snapshot, requestId, quick?, unsaved?}`, where request IDs are UUIDs and
quick defaults to false. The same ID and payload return the same test. The server pins the base and donor
hashes, settings and exporter version, and shares the map export and project build runners.

`GET /prefab-tests/<id>.json` returns preparation, build, launch and cleanup status. The private snapshot,
compiled project, reports and artifacts stay under `<builds>/.prefab-tests/<id>/`. Cancellation uses
`POST /prefab-tests/<id>/cancel {}`. Launch uses `POST /prefab-tests/<id>/play {buildId, attemptId}`.
The server checks the immutable snapshot, exact package and live install before each launch. Launch attempts
are recorded before installing the test. A repeat request returns the recorded result. Reloading can follow
a test and offer launch for a ready build. Only the page that submitted a build can follow it into its first
launch automatically. Prefab rows offer Edit to open the builder.

The existing game watch restores the test install when XCOM closes. An interrupted test is reconciled on
restart before its files can be pruned. Inactive tests are kept for up to seven days, up to the newest 20.

## 6. Recipe matrix for M1

The plan's recipe qualification (section 6) applies. Each family's status, now:

| Family | Viewer (draw, move, copy, delete, save) | Build milestone | In game |
| --- | --- | --- | --- |
| Static scenery and props (`XComLevelActor`, `StaticMeshActor`) | Works | M1 | EXP-11 passes (runs 1 and 2). Effects placed around a piece stay behind when it moves (F-50) |
| Destructible props (`XComDestructibleActor` naming no partner) | Works | M1 (since 6 November 2026) | EXP-13 prepared; EXP-14 run 1: laser barrier copies give cover |
| Collectibles (`XComCollectible`, e.g. Temple Ship's power cores) | Works | M1 (since 6 November 2026), as destructible props. Since 7 November the editor's Build makes a copy as a collectible, which counts as mission loot as its original does; a deleted original no longer counts, and a moved one counts once. An option to mark a copy as not loot is for later | EXP-25 run 2 (CLrgScout_ForestTrench, 8 November): a power core copied out of the UFO; the mission ended, and three cores counted as loot where the map has two |
| Cars (a destructible body naming its glass as partner) | Works; car assemblies copy as one, with the recipe snap (Police Station's standalone light bars with their sedans, export 16) | Build since 8 November 2026 (brought forward from M2): body, glass and parts made in the map as one assembly, the glass's fragment columns carried with it | EXP-24 runs 1 (Bar: a moved sedan, a turned police car copy, a deleted SUV) and 2 (Police Station: a sedan with its standalone light bar, a police car copied half round, a crashed car copied, a save and reload with wrecks) |
| Vans (a car with a building of its own: its `XComBuildingVolume` and two floor volumes list its parts) | Works; a van's parts copy as one, with the recipe snap | Build since 8 November 2026 (brought forward from M2): the parts as a car's, and the van's building and floor volumes cloned with them, carried by the move, so its roof cuts away over a soldier inside (F-65) | EXP-24 runs 3 (Bar: a delivery van copied a quarter turn round, a short moving van moved, a moving van deleted, a save and reload with a soldier inside) and 4 (Police Station: delivery vans copied, moved and deleted) |
| Doors and windows (`XComInteractiveLevelActor`) | Works (reference pose); a leaf and its frame select as one, with the recipe snap | Framed doors build as assemblies. The native door recipe also builds frameless doors. | EXP-23 runs 1–3 pass for framed doors. EXP-39 passed for a cross-map alien door. The Farm scout door was checked in an offline prefab build. |
| Ladders | Works, with the recipe snap and its climb's ends marked (8 November 2026) | Build since 8 November 2026 (brought forward from M2): the Build makes them in the map (a small rebuild volume over the top tile first; the patch's helper hidden in a copy of the patch); a ladder whose foot or top has no floor is warned of (`ladder-climb`, a refusal until 13 November 2026) and built with no climb of its own; the floors counted are the map's, the project's flat pieces and invisible floors, on the grid's levels as the project has them | EXP-22 runs 1 (Bar) and 2 (CSmallScout_Farm) pass: routes up, none at a moved one's old place, the same after a save and reload |
| Fractured walls and floors (`XComFracLevelActor`, `XComDecoFracLevelActor` that are no car's glass) | Works (unfractured mesh), with the recipe snap: whole tiles, whole storeys and quarter turns from the original | Build since 9 November 2026, switched on before a game run: made in the map, each copy's fragment columns carried with it (`move_columns`), still listing the pieces and neighbouring walls copied with it by the same move and dropping the rest; a hidden wall leaves its neighbours' columns; a door's copy joins a wall copy's columns (F-69) | [EXP-28](experiments/EXP-28-fracturing-physics.md) run 1 passed (9 November, Bar: a wall copied with its doors, broken, saved and reloaded; a counter section moved; a wall deleted). A storey floor's copy got floor on the tiles with standing room over them only (F-71). Not played: a copy against other walls, a storey move |
| Skeletal physics props (`KAsset`) | Works (reference pose), any pose | Build since 9 November 2026, with the fracturing pieces: cloned in the map with its skeletal mesh component and light environment | EXP-28 run 1 (9 November, Bar): the map's corpses show in the game, and a copied, a moved and a deleted one seemed right when played by hand, without detail (F-70) |
| Mission-linked pieces | Works; from export 15 the inspector marks a piece the map's Kismet names (**Mission script**) | Copied, moved or deleted; moved or deleted, the compiler warns (`mission-linked`; a refusal from 8 to 13 November 2026), since the script acts on the hidden original, not on the copy. On Bar and Police Station these are the landing's grounded Skyranger and drop zone | Not tested in the game |
| Landing-zone pieces (archetype in `DGN_DropShipSoldierSpawn.*` or `VEH_Lv1Skyranger_MOD.Prefabs.*`, F-45) | Works; the inspector marks them **Landing zone** (served in `families.json` as `landing`) | Copied, moved or deleted; moved or deleted, the compiler warns (`landing-zone`; a refusal from 9 to 13 November 2026), since LWR's landing-zone mutator spawns the landing from the originals, so the dropship's landing breaks (F-45). On every cached map one to six pieces; some are also mission-linked | Not tested in the game |
| Hidden helpers, volumes | Inspect only; cannot be copied or deleted | Never built (`not-a-piece`) | — |
| Classes with no family of their own (`SkeletalMeshActor`, `FracturedStaticMeshActor`, ...) | Works | Built since 14 November 2026, left out by the Build only if it can't make them (`untried-failed`) | Offline: a moved and a copied `FracturedStaticMeshActor` of LSupplyShip_ForestGrove built in a quick build |

"Works" means the viewer draws, moves, copies, deletes and saves it. The last column says what was seen of the
kind in the game; the experiment notes and the [findings register](findings-register.md) hold the runs.

## 7. Streams and the variant record

The variant ships the base map under its own name and record. That record keeps the base map's streams and adds the
edit patch in a free slot (plan section 7). The full inventory, and the in-game check that such a record loads, are
in [EXP-10](experiments/EXP-10-variant-stream-slot.md). The check passed in the lab on 6 November: the travel loaded
slots 0 to 2, slot 5 came after the load, and `patch_bar`'s actors loaded once beside the edit patch.

**The base records** (LWR v2.06.03 `DefaultMaps.ini`, read only):

| Record | Line | Streams |
| --- | --- | --- |
| URB_Bar | 4 | 0 `CIN_DropshipIntros`, 1 `patch_bar`, 5 `patch_hide_randomized_objects` |
| TempleShip | 175 | 0 `TempleShip_Stream`, 1 `CIN_TP12A_ArriveTempleShip`, 5 `patch_hide_randomized_objects` |

**Across all 188 records:**
- 120 have gaps between their slots.
- No record uses a slot above 5.
- Slot 1 is not a patch in 47 records.

**The rule.** patchtool's `map.streamSlot "free"` puts the edit patch in the lowest slot the base record does not use:
slot 2 for both maps. A numbered slot replaces what is there, which is the old behaviour (slot 1, as EXP-07 and EXP-08
used). It now warns when the stream it replaces is not a patch (T-08).

**Choosing the base record.** The editor must choose the base record by `DisplayName`, not just by `Name`: 65 map
names have several records, and for 38 of them the free slot differs.

**The streams in the export.** The scene's `streams` holds, by name, each package one of the map's records streams
(`missions[].streams`; the landing intros and other cinematics, `CIN_`, left out): [export.py](../tools/viewer/export.py)
`stream_layers`. Every entry has:

- `kind`: `"lwr"` for Long War's patch levels (a name starting `patch_`, any case), else `"mission"`;
- `package`: its file's name, null where the install has none (`error: "not in the install"`); `error` also says why
  a package that is there could not be read;
- `sha256` (export 59): the SHA-256 of the file the export read, null where there is none, so a Build can tell when
  the install's file is not the one the export read (the export is kept by the map's own digest only);
- `objects`, `lights`, `effects`, `sounds`, `flares`, `decals`: its records, each `layer: "stream"`, `stream: <name>`
  (pieces have `floors: []`, `sceneryRole: null`), `hiddenComponents`, `rebuildVolumes` (a count);
- `rebuildSpheres` (export 41): `[{actor, centre, radius, box}]`, each `XComRebuildWorldDataVolume` of the level as
  the battle reads it at its start, the tiles of `centre` ± `radius` on every axis worked out again (findings register
  F-150, KB-22); `box` (export 59) is the brush's own box in the world, `{min, max}` (`scene_metadata.volume_bounds`),
  which a patch script's volume chooser tests actors against (F-369; section 21);
- `talk`, `talkOnly` (export 51): what of its script only speaks.

A `mission` entry also has `missionObjects`, `waveSets` and `landings` (exports 24, 54). An `lwr` entry also has
`spawns` (read only), `destructionArchetypes` (export 52; section 16), and since export 59 `script` and `classParents`
(section 21). The bomb and the EXALT kinds' donor levels are in `donors`, not `streams` (exports 42, 55).

## 8. Effects, sounds and lens flares in the export (export 28; draw data: export 29)

**The background sound and the triggers counted (export 39).** The scene's `backgroundSound` is the map's sound bed
([background_sound.py](../tools/viewer/background_sound.py)): `{ event, op, cue, volume, fadeIn }`, the first
`SeqAct_PlaySound` with no target that a `SeqEvent_LevelLoaded` of the level leads to (within six links), with full
paths, or null where the map has none. `triggerCounts` is `{ volumes, water, sight }`: the level's listed
`TriggerVolume`s, those of them that are water (`bWaterVolume`), and its sight points: what a clear takes out
unless it keeps them. Both are absent for a streamed or previewed package. Since export 51 (the fixes batch plan, C2)
`triggerCounts.talk` counts the voice lines the map's own script plays at a moment of the battle that the clear
switches off by the talk rule ([kismet_talk.py](../tools/viewer/kismet_talk.py)), each streamed level has `talk`
(`{ events, voiceLines, sight, volumes, left }`: the events the clear switches off, the voice lines they silence, the
sight points and trigger volumes it takes, and the voice lines it leaves in the mission's script) and `talkOnly` (the
level holds nothing but talk: an added kind's record leaves it out), and the bomb donor has `talk`. Nothing else of a
map's Kismet is exported.

Written 17 November 2026 for stage FX1 of the effects and sounds plan, when the export carried them for the page's
Effects view (Shift+X) to show only. The editing stages since (FX3 on) record them as `effect` and `sound` values
objects on overrides and added records (project and prefab schema 3): moved, copied, deleted and grouped with pieces,
and other maps' added, as the rows below say. [effects_metadata.py](../tools/viewer/effects_metadata.py) builds the
records; [test_effects_metadata.py](../tools/viewer/tests/test_effects_metadata.py) pins them to actors of the install.

**Where.** The map's own are the scene's `effects`, `sounds` and `flares` (sorted by actor). A mission stream's own are
its layer's (`streams[<name>].effects`, `.sounds`, `.flares`), with `layer: "stream"` and `stream` its name; the
cinematic streams (`CIN_`) are not read, as for pieces. `effectSystems` and `soundWaves` are keyed
`<package>|<object path>` and hold every system and wave the map's and its streams' records name. (Exports 28 to
36 also wrote `effectsMetadata`, whether class defaults came from the game's script packages or the module's
`CLASS_DEFAULTS`; nothing read it, and export 37 dropped it.)

**Every record:**

| Field | Meaning |
| --- | --- |
| `kind` | `effect` (an `Emitter`), `sound` (`AmbientSound` and its kin) or `flare` (a `LensFlareSource`) |
| `id` | `<prefix><kind>:<export index>`, as a light's `<prefix>light:<index>`; a stream's prefix is `stream-<name>-` |
| `sourcePackage`, `layer`, `actor`, `actorClass`, `component` | Its identity: package, `base` or `stream`, actor path, class, and its particle, audio or flare component's path |
| `location`, `rotation`, `scale`, `drawScale`, `drawScale3D` | Its pose: game units, rotator units, and its scale both as the product and as the two saved values |
| `listed` | Whether its level's actor list holds it (the game loads only those) |
| `prefab` | The prefab instance that placed it (short name), or null |
| `referencedBy` | What of its package's Kismet names it (`scene_metadata.kismet_references`, the reader lights and buildings use) |
| `attachedTo` | `{ actor, actorClass, bone }` from its saved `Base` / `BaseSkelComponent` / `BaseBoneName`, or null |
| `landingRole`, `landingActor` | Export 22's role where a landing names it (the grounded Skyranger's `emitter` and `sound`); whether a clear keeps it as the landing's (native_copy.landing_actor's archetype rule) |
| `carriedBy`, `carriedHow` | The mesh piece that carries it (export 23's place rule, `place`), or null; always null for sounds and flares in this stage |
| `can`, `why` | What the editor may do with it by its own data (`move`, `copy`, `delete`, `values`; a sound also `audition`) and, for each it may not, why in words. A stream's actor, an actor its level doesn't list and one that rides on another may do none of the first four; hearing a wave changes nothing, so `audition` depends only on the wave |

**Where a value comes from** (`startsOnFrom`, `valuesFrom`, `parametersFrom`): `actor` (saved by the actor or its own
component or node), `cue` (saved by a node of the cue asset a sound plays), `archetype` (an archetype the map holds),
`class` (the class's default in the game's script packages, or the type's zero where none saves it), `table`
(`CLASS_DEFAULTS`, where those packages can't be read), `unresolved` (an archetype in a package the map doesn't hold).

**An effect** adds `template` (its particle system's path, or null), `system` (its `effectSystems` key), `hidden`,
`floors` (every building floor whose `m_aCachedEmitters` names it: `{ building, floor }`, the building as
`buildings[].id`), `lit` (a light environment of its own), `componentPose` (`{ translation, rotation, scale }` of its
particle component), `startsOn` (its component's `bAutoActivate`: the class default is true) and `parameters`: the
`InstanceParameters` it saves (or its archetype does), each `{ name, type (its PSPT_ value), the fields it saves
(scalar, scalarLow, vector, vectorLow, colour, actor, material), offered }`, `offered` being `yes` (the system has a
parameter distribution of that name and kind), `otherKind` (of that name, the other kind), `no` or `unknown`.

**A system** (`effectSystems`): `path`, `name`, `package`, `fingerprint` (SHA-256 of everything under it, first 16
digits), `objects`, `bytes`, `lodLevels`, `fixedBox` (`{ used, min, max, valid }` or null), `emitters` (each its first
LOD level as read: `kind` sprite, mesh, ribbon, beam or trail, `lods`, `cookedOut`, `material`, `loops`, `duration`,
`delay`, `bursts`, `lifetime` [least, most] of its lifetime table) and `offers` (each particle parameter distribution:
`name`, `kind` scalar or vector, the `module` and `property` that read it, `modes`, `constant`, `input` and `output`
ranges, `colour`: whether it feeds a particle's start colour or colour over life). No "looping" or "plays once" is made
from `loops` (the plan's 2.2): the page says nothing of how long an effect lasts. Since export 53 a system has `sounds`
too: what its particles play in the game ([effects_metadata.py](../tools/viewer/effects_metadata.py)
`particle_sounds`: each `XComParticleModuleEvent_PlaySound` under it plays its cue where its event happens), one a
cue: `cue` (its path), `waves` (keys of `soundWaves`), `loops` (a looping node is in it), `attenuate`, `radiusMin`,
`radiusMax` (its attenuation node's, or null where it has none), `most` (the `MaxConcurrentPlayCount` the cue saves
itself, or null) and `why` (it reaches no wave). The fires play `SoundParticleObjects.FireSmallCue`, `FireMedCue` or
`FireLargeCue`, loops of `SoundAmbience.FireBarn`, `FireBush` and `FireTree`; the birds their calls.

**An emitter's `draw`** (export 29, draw version 4 since export 31, 5 since export 32,
[effects_draw.py](../tools/viewer/effects_draw.py); the system's `drawVersion`): what the page draws its likeness from,
or `null` with `why` (a ribbon, no level of detail left, a mesh or material in another package, nothing spawns it, or
"it only sends events: nothing is seen": the engine's default particle material on an emitter with an event generator,
each fire's last emitter). `kind` sprite or mesh; `blend`, `lit`, `twoSided`,
`material`; a sprite's `textures` (`key` into the scene's `textures`, `name`, `parameter`, `alpha`, and the texture's
traits from its pixels, `texture_traits`: `grey`, `shape` (its alpha holds a shape), `packed` (pictures in its channels,
not a colour: no blue with red and green unrelated, or mostly blue to pink), `redShare`, `bright`); the colour and the
shape come from different textures (`pick_textures`): `picture` (the colour: the first texture with colour; an added
particle's first grey one; a see-through one's grey one only where it holds no shape and no packed one shapes; or null:
the particle's own colour), `opacity` (what of the picture shapes it: `alpha` where its alpha holds a shape,
`brightness`, or `none`), `mask` (the shape: beside a picture whose alpha holds its shape, only a texture named Mask,
Alpha or Gradient; else such a texture, then a grey one, one with an alpha shape, a packed one; with no picture, one
with an alpha shape, a packed one, a grey one) and
`maskFrom` (`brightness`, `alpha` or `red`: a packed texture's red channel, its brightness where its red is all but
empty); a normal map, distortion or reflection is neither. `colours`: the material's own colour parameters (vector
parameters named Color, Colour or Tint, not specular ones, through its parents: `{ name: [r, g, b] }`), which tint a
see-through particle with no picture (the night smoke's are all but black). Draw version 3's `opacity` `channel` (the
picture a packed texture: its red channel the opacity, no colour) is still read so by the page. A mesh emitter's
`mesh` (a key into `meshes`) and `materials`, with the same texture fields for the material it is drawn with; `facing` (`ScreenAlignment`), `subImages` [across, down], `interp`, `localSpace`,
`duration`, `loops`, `delay`; `rate`, `rateScale` and each followed module of `modules` (`cls` without
`ParticleModule`, then its properties) as numbers, flags and **distributions**; `bursts` (`count`, `countLow`,
`time`); `ignored`: the classes of its modules the drawing doesn't follow.

**Draw version 6** (export 48, the game-likeness plan's stage E1): a sprite emitter's `program` is its material's
program (section 9) sliced from its shaders for the particle vertex factory it draws with (`shaders.factory`: the
SubUV one for an emitter that steps through sub-images with an interpolation, the DynamicParameter one for one with a
dynamic parameter module, else the first of the others the material has), with `values` (the material's own vectors
and scalars) where a constant moves with time. A mesh emitter's `programs` holds one a drawn section (in `materials`'
order, null for one that can't be made), sliced from the local factory's shaders as a particle's. An emitter with a
program is drawn by it; the textures' roles above stay on the record for one without. The dynamic parameter module is
followed: its module record's `DynamicParams` lists its four values, each `{ value (a distribution), spawnOnly,
emitterTime, method (EDPV_UserSet, EDPV_VelocityX, ...Y, ...Z, ...Mag), scaleVelocity }`.

**Draw version 7** (export 49, stage E4): each drawn emitter's `name` (its EmitterName, which a location emitter or an
event names); more modules followed: `Orbit`, `AttractorPoint`, `SizeMultiplyVelocity`, `KillBox`, `SpawnPerUnit`,
`LocationEmitter`, `LocationEmitterDirect`, `EventReceiverSpawn`, `EventReceiverKillParticles` and `EventGenerator`, whose
record's `Events` lists its events (`{ Type, CustomName, Frequency, ParticleFrequency, bFirstTimeOnly, bLastTimeOnly }`);
a module's struct property (an orbit's `OffsetOptions`) is an object of its plain fields. An emitter that only sends
events has a draw record of `kind: "events"` (nothing drawn, stepped so its events reach the others) and keeps its
`why`; one that only another's event starts is drawn (no longer `draw: null`).

**Draw version 8** (export 50): a mesh emitter's sections are drawn as the game draws them: each with what its enabled
`MeshMaterial` modules set for it (`MeshMaterials`, by section; a later module's entry wins), else the emitter's
material where its type data overrides the mesh's (`bOverrideMaterial`), else the mesh's own. `materials`, `programs`,
`material`, `blend`, `lit` and `twoSided` follow. Before, the module was not read: P_Plasma_Fire_A's burst mesh, which
has no material of its own, was drawn with the neutral stand-in, and the seagulls with the sparrows' materials.

**A distribution** is one of:
- a table, `{ op, lock, per, chunk, scale, start, min, max, entries }`: the game's baked lookup table. An entry is
  `chunk` floats: the value (`op` 1), or its least then its most (`op` 2 random between them, 3 one or the other).
  The entry at a time is `(time - start) * scale`, blended to the next and held at the last; `lock` ties a vector's
  axes to one random number (4: all three). A cooked struct saves only its difference from the module class's
  default, so the shape is read through the archetype chain (`Defaults.chain`);
- a particle parameter, `{ parameter, kind, modes, constant, input, output }`: the value is the effect's saved
  instance parameter of that name, else `constant`;
- `{ unread: why }`: a curve the cook kept as an object, or a table of another shape; the page uses the module's
  neutral value.

**A sound** adds `startsOn` (`bAutoPlay`: true for `AmbientSound` and `AmbientSoundSimple`, false for the toggleable
one, unless saved), `cue` (`{ path, private: whether it is the sound's own, under the actor, sharedBy: how many other
sounds of the package play it }`), `node` (`{ path, nodeClass }` of its `SoundNodeInstance`), `nodes` (the classes of
its cue's nodes, counted), `waves` (`soundWaves` keys), `noSound` (why it reaches no wave, or null: "a sound slot names
no wave" and "its node has no sound slots" are the silent actors Firaxis left in) and `values` with `valuesFrom`
(`radiusMin`, `radiusMax`, `volumeMin`, `volumeMax`, `pitchMin`, `pitchMax`, `attenuate`, `spatialize`,
`distanceModel`, `lowPass`, `lowPassMin`, `lowPassMax`) from its own ambient node, or from the one attenuation node of
a cue asset (no volume or pitch then), `valuesNode` naming the node. `can.values` holds only for a simple sound whose
cue and node are its own.

**A wave** (`soundWaves`): `path`, `name`, `package`, `seconds`, `channels`, `rate`, `size`, `ogg` (the Ogg stream's
bytes) and `playable`: its PC bulk record (the second of five, read by its header) is in the export, uncompressed
(flags 0, element count equal to its size) and starts as an Ogg stream; otherwise `why` says what it is.
Since stage FX2 the page plays a playable wave through `GET`/`HEAD /maps/<id>/wave.ogg?id=<soundWaves key>`
([audio.py](../tools/viewer/audio.py)): the key's package is the map's own (its file checked against `source.sha256`)
or one of its `streams`; any other key is 404. The stream is checked as Ogg Vorbis before it is sent (a refusal is 422
with why) and answered as `audio/ogg` with its length, an ETag and single byte ranges.

**A flare** adds `template`, `colour` (its component's `SourceColor`, RGBA) and `hidden`; `can.values` is false (its
template and colour aren't edited in this plan). `can.copy` is false for one that names no template, and all of
`can` for one that rides on another actor.

**Lens flares edited** (stage FX6b, 17 November 2026). A flare's override (`target`, then `location` and `rotation`, or
`deleted: true`) and its copy (an added record of `kind: flare`) are checked as an effect's are and never carry a
values object (`flare`, `effect` or `sound` on one is malformed). The family is `flare` (it builds for every project since EXP-71 passed, 17 November 2026; before, `--family
flare`), the spec's and the native edit's object is `flares` (`moves`, `deletes`, `copies`, an always empty
`values`), and the Build's writer is [native_flares.py](../tools/bake/native_flares.py): a LensFlareSource owns its
LensFlareComponent alone, so a copy is those two exports, the flare template (the component's `Template`, or its
archetype's) shared; a flare is in no floor's list; a cleared map loses its flares but for one the project moves
itself, and copies are made after the clear. The library lists the base maps' flares as entries of `family` `flare`
(index 10: `kind` "Lens flare", `flare` the template's path, `colour`; recipe: class, template, colour, scale), a
copy of one names its map in `from` and is staged by the transplanter as an effect's is (the donor row's `flares`
counts them among its `effects`), and the compiler's foreign gate (`FOREIGN_FAMILIES`) lists no flare until the game
check.

**Edited** (stage FX3, 17 November 2026). The project records of section 4 (schema 3) name the effects and sounds by
their actors. The compiler ([effect_edits.py](../tools/editor/effect_edits.py) `effect_override`, `effect_add`) checks
each against the export (`can`, `why`: an edit the export says no to is an error with its reason; a stream's
too) and the family table (`effect`, `sound`: on since EXP-68 passed, 17 November 2026; held back, the Build takes them
only with `--family`, which `serve --family` passes on), and writes the spec's `effects` and `sounds`
objects: `moves` (`name`, `actorClass`, `location`, `rotation`, `before`), `deletes` (`name`, `actorClass`, `location`)
and `copies` (`id`, `name`, `source`, `actorClass`, `location`, `rotation`). A carried effect whose piece is moved,
copied or deleted goes with it (`carriedEffects`, export 23) unless its own record moves it, deletes it or says
`follow: none`. The Build ([native_effects.py](../tools/bake/native_effects.py), [native_sounds.py](../tools/bake/native_sounds.py),
after the carried pairs) writes a move into the actor's own pose, takes a deleted one out of the level's actor list
(its export stays: what names it still resolves), and clones a copy's actor with everything under it, references
remapped (a sound its own cue and node, so the copy's values are its own). Then every building's floors list the
effects anew in `m_aCachedEmitters` (what hides an effect with its floor): an effect no lane touches keeps its
listings; a moved one leaves its old ones and, like a copy, joins each upper floor (index 1 and up) whose box holds its
place within 2 units; a deleted one leaves; floor 0 never lists. The manifest's `nativeCopies` records each lane's
rows (`effects`, `sounds`: `how` moved, deleted or copied, a copy's export name) and each listing changed
(`floorEmitters`: `effect`, `building`, `floor`, `how` joined or left).

**From other maps** (stage FX4, 17 November 2026). The library's index (version 10 since stage FX6b's lens flares;
[library.py](../tools/viewer/library.py)) lists each base map's effects and ambient sounds as entries of `family`
`effect` or `sound`: `kind` the Add panel's ([effects_library.py](../tools/viewer/effects_library.py) `kind_of`, from
the system's or first wave's path), `recipe` and `key` (effects_library's: the fields that make two placed actors the
same thing to place), `system`, `emitters`, `lit`, `startsOn`, `scripted`, `waves`, `seconds`, `cue`, `sharedCue`, no
`mesh` or `size`, with `source`, `placed`, `closure` as a piece's. `blocked` is `unavailable` for one the editor can't
bring (effects_library `blocked`: a stream's, a landing's, one its export says can't be copied), `closure` for one
whose closure the transplant refuses or that names another actor of its map, `family` while the compiler's
`FOREIGN_FAMILIES` doesn't list its kind (it lists effects and sounds since EXP-69). `library.effect` gives one as a
template: its export 28 record (as this section describes, read from the donor), its system or waves, the donor's SHA-256 and its recipe key. An added record
whose `from` names another base map goes through `foreign_effect`: the library must have been scanned from the file
the install has (`donor-changed` otherwise), the record's key must be an entry of the right family, and an entry
`unavailable` or `closure` is refused (`not-placeable`); the record's own checks are a copy's (starts off, named by its
map's script, a landing's). Its copy in the lane carries `donor` {`package`, `sha256`}, and the report's `donors` lists
it. The Build stages each donor actor once in the map (transplant `stage_edit`, with the lanes' copies: alone, its
system, material or wave reused where the map has the same path, `sizes` noting one of another size), outside the
level's actor list, and rewrites the copies' `source` to the staged actor with `staged: true` and `donor.actor`; the
lane clones it as it clones one of the map's own (`lane_actor` takes a staged source only outside the list). The
manifest says `foreignEffects`, and each donor row its `effects`.

## 9. A material's program (game-likeness plan, track A; program version 2)

What a material's compiled shaders draw, sliced out of the game's SM3 bytecode by
[shader_slice.py](../tools/viewer/shader_slice.py) (`slice_material`) and run on numbers by
[shader_eval.py](../tools/viewer/shader_eval.py). The page carries out the same operations in its shader. A JSON
object:

- `version` (2; 1 before export 64, whose `normal` could be the camera's reflection: F-632), `shaders` (the shader
  types and IDs it was sliced from: `base`, `light`, `lightmap`), `ends`
  (`diffuse`: the form of the colour's mark, `mad` or `mul`), `unlit` (true when the base pass has no colour end:
  the material's whole colour is its glow), `distortion` (true when the game also draws it in its distortion pass,
  which bends what is behind it: the editor doesn't draw such a see-through material).
- `inputs`: {name: four component sources, null for a component not read}. A source is `{"kind": "uv", "channel",
  "component", "scale", "bias"}` (a mesh UV channel), `{"kind": "color", "component", "scale", "bias"}` (the
  vertex colour; the game gives white where a mesh has none), `{"kind": "const", "value"}` (with `"fog": true` for
  the vertex shader's height fog, given as none: the editor draws the map's fog itself),
  `{"kind": "cameraVector", "component"}` (the tangent-space vector to the camera, as the game's vertex shader makes
  it), `{"kind": "worldPosition", "component"}` (the position less the camera's, in game units: the game's
  translated world space; add `cameraWorldPos` for the absolute one), `{"kind": "worldTangent" | "worldBinormal" |
  "worldNormal", "component"}` (the tangent frame in the world, game axes), `{"kind": "tangentSign"}`,
  `{"kind": "vFace" | "vPos", "component"}`. A source may carry `"scale": -1`.
- `constants`: {name: {"value": [four numbers]}}: a literal, or the material's own value with `"uniform"` naming it
  (a parameter's name, or `scalars<n>` for four packed scalars): the page sets these per material, so instances of
  one material share one program. `"vector"` (an expression tree) or `"scalars"` (four trees or nulls) when the value
  moves with time (worked out again each frame); `"engine"` when the page sets it (`cameraWorldPos`,
  `objectWorldPos`, `twoSidedSign`, `screenPositionScaleBias`). `objectWorldPos` is UE3's
  ObjectWorldPositionAndRadius: the object's bounds' centre in the world (game axes) and their sphere's radius. A
  piece's is worked out in its vertex shader from its mesh's bounding sphere and its matrix (the radius by the largest
  axis scale, as UE3 carries a component's bounds into the world); a particle system's is the box its particles fill.
- `textures`: {name: {"parameter" (the texture parameter's name, absent for a texture the material samples by
  itself), "index" (the material resource's texture list: the default)}}. The export adds the texture it resolved.
- `code`: rows `{"op", "d" (the register written), "m" (its write mask), "s": [sources], "sat": 1?, "texld":
  "project" | "bias"?}`; a source is `{"r" (a register, input, constant or texture name), "w" (a four-letter
  swizzle), "n": 1? (negated), "a": 1? (absolute)}`. The operations are SM3's (`shader_slice.SUPPORTED`), one for one.
- `outputs`: {"diffuse", "specular", "power", "normal" (tangent space), "glow", "mask" (a cut-out: a pixel is cut
  where any component is below zero), "opacity"}: each `{"r", "m"}` (a register and the components it gives) or
  `{"value": [...]}` when it folds to constants. A glow of zero is left out. The normal is the register the lightmap
  pass dots with its basis for the diffuse weights, never one worked out from the camera vector (the lightmap
  highlight's reflection, which the pass may dot with the same basis first); where only that is dotted the normal is
  refused (a flat one, folded) and the page keeps the mesh's own. It reads the camera vector only through a texture's
  coordinates (a bump offset), so it never turns with the camera.
- `refused`: {output: why} for each output the slice could not give (a short code, then what it found).

**A particle's program** (export 48, stage E1; effects_draw.py's `program` and `programs`): the same form, sliced from
the base pass alone (no `specular`, `power` or `normal`), with `shaders.factory` naming the vertex factory read. Its
inputs may also be `{"kind": "particleColor" | "dynamic" | "clipPosition", "component", "scale"?, "bias"?}` (the
particle's colour as the game gives it, its dynamic parameter, its clip-space position: what the page's particle shader
writes) and `{"kind": "subImageLerp", ...}` (the blend from its first sub-image to its second, whose UVs are UV
channels 0 and 1). A mesh particle's own colour and dynamic parameter, which reach its material as the vector
parameters MeshEmitterVertexColor and MeshEmitterDynamicParameter, are given as those inputs too. A texture may be
`{"engine": "sceneDepth"}`: the scene's depth behind the pixel (UE3's SceneColorTexture, of which only the alpha is
read), which the page gives as 1 / the distance in its alpha; the constant `{"engine": "minZMaxZRatio"}` is (-1, 1, 0,
0), so the shader's own sum turns that alpha into the distance. A `texld` row may say `"texld": "lod"` (read at the
level its coordinate's w names).

**On the export (export 43).** A material record's `program` is the form above, its textures resolved: each gains
`texture` (the export's texture key) and `srgb`, and the program `map` (`base`, `switches`, `matched`: exact or
values, `by`: instance or root). A material whose colour doesn't slice has no `program` and a diagnostic with the
reason; its other fields are as before (`diffuse` and the rest stay on every record). An object whose component
carries its own painted vertex colours names them in `paint`: a file beside the scene of four bytes a vertex, RGBA,
in its mesh's vertex order.

## 10. The map's atmosphere in the export (export 43)

`scene.json`'s `atmosphere` ([atmosphere.py](../tools/viewer/atmosphere.py) `read`; absent on a streamed level's
records, null where the WorldInfo can't be read): `world` holds `fog` (XComHeightFogParameters: `bEnabled`,
`FogDensity`, `FogHeight`, `FogHeightFalloff`, `FogMaxOpacity`, `StartDistance`, `LightTerminatorAngle`,
`OppositeLightBrightness`, `OppositeLightColor`, `LightInscatteringBrightness`, `LightInscatteringColor`) and
`postProcess` (PostProcessSettings: the bloom, the scene grade `Scene_*`, depth of field, the fog of war's colours,
the rim shader, each `bOverride_` flag), every member given: the map's saved value over the class default object's
over the struct's own (atmosphere_defaults.json); `saved` names the members the map itself saves; `class` the
WorldInfo's class; `environmentColor` its material parameters' environment colour. `volumes` lists each
PostProcessVolume: `name`, `box` (`min`, `max`, game units), `priority`, `enabled`, `unbound`, and `settings` (only
the members it saves, its `bOverride_` flags among them; the rest are Default__PostProcessVolume's, in the defaults
file's `volume`). Colours are 0 to 1 (a `Color` member's bytes over 255).

## 11. A piece's baked light in the export (exports 44 and 45)

Since export 65, a tree with a short close-up trunk can carry an optional `tree` drawing with its own
`mesh` and `materials`. That mesh has `lod: 1` and includes the crown. The piece's top-level mesh,
materials and painted vertex colours still describe LOD 0. A tree's lightmap and sun shadow use the
drawn mesh's UVs and atlas rectangles, including in a cached Build's light (format 2).

Each of the map's own lightmapped pieces (and its streamed levels'; never a piece of another map, which is lit where it
is put) carries ([baked_light.py](../tools/viewer/baked_light.py); F-180, F-181):

- `lightmap`: `{colour, directions, scale0, scale1, uvScale, uvBias, channel}`. `colour` and `directions` name the two
  DXT1 atlases in `textures` (DDS files with their mips, read through sRGB), `scale0` and `scale1` the slots' `[r, g,
  b]` scales, `uvScale` and `uvBias` the piece's rectangle of the atlas, `channel` the mesh's lightmap UV channel. The
  light at a texel is colour x scale0 x dot(directions x scale1, b), b the squared saturated cosines of the material's
  tangent-space normal with UE3's three basis vectors (a third each for a flat normal).
- `sunShadow`: `{texture, uvScale, uvBias, factor}`, its shadow map of the map's dominant directional light: an 8-bit
  distance field (`factor` false) or a plain shadow factor, at the same lightmap UVs with its own scale and bias.
- `sunIrrelevant`: `true` in place of `sunShadow` (export 45) where the dominant light is on the component's
  `IrrelevantLights`: Lightmass found the piece wholly in its shadow, and the game draws none of that light on it
  (F-184). On the four maps of track H every lightmapped piece without a sun shadow map has it.

A piece with a vertex lightmap or none has none of these. The page packs the atlases into one colour and one direction atlas
(baked_rules.js) and lights each lightmapped piece by them in the Game look (baked_light.js): the sun's shadow from
its shadow map read as a distance field (B3), none of the sun where `sunIrrelevant`, the live shadow map otherwise.
A piece the project moved, deleted or relit (its lightmap names, in a light's `bakedInto`, a light the project moved,
changed or deleted), and every added piece, is lit live instead, its local lights scaled by the map's factor (the
lightmaps against the live lights at the lightmapped pieces' vertices, worked out as they load) and no sky light (B4).

**Copy identities.** [Build.built_actors](../tools/editor/build.py) records `builtActors` in Quick and baked
manifests, including builds with unchanged lighting. It maps an added piece's `added[].actor` or a moved
original's actor path to its new actor path. A piece cut into parts maps to their paths in order. A copy keeps
its component names under the new actor. The [build checks](../tools/mapmaking/build_checks.py) join the
verified build's live exports to their project names by full path. An older manifest can lack this mapping.
When the pose alone is ambiguous the report keeps the built actor's name.

**A baked Build's own light** (B4, 27 November 2026). A build that relit the map also records
- `relitComponents` for the components whose lightmap or sun shadow map the relight wrote, including copies.
- `asBuilt` for the project document as the Build read it.

The light it writes for a made piece, or a piece of another map, is the relight's lit from nothing: a fracturing
mesh's inside faces (the faces a break shows) take the direct light that passes through the piece itself and no
bounce, in the lightmap and the sun's shadow map, as the game's bake lights its own breaking pieces' (F-830, since 19
December 2026; before, they were left black). The page draws a piece as built by these texels; a piece broken in the
editor since its Build is lit live until the next one.

GET `/projects/<id>/build-light.json` ([builds.py](../tools/viewer/builds.py), [build_light.py](../tools/viewer/build_light.py))
exports the light of the project's last package, where it is such a Build, into the cache the first time it is asked
for (`<cache>/builds/<buildId>/`: `light.json` and the atlases; the variant's older Builds' folders go), with export 45's
reader on the built package: each mesh component of every built actor `builtActors` names alone, and every relit one;
the textures the Build did not write are read from the game install's maps, where the base map's caches are. It
answers `{buildId, builtAt, revision, map, actors, project, pieces, textures, base}`: `actors` and `project` the
manifest's `builtActors` and `asBuilt`, `pieces` each built component's `lightmap` and `sunShadow` or `sunIrrelevant`
as above, `textures` the atlases' records (keys `build-<n>`, each with its texture's `name`), whose files are served
from `base` (`/cache-builds/<buildId>/`). 404: a quick Build, one that relit nothing, or no package. A relit atlas is
the map's own texture written again (lightmap_writer.py), so it carries the map's texture's name. The package
summary of `/projects/<id>/build.json` says `light: true` for such a Build.

The page asks for it once the Game look has been on, with a project open whose last package has it, on its map
([build_light.js](../tools/viewer/web/build_light.js)), and packs its atlases with the map's, one carrying a map
texture's name in that texture's place ([baked_light.js](../tools/viewer/web/baked_light.js) `setBuild`). A piece is as
built where its record now is the one `asBuilt` has, numbers within a thousandth and its flags, prefab, partner and
recipe left aside ([build_light_rules.js](../tools/viewer/web/build_light_rules.js) `sameRecord`); records are matched
by the groups' keys (`orig|<package>|<level>|<actor>`, `added|<actor>`). Each lightmapped piece as built is marked 5
to 7 (1 to 3 plus 4) and lit by: one of the map's left where the map has it, its own component's record in `pieces`
where the Build relit it, else the map's; a moved original or an added piece, its built component's record (none:
lit live). A piece changed since is lit live, and so are the pieces a light changed since reaches: its bake's pieces
(`bakedInto`) for one of the map's, and every piece its sphere meets where it stands now and where it stood as built.
Such a light's record carries `sinceBuild`, and lighting.js draws it live on the pieces as built; every other static
light is in their lightmaps (its fourth texel's third value). A placed model is lit by it part by part where it is as
built (section 26.6, 18 December 2026); another made piece (drawn whole from its numbers) and a cover block stay live.
View options says, under the look, "Lit by the Build of <time> · <n> pieces changed since" (or "nothing changed
since"), in the Game look.

## 12. A light's light function in the export (export 46)

A light record whose component's `Function` names a `LightFunction` with a `SourceMaterial` (the material the game draws
on the light) carries `lightFunction` ([light_functions.py](../tools/viewer/light_functions.py); F-232):
`{material, program, moves}`. `program` is section 9's form sliced from the material's `FLightFunctionPixelShader`
(`shader_slice.slice_light_function`) with no inputs and no textures, and one output, `light`: the factor (r, g, b)
the game multiplies the light by, its constants that move with time worked out at the time asked for. The engine's
`LightFunctionParameters` are taken as (1, 1): the colour's mean (the shader's own 0.333 a channel), and no fade by
distance. `moves` says whether a constant moves with time. A light function with no material changes nothing and gives
none; one that reads where the light falls (a pattern projected from the light), whose material is in another package
or is an instance, gives none and is named in the diagnostics ("Drawn steady"). The page sets each such light to its
colour times the factor at its own clock each frame of the Game look ([lighting.js](../tools/viewer/web/lighting.js)
`flicker`, [material_program.js](../tools/viewer/web/material_program.js) `lightFunctionAt`); the Neutral look draws no
map light.

## 13. The map's decals in the export (export 47)

`scene.json`'s `decals` ([decals.py](../tools/viewer/decals.py) `records`, on the reader
[decal_records.py](../tools/upk/decal_records.py); F-210, F-211): each DecalComponent of a DecalActor or
DecalActorMovable of the persistent level that the game stored triangles for (an archetype's component has none and is
left out). A streamed level's are in its layer (`streams[<name>].decals`, each with `layer: "stream"` and `stream`); a
preview's patch has none. The editor does not draw them yet (a later stage), and a Build leaves every decal where
the map has it (KNOWN-BUGS.md KB-3). A record:

- `id` (`<actor index>:<component index>`, as a piece's), `actor` (its path, `TheWorld.PersistentLevel.DecalActor_<n>`),
  `component`, `actorClass`, `sourcePackage`, `layer` (`base`; `stream` with `stream` for a streamed level's);
- `location` and `rotation`: the actor's (game units, a rotator), the decal's place; `hidden`: the actor's bHidden or
  the component's HiddenGame; `listed`: whether the actor is in the level's actor list (true where it can't be read),
  which a Build's clear takes it out of with the Pieces part (outside the play area's box it stays where the clear keeps
  the outside: `native_copy.CLEAR_PARTS`, `KEEP_OUTSIDE`, by the actor's location);
- `prefab`: the prefab instance that placed the actor, or null; `liesOn`: the piece (an object `id`) its largest part
  lies on, or null;
- `material`: the decal material's key in `materials` (exported as any piece's, its program refused where the slice
  can't follow it: F-212), or null;
- `size`: `width` and `height` (game units, across the decal's tangent and binormal; the actor's DrawScale does not
  size it), `nearPlane` and `farPlane` (how far along its normal it reaches, from its place), `tile` and `offset` ([x,
  y]), `decalRotation` (degrees), `blendRange` ([x, y] degrees: fully drawn on a surface up to x off its normal, none
  past y), `depthBias`: the component's members (or its archetype's) over Default__DecalComponent's;
- `frame`: `location`, `tangent`, `binormal` and `normal` in game axes: the actor's place and its -Y, Z and -X axes
  (the decal looks along its +X);
- `mesh`: `{url, vertices, triangles, box: {min, max}}` or null: a glb file beside the scene of all its parts'
  triangles in the world (the map's pose of each receiver), in the mesh axes a piece's are (x, z, y), drawn with the
  identity matrix. Its POSITION, NORMAL (the surface's), TANGENT (the decal's own frame on the surface: the way its
  texture's u grows; w the binormal's side, written as a piece's are), TEXCOORD_0 (the decal's texture coordinates: 0
  to 1 inside its box) and TEXCOORD_1 (its blend by the surface's angle, 0 to 1, and its depth along its normal, game
  units), as the game's decal vertex shader makes them (decal_records.coordinates). One primitive, slot 0.
- `receivers`: its parts, one for each surface the game stored triangles on, in the mesh's index order: `piece` (the
  receiving piece's object `id`), `actor`, `component`, `triangles`, `first` and `count` (the part's range of the index
  buffer, in indices) and `area` (its triangles' area, square units). A part on a piece the export could not read is
  left out, with a diagnostic.

The game draws each part with the surface it was stored for, where the map has that surface; what a part does when its
piece is moved, hidden or broken is still to be checked in the game.

## 14. The map's fully occupied tiles in the export (export 51)

`tactical.fullTiles`: the tiles of the map's own bake that a piece fills, read from the world data's first store, the
static flags (`scene_metadata.saved_full_tiles`): a tile whose flags hold OCCUPIED (0x8000) without PARTLY (0x10000),
so something that counts for occupancy meets the tile's middle (research/native/cover-build.md, section 2, item 7).
They are runs up a column, `[[x, y, z0, z1]]`, z0 to z1 both full, sorted, in the game's tile indices (those of
`tactical.floorTiles`). Absent before export 51, and where the store does not read (with a diagnostic).

The game gives no floor to a tile that is full or whose tile above is (F-71). The compiler (`ladders.full_tiles`,
`floor_edits.added_floors`) blocks a flat piece's tile so, less the tiles a deleted or moved piece of the map, or one
whose flags change, stood on (the map's flags are stale there), and none on a map whose pieces are cleared; it warns
`floor-headroom` for a copy, a piece the project's flags make floor or an invisible floor, and `slab-headroom` for a
made floor or roof. web/ladders.js `fullTiles` and `addedFloors` are the page's twin (tests/added_floor_cases.json).

## 15. A piece listed with its building's floor (project schema 11)

`hidesWithFloor: true` on an override or an added record (a copy of a piece; never a cover block, a floor or a light)
asks the Build to list the piece with the building floor it stands in though it collides with nothing (F-148): the
game hides a listed piece with its floor through its floor component, which needs no collision, and the game editor's
own rule lists only pieces that collide. Absent: as the map has it. Schema 1 to 10 read as they are. The page sets it
from the Flags group (flags_panel.js), keeps it as a piece's state (piece_records.js: copy, paste and prefabs carry it,
prefab schema unchanged, an optional field) and draws the cutaway with it (floor_listings.js).

The compiler (FloorEdits) hands the Build `floorListings: [{target, name, box}]` for one of the map's pieces where it
stands, and a copy's `hidesWithFloor: true` for a moved or added one (native_split makes such a copy in the map). The
Build (native_copy.edit_buildings) puts those pieces through `buildings.rule` without its collision test in the
buildings it makes and edits, and appends their entries in the map's other buildings (`list_forced`); the manifest's
`nativeCopies.forcedListings` says where: `[{piece, building, floors: [[floor, CutdownFloor]]}]`.

## 16. A prop's broken looks in the export (export 52)

A destructible prop's (`XComDestructibleActor`'s: doors and collectibles are left out) `destruction` record gains
`states`, the looks of its damaged and destroyed states, read by [prop_looks.py](../tools/viewer/prop_looks.py) from
the actor's own events (its archetype's where it saves none; findings register F-260):
`{damaged?: state, destroyed?: state}`, one for each list that has events, where a state is
`{look, blast, burns, remoteEvents}` and, by its look:

- `look: "mesh"`: a mesh swap. `mesh` is the swap mesh's key in `meshes` (written as any piece's, `mesh-<key>.glb`;
  null for a mesh in another package, which the page can't draw), `meshName` its path, `collisionOff` whether the swap
  turns the piece's collision off, `materials` a key for each drawn section: the component's material overrides where
  the swap keeps them (`OVERRIDE_Keep`), else the swap mesh's own.
- `look: "material"`: a material swap. `materials` are the component's with the swaps made, a key for each drawn
  section of its own mesh.
- `look: "gone"`: the piece is taken away (a `Hide`, or a swap to no mesh).
- `look: null`: nothing changes how it looks (a car's damaged state burns).

`blast` is whether the state's actions include a radial blast, `burns` damage over time, and `remoteEvents` the names
of the Kismet remote events they fire. A piece of a streamed or inherited package carries none. Each Long War patch
level that adds destruction events at load says which archetypes its script picks pieces by
(`streams[<name>].destructionArchetypes`, short names; `[]` for a level that adds none). Absent before export 52.

## 17. A prop built already broken (project schema 12, prefab schema 6)

(A placed model takes `state: "destroyed"` too since stage B3, project schema 24 and prefab schema 12 grown in place:
built as its asset's wreck alone, or as nothing; section 26.7 and 27h.)

`state: "damaged" | "destroyed"` on an override (with no pose, alone, with flags or with a pose) or on an added copy
of a piece asks the Build to build the prop in that state: the state's look (export 52, section 16) written on the
piece, its events emptied (built damaged its damaged events, built destroyed both lists), its tiles worked out again
(the broken props plan, S21). Absent: whole, as the map has it. Schema 1 to 11 read as they are; a prefab's piece may
carry it from prefab schema 6 (prefabs.py checks the word; an editor of before it says the prefab is newer). The
page's validators (project.js `validOverride`, `validAdded`) take it with no pose, never with a light, effect, sound,
spawn, box, blasts or made numbers.

The compiler ([state_edits.py](../tools/editor/state_edits.py)) builds a state the piece has a mesh or material look
for; one it has no look for, or whose look is gone (Delete does that), is noted (`state-left-out`) and the piece is
built whole. It hands the Build `pieceStates: [{name, target, state}]` (the native edit's `[{name, state}]`) for one of
the map's pieces where it stands, and a copy's `state` for a moved or added one. It warns `state-remote-event` where
the emptied events fire a Kismet remote event, `mission-linked` where the map's Kismet names a piece built broken
where it stands, and notes `state-patch-events` where a Long War patch level adds destruction events to the piece's
archetype as the map loads, and `prop-broken` for each piece built so.

A car or van takes one state on the whole (the plan's decision 6): its members' records' highest. Each member is
built by its own looks: one with that state's look is built so, one whose look is gone is taken out (deleted where it
stands; left out of a move, its original deleted; left out of a copy), and its glass (the body's `HidingPartner`, a
fracturing piece) is broken out when the whole is destroyed, so its core stays whole and a van's building follows its
cab (S22). The glass's entry in `pieceStates`, or a copy's `state` on it, is the Build's `glass_out`: every fragment
painted out. A vehicle with no part that has the state's look is noted (`state-left-out`) and built whole.

## 18. The editor log (log version 1)

The editor server keeps one file per start, `editor-<YYYYMMDD-HHMMSS>.jsonl` in the logs folder (`logs` beside the
settings file; `serve --logs <folder>`, `--no-log`). It keeps the last 20, none older than 30 days and at most 200 MB
together; a file stops at 50 MB, after which only `session`, `job`, `error`, `mark`, `detail` and `capped` lines are
written. [editor_log.py](../tools/viewer/editor_log.py) writes it, behind one lock; every text goes through the folder
scrubber as it is written ([folder_scrub.py](../tools/viewer/folder_scrub.py)): the settings' folders become
`<projects>`, `<builds>`, `<cache>`, `<game>`, `<install>`, `<udk>`, `<lab>`, `<prefabs>`, the folder beside the
settings file `<workshop>`, the editor's folder `<editor>`, the logs folder `<logs>`, any other folder `<folder>`.

Each line is one JSON object: `t` (local time to the millisecond), `ms` (milliseconds since the session began; a page
event from before is negative), `src` (`server` or `page`), `tab` (the page's tab, an id it makes as it loads), `kind`,
then the kind's fields. A duration is `took`, in milliseconds; a job's is `seconds`. Code reads the kind and the
fields, never the words.

What the server writes:

| Kind | Fields |
| --- | --- |
| `session` | `logVersion`, `version`, `python`, `os`, `cpus`, `memoryMb`, `utcOffsetMinutes`, `port`, `main`, `editor` (release or repository), `game` (lwr, longwar, ew), `exported` (maps in the cache) |
| `job` | `job` (export, library scan, cache everything, build, play, settings, asset import), `state` (started, then its end: ready, built, done, failed, cancelled, ended, changed), and its own: a map, a project and variant, `quick`, `origin`, `attempt`, `seconds`, a build's `stages` [{stage, seconds}], `error`, `exitCode` |
| `request` | `method`, `route` (the path, without its query), `status`, `took`, `bytes`, `error` (a refusal's words): a request that is not a GET or HEAD, failed, or took 500 ms or more; with Record in detail, every one. The page's own posts of the log are left out |
| `requests` | Once a minute: `seconds`, `routes` {`<method> /<first part>`: {n, ms}} of the reads not written one by one (the page's own files by kind: `GET /*.js`), the server's `memoryMb` and `cpuSeconds` |
| `error` | `where` (server: a route's failure, with its `route`; thread: a thread's, with its `thread`; log: the page's lost events), `words`, `stack` |
| `console` | `stream` (out, err), `words`: a line the server printed |
| `detail` | `on`: Record in detail switched |
| `mark` | `why` (bug report), `file`, `parts`: a bug report saved |
| `asset` | `do` (upload, upload cancel, import, save, rename, save as new, duplicate, favourite, unfavourite, delete, restore, offer), `assetKind`, `id` (or `upload`), `name`, `revision`, and its own (sections 27a and 27c; an agent's offer says `by: agent` and the `proposal` it was reviewed as): a write to the user's assets |
| `capped` | `words`: the file reached its cap |

What the page sends (POST /log {tab, events: [{kind, at (its Date.now()), ...}], lost}; at most 500 events and 1 MB a
post; another kind is dropped and counted; texts are cut to 8,000 characters):

| Kind | Fields |
| --- | --- |
| `page` | `browser`, `gpu`, `gpuVendor`, `webgl2`, `maxTexture`, `compressedTextures`, `screen`, `window`, `pixelRatio`, `memoryGb`, `cpus`, `address` (the page's query) |
| `open` | `what` (map, prefab builder, prefab, project), `name`, `took` (map and saved project from the page's start), `steps` [{step, took}], `counts`, `files` {n, bytes, took, slowest: [{route, took}]}, `look`. A saved project has one combined event including `map`, `baseCounts`, `revision`, `schema`, `readMs` (overlaps layout), `early` (eligible before assembly) and `deferred` (components). An unsuccessful project read can give a map event with `projectFallback` and `readMs`. Earlier pages emitted separate map and project events. |
| `save` | `what` (project, prefab), `name`, `revision`, `took`, `as` (new, replace, rename) |
| `edit` | `step` (an undo step's name: its `label`, or Move, Rotate, Scale, Align, Reset pose for the gizmo's own), `count` (the things picked), `do` (undo, redo; absent for a new step) |
| `select` | `count`, `kinds` {kind: n}: the selection, joined over half a second |
| `view` | `view`, `look`, `tool`, `floors`: what changed |
| `window` | `name` (the dialog's id), `open` |
| `slow` | `step` (a busy step's words, or `edit hub: <run>`), `took`, `parts` [{name, took}] (an edit hub run's slow refreshes) |
| `freeze` | `took`, `during` (the busy step or the open under way, else the last thing done), `by` (frames: a gap between frames, where the browser has no long tasks) |
| `frames` | `frames`, `cpu` and `gap` {mean, p95, worst} in ms, `calls`, `triangles`, `programs`, `textures`, `geometries`, `heapMb`, `canvas`, `pixelRatio`, `look`, `view`, `shadows`, `camera` |
| `notice` | `words`: what the hint line told the user, or with `where: banner` the banner under the header |
| `error` | `where` (page, promise, console, webgl), `words`, `stack` |

Save a bug report ([bug_report.py](../tools/viewer/bug_report.py)) zips `README.txt`, `what-happened.txt`,
`report.json` (`editorVersion`, `madeAt`, `project`, `parts`, `files`, `build`, `leftOut`, `trimmed`), `logs/` (this
session's file and the one before, a long one cut to its first line and its newest part), `setup.json` (`settings`,
`checks`), `project/` (the project as saved, `draft.json`) and `build/` (builds.py `report_files`), under 9.5 MB.

## 19. A piece sized or mirrored (project schema 14, prefab schema 7)

`sizeBy: [x, y, z]` on an override of one of the map's pieces (with a pose, or alone: the piece where the map has it)
or on an added copy of a piece asks the Build to build the actor at that multiple of its own scale (the size tool
plan). The three values are finite and none is zero; they are in the actor's own axes (its rotator's X forward, Y
right and Z up) and apply once, at the actor, over all its components. The built actor's `DrawScale3D` is the
donor's times them, axis by axis (the property written where only the archetype has it); its `DrawScale`, its
components' own scales, rotations and offsets stay as they are. Each component is then placed at
T(location) · R(rotation) · diag(DrawScale · DrawScale3D · sizeBy) · its component transform. A negative value
mirrors that axis: a piece mirrored across any plane is a proper rotation and one axis of its multiplier negated
(with F the reflection, A the pose, D a flip of one of the actor's own axes and K the multiplier,
F·A·K = (F·A·D)·(D·K)), so a pose is always a rotation and a mirror needs no shear. Absent, or 1 on each axis: the
donor's scale. Saved to 1/1,000,000.

It is never on a cover block, a light, an effect, a sound, a spawn point, a box or a piece made from numbers: those
keep their own sizes, and the Mirror command mirrors them in their numbers. The page's validators (project.js
`validOverride`, `validAdded`) take it on a copy of a piece and on an override of a map's piece; prefabs.py checks a
prefab piece's. Schema 1 to 13 read as they are; an editor of before schema 14 refuses the project rather than
build the old size. The page holds the multiplier beside a piece's matrix (its root's `userData.sizeBy`) and writes
it only where it is not 1 on each axis.

The compiler ([compiler.py](../tools/editor/compiler.py) `size_checked`, `override`, `add`) reads it on an override
(with a pose, or alone) and on an added copy of a piece. A value that is not three finite numbers none of which is
zero is the error `size`, and a size on a record of a kind that takes none (a light, an effect, sound or lens flare,
a spawn point or box, a mission object, a cover block, a piece made from numbers) the error `size-kind`: either leaves
the record out. 1 on each axis is no size: an override with nothing else is noted `unchanged`. A deleted piece's size
is noted (`size-deleted`). A changed original with a size is built as a copy and an exact hide, as a moved one is,
and every copy with one carries it on the native edit's `copies` lane as `sizeBy` (the spec's `sizes`, one a copy,
null for none; `native_split`): no lane of its own. Every box the compiler works out (the copy's `box`, the floor it
gives or is listed with, the lights near it) is its mesh's bounds through T · R · diag(scale · sizeBy) · C
([compiler_tables.py](../tools/editor/compiler_tables.py) `world_box`), and the lights a piece owns follow it by its
full move M = A(pose) · K · A(source)⁻¹ (`full_move`): their place is M times theirs, their frame stays a rotation
(its X axis where M takes it, its Z as near M's as square to that; light_edits.py `moved_light_pose`), their radius
their own. An assembly's parts go as one when their full moves agree (a car sized whole about one point), else each
is built on its own with the `assembly-split` warning. A ladder's ends are checked at its height times the Z
multiplier, its reach along its facing and its lift unscaled (the Build sizes a ladder on its mesh component); the
page's end marks count them the same (ladders.js `ladderHeight` with the size). The prefab test stage carries the field (prefab_stage.py `PIECE_FIELDS`). The pose rule of ladders, doors,
cars, vans and fracturing pieces (`grid_move`, `nearest_grid_pose`, the page's poserule.js) takes the size: a mirror
keeps the grid when M keeps up up and maps the tile grid onto itself (quarter turns, mirrors across tile lines or tile
middles), any other size never does, and the `off-grid` warning then names no nearest pose. A sized piece that collides
and gives cover, whose box ends more than 32 and less than 56 units into a tile across, has the warning `cover-gap`
(`cover_gaps`, the game's tile rebuild as research/native/cover-build.md has it): the game fills that tile and the tile
beyond finds no cover from it. A copy sized unevenly (its factors' sizes differ, signs aside) whose mesh's simple
collision has a box, sphere or capsule, on a component and actor that collide, is marked `collisionLost` in its copy's
section (native_copy.py `collision_lost`, collision.py `shape_counts`), and the Build says it in its log as a warning
(build.py `size_record`): the game cannot size those shapes unevenly and gives the piece no collision at all.

The Build ([native_copy.py](../tools/bake/native_copy.py)) writes the clone's DrawScale3D (`clone_assembly`,
`sized_scale`) and reads it back from the written map (`check_sizes`); the copy's section of the record gives its
`sizeBy` and `drawScale3D`. A ladder is the exception (`mesh_sized`): Long War's map patches set every ladder of the
map's kinds to DrawScale3D (1, 1, 1.001) when the battle loads, so a ladder's size goes on its mesh components'
Scale3D (each its own times the multiplier, `mesh_scale`; only where every one stands at the actor, untranslated and
unturned, as the map's ladders do), its DrawScale3D stays the donor's, and the section gives `meshScale3D` (each
component's clone by name) beside it. The transform is the same; the game takes the climb's points through the
unscaled actor (F-322). A ladder sized taller or shorter also gets the climb's half loops for its new height, since
the climb moves the unit by its animations alone and sets it at the end after them (F-325). `ladder_loops` takes its
donor's nominal height (LoopAnimations + 3 storeys of 64) times the Z multiplier. Of the whole storeys either side,
it takes the one nearer the copy's climb (the compiler's `ladder` ends: top tile's level minus foot tile's,
`ladder_climb`), else the nearer one. It writes that minus 3, never under 0, read back by `check_sizes`;
`loopAnimations` is in the section. What goes with a copy goes by the same full move (`carried`): its box and seeds
(`piece_box`, `assembly_box`), the lights its lightmap may list (`extra_lights`, native_lights.py
`copy_registrations`), a prop's state box (prop_state.py `state_box`), a fracturing copy's fragment columns (each
column's box the box of its carried box, a box still under quarter turns and mirrors across world planes, the
fragment indices kept: frac_columns.py `move_columns`, `same_move`), its saved fragment heights (z · s + d,
`height_carry`; the minimum and maximum swapped by a mirror upside down), its carried effects' places (not their
size: `moved_pose`), a van's building and floor volumes (`moved_volume`: each laid over its brush's corners carried, a
box still under quarter turns and mirrors, its scales positive; a size that slants a box off the volume's own axes
gives the box in those axes that holds it), the part of its own it lists in AffectedChildren (`copy_children`: the
part's copy standing where the move takes the part's original), the building floor it is listed in
(`edit_floor_caches`, buildings.py `piece_box`), the diagonal cover it carries (`diagonal_candidates`). What reads the built map
(tile_world.py, shadows.py, relight.py, lightmap_texels.py) reads the clone's own scale, a mirrored one by its
determinant's sign, as for the game's own mirrored pieces.

A blast's place and reach (`blasts` on an override or a copy of a fracturing piece, E6) are in the piece's mesh's
frame, in its vertices' units: neither the actor's scale, its component's transform nor its size enters them, so a
piece sized or mirrored keeps the fragments its blasts knock out (made_blasts.py `hidden_at` against
`fragment_centres`, as the page's made_breaking.js `knockedOut` reads them).

## 20. An invisible ladder (project schema 15, prefab schema 9)

An added record (a project's `added`, a prefab's `pieces`) of `template` `{kind: "ladder", version: 1}` and `ladder`
`{type, height}` is an invisible ladder: a climb between two floors with no ladder to see (the invisible ladder plan).
`type` is `ladder`, `pipe` or `lift`, the animation the soldier climbs with (the game's ladder, drain pipe or alien
lift: the built ladder's `eType`). `height` is in units, over 0 and up to 2048 (the compiler warns under 64,
`ladder-short`). `location` is the point on its foot floor the climb's ends are counted from, `rotation` `[0, yaw,
0]` the way the soldier faces while climbing, toward the top (a pitch or roll is built as 0, with a note). It has no
`from`, `components`, `cover`, `light`, `flags`, `sizeBy`, `prefab`, `partner` or `tinted`; any other key is refused.
Its output name is `<template name>_copy<serial>` like a cover block's.

The game reads its height as `height` + 32 (its box mesh stands 30 over it, the bounds grown by 1 each way:
[ladders.py](../tools/viewer/ladders.py) `PATH_OVER`, `path_height`; web/ladders.js `pathHeight`), and its ends are
a ladder's (`ladders.ends` with that height): the foot tile, and the top tile or the one under it (only from level
1 up, as the game's link step looks), each with floor.
The compiler checks them as a ladder copy's ([ladder_edits.py](../tools/editor/ladder_edits.py),
[floor_edits.py](../tools/editor/floor_edits.py) `ladder_ends`: `ladder-climb`, `ladder-new-floor`) and gives the
spec's `ladders` object (`name, type, version, location, rotation, height, climb, ends`), the native edit's
`hiddenLadders` lane. The Build makes a hidden `XComLadder` with its collision off on a box mesh of its height,
with no scale, and writes its `LoopAnimations` from its climb: the storeys from its foot tile to its top tile, less
3, or less 2 where either of the game's two lines at the top meets a parapet (not for the lift, whose ride has no
get-off over one), looked for in the written map without its backdrops
([hidden_ladders.py](../tools/bake/hidden_ladders.py); native_copy.py `ladder_parapets`; the manifest's
`hiddenLadders` and `ladderParapets`). The game's own ladders fit that count best
([ladder-census-2026-12-05.md](evidence/ladder-census-2026-12-05.md)).

## 21. A patch level's script in the export (export 59)

Each Long War patch level's script, taken apart into the changes it makes, so the Patches view can list, explain and
switch them without a reader of packages (the patch levels plan, Part B; findings register F-366 to F-372). The one
reader is [patch_script.py](../tools/viewer/patch_script.py) (`read`), which the export calls for every stream of
kind `lwr` and the census tool [audit_patches.py](../tools/upk/audit_patches.py) runs over an install.

**The action table.** [patch_actions.json](../tools/viewer/patch_actions.json) says what each sequence op class of the
patch levels does, read from its UnrealScript (Part A's A1): `{about: [lines], classes: {<class>: entry}}`, 66
classes. An entry has `role` (`event`: starts a run; `flow`: moves the run or a value on and changes nothing in the
world; `chooser`: fills a variable with actors; `action`: changes the world; `latent`: waits or streams;
`condition`: takes one output of several by a test), `source` (the script package), `native` (its body is the
engine's), `title`, `inputs` and `outputs` (the link names by index), `links` (by LinkDesc: `type`, the `member`
it is copied to and from, `writes`), `members` (`type`, `default`, `enum` names in order). A chooser also has `by` (a
kind; or `{member, <enum name>: kind}`; or `{fields: {member: kind}, none}`), `filter`, `volume`, `volumeLink`,
`touch`, `over`, `result`, `count`, `appends`, `first`, `keeps`; an action `acts` (`link` and `member`, or `self`: it
chooses its own actors by a chooser's fields beside it, or `location`; `else`: what it takes when both are empty),
`classes`, `values`, `valueLinks`, `names`, `knownEnd`, `words`, `wordsBy` (`{member, <value>: words}`); a flow op
`access` (an Access Object List's links and inputs: `random` 0, `first` 1, `last` 2, `at` 3), `loop` (a For Loop's
`body` and `done` outputs and its links), `reads`, `random`. Its `about` lines say each field in full.

**The record.** `streams[<name>].script` is `null` for a level with no sequence op (ten of the install's 90), else:

| Field | What it is |
| --- | --- |
| `event` | The path under the persistent level (`Main_Sequence.SeqEvent_LevelLoaded_0`) of the event the script runs from: the one enabled event, else its Level Loaded event, else its first; null with none. |
| `enabled` | That event's `bEnabled` as saved. |
| `events` | The paths of every enabled event: the script off is each of them switched off (two in `patch_abductor_farm`, one elsewhere). |
| `whole` | True where the script is not taken apart: one change, on or off as a whole. |
| `why` | Why it is whole, the first of `unread`, `events`, `unknown-op`, `latent`, `condition`, `flow`; null where it comes apart. |
| `changes` | The changes, in the order the script reaches their first op (its links from the event, then the package's order). Listed under a whole script too, for what they say. |
| `left` | `[{op, class, reached}]`: the ops in no change (the events left out): logs, latent ops and conditions, ops nothing reaches (`reached: false`), an op of a class the table lacks. |

A change:

| Field | What it is |
| --- | --- |
| `id` | Its action op's short name (`SeqAct_SetLOSBlocking_0`), the same in every export of the file: what a project names it by. |
| `action` | Its action's class less `SeqAct_` (the table's row is `SeqAct_<action>`). |
| `values` | The action's own settings as it saves them, and the member its words follow (`wordsBy`) where it saves none (the table's default): objects by their last name, `"level actor"` for one of the level's own; `"link <desc>"` for a value link (a constant, or `"computed"` where an op writes it); `also`: `[{action, values}]` for the other actions of the change. |
| `selects` | The choosers that fill what it acts on: `{op, by, value | fields, area, touch, self, pick}` (below). |
| `uses` | Choosers among its ops that feed something other than its target (a volume chosen as the script runs). |
| `names` | The level's own actors (not volumes) its ops name, short names: a block a destruction event destroys (rule 1 of the plan's section 4). |
| `areas` | The level's own volumes its ops name, short names: a chooser's volume (rule 2). |
| `ops` | Every op of its run, in the order the script reaches them: the panel's steps. |
| `outside` | The choosers that feed it but stand before a fork or on another branch, so stay in the script when it is cut (`patch_bar`'s first Get All Actors). |
| `entry` | `[{from, output, link, to}]`: every link into it, `from` the op, `output` the index of its output, `link` the index in that output's saved Links (a link with no LinkedOp counts), `to` the op entered. A change the event starts has three (the event's three outputs); like branches of one fork taken as one change have one a branch, each with its own `to`. `[]` where it has no one way in (only under a whole script). |
| `next` | `[{op, input}]`: where it leads out to, sorted; `[]` where it ends its branch; several where its last op forks. |
| `comment` | The author's ObjComment of its first op that has one, else null. |
| `knownEnd` | False where what an action leaves can't be told without playing (Explode It): the change is listed and switched, its targets not counted. |
| `words` | The table's key for what it does (its `words`, or `wordsBy`'s for the value): the page's sentence. |
| `merged` | How many changes it was made of (1: one). |

A select's `by` is `name`, `archetype`, `class`, `layer`, `tag`, `all` (every actor), `filter` (several at once:
`fields` `{class?, archetype?, layer?, tag?}`, each to match), or an action's own kind (`collectible`, `narrative`,
`prefab`, `children`); `value` is the name it takes (`class` with fixed classes: a list), compared without case as the
game compares names. A volume chooser has `area` (the volume's short name, `"chosen"` where an op hands it the volume
as the script runs, null where it names none: it chooses nothing) and `touch` (`encompasses`: the actor's location
inside the volume's brush box, `rebuildSpheres[].box`; `overlaps`: the actor's box meeting it; F-369). `self: true`
marks an action that chooses its own actors. `pick` says how much of what it finds the change acts on: `all` (the
list handed to the action, or a For Loop over it), `one` (a chooser that keeps its first match: by name, by one
archetype), or one actor of the list by an Access Object List: `first` and `last` (the first or last in the game's
order of actors, which the export can't tell: "one of N"), `random`, `index` (a fixed index), and `mixed` where the
list is read more than one way. A chooser looks at every actor of every level loaded: the map's, each stream's, a
mission's level's.

**The rule** (the plan's B1 with Part A's amendments, F-366 to F-368). The walk takes the ops of the persistent
level's Main_Sequence, each output's and each link's index kept, and starts at the one enabled event. A change is one
action with the flow ops and choosers that fill the variables it reads, followed back by their variable links; actions
whose such ops meet are one change, and an action on the way from a For Loop's body back to the loop is the loop's.
Its run is the ops that lead to its actions through those alone (a log standing on the way among them), less a chooser
at its start that also leads out of it. Changes that follow each other on a branch, of one action class with equal
values, are one; so are changes entered by links of one output of one op that each end their branch and do the same.
The script is whole where it can't be cut by that rule: an op that doesn't read (`unread`), more or fewer than one
enabled event (`events`), an op class the table lacks (`unknown-op`), a latent op or a condition reached
(`latent`, `condition`), and `flow`: an op outside Main_Sequence, a link to no op of it or to an input its op lacks,
an output switched off or delayed, a change entered from two ops or left from two of its ops, an op in two changes'
runs. Over the install's 90 patch levels: 80 scripts, 227 changes listed (189 ending their branch, 38 with a next),
75 scripts taken apart into 206 of them and 5 whole, whose 21 are listed for what they say (latent 4:
`patch_deepwoods`, `patch_forest_trench`, `patch_hide_randomized_objects`, `patch_marshlands`; events 1:
`patch_abductor_farm`).

**Cutting a change** (Part E; [kismet_skip.py](../tools/bake/kismet_skip.py) `skip`, run by `stream_copy.py --script`)
takes each `entry` link to the change's `next`: the link's LinkedOp written None where `next` is empty (its
InputLinkIdx kept, a None link being no link to the engine, F-368, and to every reader here: `kismet_talk.read_level`,
`kismet_links.py`, `patch_script.walk`), pointed at the first `next` with its input where there is one (both fields in
place: the op checked to be in the same sequence and the input under its count), and one link more on that output for
each of the others (the output's Links and the op's OutputLinks grown). An op is never `bDisabled`, and an Access
Object List's object list link is never emptied. Two cut changes that follow each other are one edit (the compiler
folds them, section 22): the head's entry leads to the last one's next. A script off is each of its `events` switched
off (`bEnabled` false). The copy is read back (`verify`): each written link as asked, no op of a cut change reached
from the events, every other op the source reached still reached, the same events, and every other op and property of
the sequence as it was. The census (`audit_patches.py --cut <scratch>`) cuts every change of the install that comes
apart alone and switches every script off, each read back: over the 90 levels, 80 scripts off and 206 changes cut
(169 ending their branch, 21 with one next, 16 with a fork after), every one read back; of the 21 under a whole script,
20 cut alone read back too (listed, not switchable: rule 4) and one has no way in.

**What a chooser matches on the page.** `classParents` (export 59) is `{class: [actor class]}` for each class a
`by: class` select or a filter's `class` field names (`patch_script.chooser_classes`), the classes of the export's
actors that are it or descend from it, as the script's IsA takes them: the actors of the map's and every stream's
records (`objects`, `lights`, `effects`, `sounds`, `flares`, `spawns`, `decals`, `missionObjects`) and the rebuild
volumes. The class tree is the install's script packages' (the supers their export tables give: tools/upk/schema.py),
read once an export where some level chooses by class; a class they don't declare is only itself. `{}` for a level
with no such chooser. Every record of those lists carries what a chooser filters by (`export.chooser_fields`):

- `actor` (its path; a `name` chooser compares its last part) and `actorClass`, as before;
- `archetype`: its archetype's path (a piece's always, `"None"` for none; a light's, effect's, sound's, flare's or
  decal's since export 59, only where it has one; a spawn point's and mission object's, the short name or null); an
  `archetype` chooser compares its last part;
- `editorLayers`: its Layer's names, split at commas (a piece's always; a light's, effect's, sound's, flare's, decal's,
  spawn point's or mission object's since export 59, only where it has one); a `layer` chooser compares the whole
  Layer, which is the names joined with `,` (so over the install's 209 maps);
- `tag` (export 59): its Tag (its own, else its archetype's) where that is not its class's name (an actor that saves
  none has its class's name, as `native_spawns.grown_tag` reads it); a spawn point's and mission object's keep their
  own reading (the effective Tag or null). A `tag` chooser compares `tag`, or the class's name where it is absent.

Absent before export 59.

## 22. A Long War patch level edited (project schema 19)

The Patches view edits Long War's patch levels (the patch levels plan, Part D). Everything is made in the variant's
own copy of the level (`<level>_<variant>.upk`, as a mission level's moved objects are: section 4's `overrides[]` in a
stream); the game's file and the other maps that stream the level are never changed.

**The records.** A piece or ladder of a level of kind `lwr` moved (`location`, `rotation`) or deleted (`deleted:
true`) is an override naming it (`level: "stream"`, `package` the level); a rework area placed and sized is `{ target,
"area": { centre, radius } }` (the cube the battle reworks: `centre` ± `radius` on every axis; `0 < radius <= 65536`,
`project.js validArea`, `projects.py valid_area`), deleted `{ target, "deleted": true }`; a level switched off is
`patches[<level>].off`. A part is never sized (decision D7) and a level's lights are not parts (decision D10): a
record naming a light, sizing a part or naming none of the level's parts is an error in the patch's words
(`stream-actor`, `size-kind`). The page carries a record it cannot take unchanged, as any. A level's script off is
`patches[<level>].script: false`, a change of it off an id in `patches[<level>].skip` (Part E); a script read as one
(section 21's `whole`) is switched as a whole only (rule 4).

**The compiler** ([patch_edits.py](../tools/editor/patch_edits.py) `PatchEdits`, a family of compiler.py): it takes
the overrides of a Long War level before the lights (an effect's record goes to the effects first); `patches_mark`
checks the project's `patches` against the export (a level or change it lacks: note `patch-unknown`); a move is a
`streamMoves` row of `kind: "patch"`, a delete a `streamHides` name, an area a `streamAreas` row; the rules of the
plan's section 4: a deleted part a change names, or an area a change chooses by, hands that change on as a skip
(`streamScripts`) with a note (`patch-needs`) (rules 1, 2), but a change whose `names` hold other parts of the level
the project keeps, and that loses no area, keeps running for them and does nothing for the deleted ones (a note
`patch-needs-kept`: as played in EXP-141, the kept block went with its dumpster and the deleted block's dumpster
destroyed brought no warning); a change cut by a deleted area with parts kept is warned of (`patch-needs-kept`: cut
whole, it no longer runs for them either, so a block its dumpster's destruction took stays, EXP-137; delete them too,
or reset what was deleted); the page's twin is `patch_rules.js` `needs` and `runsFor`; a kept piece that an
area covered as exported and none covers now is warned of with its tiles (`patch-area-needed`, rule 3); a level off
leaves its edits out with a note
(`patch-off`) and is named in `dropStreams` (rule 5); `cleared.pieces` or `cleared.patches` (`dropPatches`) wins over
every level's own switch (rule 6); the helpers the compiler takes out by itself (a hidden ladder beside a moved map
ladder, a cover block whose map pieces are gone) are left alone where the project has a record of its own for them
(note `patch-helper-kept`, rule 7). A part moved off the map's tiles is warned of (`patch-part-off-map`).
`script_mark` (Part E) takes `script: false` as the script off (note `patch-script-off`; with no script or no enabled
event, `patch-unknown`), and `skip` with the changes of rules 1 and 2 as the changes cut (note `patch-change-off`): an
id the export lacks is `patch-unknown`, a `skip` on a whole script is left out with a note (`patch-whole`), and two
cut changes that follow each other, the later entered from an op of the earlier, are folded into one edit
(`patch_edits.fold`: the head's entry, the last one's next, each folded id in `folds`); a loop of them is an error
(`patch-script`). A level off takes none of this (rule 5).

**The native edit's lanes.** `streamMoves` and `streamHides` as for a mission level; `streamAreas` `{ <level>: [{
actor, centre, radius }] }`; `streamScripts` `{ <level>: { off: true, events: [path, ...] } | { skip: [{ id, folds:
[id, ...], entry: [{ from, output, link, to }], next: [{ op, input }], ops: [op, ...] }] } }` (Part E: the script off,
or its changes cut, the folded ones under their head; written by the Build into the variant's copy of the level with
`stream_copy.py --script`, one copy with the level's moves, hides and areas); `dropStreams` `[level, ...]`, the levels
the variant's records stream none of.

**The copy tool** ([stream_copy.py](../tools/bake/stream_copy.py) `--areas`): an area's volume is placed and scaled
so the battle reads the cube asked for (its own proportions and rotation kept, the brush box a chooser tests scaled
about the centre by the same ratio), read back within a unit (`native_copy.volume_sphere`); `tile_boxes` gives a
deleted hidden piece of a level its old box, so the Build reworks the tiles it stood on. `--script <json>` (Part E)
writes a level's `streamScripts` record into the copy (section 21's cut, `kismet_skip.skip`) and reads it back
(`kismet_skip.verify`); its report's `script` lists the links written, or the events switched off.

**The Build** ([build.py](../tools/editor/build.py)): the levels in `dropStreams` are taken out of the variant's
records (`config_lines(drop_streams=...)`, `mapsini.drop_streams`, the slots renumbered so none is left empty before
a stream, T-08), `droppedStreams` naming them; the manifest's `dropStreams` (written only without `dropPatches`, which
says the same of every level), read beside `dropPatches` by every install path through `mapsini.drop_for` (Play in
game, Install, the lab install, the deploy fixture); a level copied whose file in the install differs from the one the
export read (`streams[<level>].sha256`) is warned of. A level of `streamScripts` is copied as a level with edits is
(`stream-script-<level>.json` handed to `--script`), its stage's `scripts` and the manifest's `streamCopies` row saying
`script: "off"` or the ids `skipped`.

**The page** (patches_wiring.js, patch_rules.js): a piece or ladder of the level picked in the view takes the pieces'
gizmo (`patchEditable`; every other test of a streamed piece stays shut: never copied, grouped, flagged, broken,
sized or mirrored); an area takes a view gizmo (moves, no turn) and a white handle that sizes its reach in the Snap
setting's steps, with the panel's Reach; each edit one undo step with its label; a level off is drawn in no view
(cutaway.js, lights_wiring.js, spawns_view.js); the Diagonal cover view's rework areas follow the areas as the project
has them (`diagonal_marks.js reworkAreas` `off` and `area`, the compiler's `diagonal_edits.rework_areas` the twin).
Part E: each change's tick in the list, the script's tick on its head (a dash while some of its changes are off), On
and Off in the picked change's panel and Delete on it picked switch `skip` and `script`, each one undo step
(`patch_rules.js switchedPatches`); what a tick shows and why it is dimmed (its script, level or the map's clear off,
a change that goes with a deleted part or area, a script read as one) is `patch_rules.js changeSwitch`, and a change
off says in one sentence what the game then does (`offWords`, from the table's words key). A change that goes with a
deleted part or area and names other parts the project keeps says in its panel, and in its row's warning triangle,
that it no longer runs for them and what the game then does there (`keptWords`); its sentence still says what it did,
the deleted area's box and the deleted part's kind as Long War made them (`chooserAreas`).

## 23. What the map maker holds the editor to (server stop route; map maker results version 1)

The map maker ([tools/mapmaking](../tools/mapmaking), the `mapmaker` command) is a client of the editor's server, its
page and its compiler, as an agent's scripts were before it. What it relies on is listed here so a change to one of
them is seen as a change to it.

- **Map pack diagnostics.** `mapmaker pack-info <path> --json` reads the exported or installed
  [pack INI](../tools/viewer/README.md) offline. Each distinct `Maps.Name` has one row in `data.maps`.
  `map` is the file stem. `packName`, `packVersion`, `mapRevision` and `buildVersion` are strings from
  `WorkshopPackName`, `WorkshopPackVersion`, `WorkshopMapRevision` and `WorkshopBuildVersion` respectively,
  or null when absent. Conflicting values for one file and key are an error. The pack fields describe
  the export. The build fields describe the manifest of each map that went into it.
- **A server it started is stopped by its own word.** `serve --stop-token <token>` (refused on the main editor's
  port) makes the server take `POST /server/stop {token}` from its own origin: it answers `{stopping: true}` and
  shuts down. Without the argument the route is a 404; a wrong token is a 403. A workspace's server record
  (`.mapmaker/server.json`: port, process id and its creation time, token, settings file, projects folder) is the
  only thing that lets the map maker stop a process, and it stops one only when the listener on that port is that
  process and reports that settings file and projects folder ([workspace_server.py](../tools/mapmaking/workspace_server.py)
  `owns`). It never stops a process by port or by name.
- **The workspace's stores are a settings file.** The server and every tool the map maker starts get
  `XCOM_MAP_WORKSHOP_SETTINGS` naming `.mapmaker/settings.json`, whose cache, projects, builds, prefabs, imported
  maps, assets and logs folders are the workspace's; the game folder is the only thing read from the user's own
  settings. A workspace made before the `assets` setting has none in its file and takes `.mapmaker/assets` all the
  same: a store the file does not name is the workspace's own folder ([workspace.py](../tools/mapmaking/workspace.py)
  `Workspace.settings`), never the editor's default, which for the assets is the user's own library (section 24).
  Its test server is also given each store by argument, the assets as `serve --assets <folder>` (the folder its
  Builds capture models from, default the `assets` setting), so its builds capture the workspace's models only.
  Its test server runs with `--dry-play` and an install folder of the workspace's, so nothing reaches the game.
- **Routes it reads and writes** on its own server: the map catalogue and a map's export, `/library.json?index=1`
  and `/library/piece.json`, `/looks/{walls,slabs,ground}.json`, `POST /prefabs/size`, the project routes (a save
  carries `expectedRevision`; a 409 is a conflict it reports and never retries over), the prefab and prefab test
  routes, `POST /projects/<id>/build` with `build.json`, and the build queue. On the user's editor it uses only the
  project, picture and prefab routes and the imported maps' read routes, read only unless a command is given
  `--apply` ([project_patch.py](../tools/mapmaking/project_patch.py),
  [editor_reads.py](../tools/mapmaking/editor_reads.py), [asset_transfers.py](../tools/mapmaking/asset_transfers.py)).
  The commands that talk to the user's editor are `fetch`, `fetch-map`, `projects`, `project-folder`, `publish`, `put`,
  `recover`, `needs --editor`, `prefab list --editor`, `prefab fetch`, `prefab import`, `prefab recover`,
  `asset list --editor`, `asset fetch`, `asset import --editor` and `asset recover --editor`. Of those, `fetch`,
  `fetch-map`, `projects`, `needs --editor`, `prefab list --editor`, `prefab fetch`, `asset list --editor` and
  `asset fetch` only read there, copying what they take into the workspace (`needs` takes nothing: it says what a
  map's working copy needs of the maps and models it is made of). The asset commands' routes are section 27c's.
- **Map package choices** apply to one build. `POST /projects/<id>/build` takes `quick` (default false)
  and an optional `packageOptions` object. The queue's `POST /manager/queue` takes the same options
  and always builds full maps. Both accept only boolean `compact` and `paint256` keys.
  The editor automatically uses denser lossless compression for Quick, full and queued map builds.
  The API keeps `compact: false` for compatibility with earlier requests and diagnostic runs.
  Full builds default to 256 px paint and Quick builds to 512 px. Private bake previews and prefab
  tests keep standard compression and full paint detail.
  `paint256` limits painted ground pages to 256 pixels per side (`--paint-256`), which loses close-up
  detail. Use `paint256: false` (`--no-paint-256`) for full detail up to 512 pixels per side.
  Neither option changes the saved strokes. The direct builder's `--no-compress` leaves the paint
  choice independent.
  A queue row, attempt and published manifest identify only enabled choices. Omitted manifest choices
  are off. Resume and recovery honor all saved rows, including those with only `compact` set.
  Resubmitting a request ID with an identical body returns the original receipt. Adding an already
  waiting or running project with different effective options returns a conflict.
- **Build sizes.** The project build status package and completed queue result expose
  `folderBytes` for all published output files and `packageBytes` for the installable part.
  `mainBytes` and `packageCount` describe the map and number of installable files. `metadataBytes`
  covers the manifest and README. Temporary work files and ZIPs are separate. The project package's
  `previousSizes` keeps at most one older measurement per combination of `quick`, `compact` and
  `paint256`, labelled with its revision. An incomplete package has no measured total.
- **What it reads of the user's library** it copies, never moves or changes. `GET /prefabs.json` gives each prefab's
  id, exact name, revision, tiles and whether a preview is kept, and a file the server can't read as an entry with
  `error`, named by its file; `GET /prefabs/<id>/recovery.json` says whether a page keeps unsaved changes of it.
  `mapmaker prefab fetch` reads `GET /prefabs/<id>/prefab.json` and `GET /prefabs/<id>/picture.png` twice and copies
  them only when both reads agree, as the document's bytes the server sent, into the workspace's prefab library (the
  store reads a file put there as any of its own: `PrefabStore` lists, loads and pastes it), and refuses to write over
  a prefab of that id or name there. A prefab's `donors` (`{package, sha256}`) name the files its pieces come from,
  which the map maker matches against the workspace's piece library (`library/index.json`'s `donors`) and the game's
  files ([project_needs.py](../tools/mapmaking/project_needs.py)). A fetched project's needs are read the same way:
  its base map from `source` (`map`, `sha256`), matched against the workspace's cache by the export's folder digest
  and `scene.json`'s `source.sha256` (`compiler.find_export`); the maps its records take pieces from, from every
  `from` and `donor` `{package}` and its sun's `dome.map`; their hashes from the `donors` of the prefabs its groups'
  `prefab` labels name, read by `GET /prefabs/<id>/prefab.json`. A map is present only when what the workspace read
  of it and the file a build reads (the game's, or the workspace's imported map's) are both the file named.
- **A map the user imported** (one of the editor's imported maps, `<imported>/<Name>/`, not a map of the game) is
  read by its name and its package's SHA-256, never by a path ([map_import.py](../tools/viewer/map_import.py)
  `shared`, `shared_file`). `GET /maps/<Name>/imported.json[?sha256=<digest>]` answers `{name, label, sha256` (its
  package's, read now)`, recorded` (map.json's)`, licensee, files: [{file, role, size, sha256}], missing: [{file,
  role}]}`: the files its `map.json` names (the package, `streams`, `caches`, `map.json` itself, roles `package`,
  `stream`, `cache`, `record`), and those of them not there or not a plain file name. `GET
  /maps/<Name>/imported/<file>?sha256=<digest>` sends one of those files as it is, after its bytes are hashed. A name
  the library lacks answers 404 `import-missing` (a server with no library of imported maps too); a file its
  record does not name, or any path, 404 `import-file`; other bytes than the hash asked, 409 `import-changed` with
  `found`; a hash that is not 64 hex digits, 400 `import-request`; another method, 405. Nothing is written. An
  editor older than these routes answers 404 without a `code`, which the map maker takes as "could not say", never
  as "no such map". `mapmaker fetch-map` copies the files into `.fetch-<hex>/<Name>/` under the workspace's imported
  maps, each checked by its hash as it is written, reads the folder as a library entry, and moves it to `<Name>/`
  whole; it never writes over a folder of that name there, and keeps a record in `.mapmaker/fetched-maps/<Name>.json`.
  A missing file its record names stops it: a map is never copied in part, nor taken for an empty one.
- **The page's address of a project** is `/?map=<map>&project=<id>` on the server that keeps it: the headless page
  opens projects by it, and `mapmaker open <key>` gives it to the user as the way back to a draft
  ([workspace_server.py](../tools/mapmaking/workspace_server.py) `project_address`).
- **A build is proven by its manifest.** The map maker reads the saved file's bytes as the store captures them
  (`ProjectStore.capture`) and hashes them before it asks for a build. It takes a package as the build of those bytes
  only when the manifest names, as the editor's capture and Build write them, `project.id`, `project.revision`,
  `project.sha256` (of the bytes the build captured), `source.map` and `source.sha256`, `variant`, `attempt`, `quick`,
  `buildId` (as the quick job's `buildId` and the queue row's `result.buildId` name it) and `picture.sha256` where the
  project names a picture; the quick job's `digest`, where given, must be those bytes' SHA-256. It reads a package
  under the variant's guard (`publication.guard`), every file checked (`installs.read_package`), and a check reads a
  copy taken under that guard. A manifest that drops one of these fields is unverified to it
  ([map_runs.py](../tools/mapmaking/map_runs.py)). A build that placed models is proven against the workspace's
  assets too: its manifest's `assets` table (section 26.2) compared by `asset_pins.build_changes`, a model (its wreck
  and the materials from pictures it was built with among them) changed, deleted or restored since making every check
  of that build a conflict of code `stale-assets` that names it
  (`map_runs.prove`), and `mapmaker runs` marks no such build current. Its `mapmaker compile` and a change list's check
  compile capture the models a document names from the workspace's assets first, as a Build does
  ([model_assets.py](../tools/mapmaking/model_assets.py) `compile_with`).
- **A write to the user's editor names what must hold as it is made.** A project's save and a prefab's
  `POST /prefabs/import` carry `require` in their body, and a map picture's or a prefab preview's `PUT` carries
  `?require=<the same object as JSON>`: `{revision, picture, drafts}`, each optional, where `revision` is the saved
  revision (0: none, so a replace whose prefab went is refused rather than made anew), `picture` the SHA-256 of the
  picture the store keeps as the project's current one or the prefab's preview (null: none, and a page's choice not
  saved yet counts) and `drafts: "none"` that no page keeps unsaved changes of it. The server checks them in its
  store's lock as it writes ([projects.py](../tools/viewer/projects.py) `ProjectStore.require`,
  [pictures.py](../tools/viewer/pictures.py) `save_picture_if`, [prefabs.py](../tools/viewer/prefabs.py)
  `import_file` and `save_picture`); one that does not hold is a 409 naming the `failed` conditions and what was
  `found`, a condition it does not know is a 400, and the answer says back what it checked as `required`.
  `GET /projects.json` and `GET /prefabs.json` list the conditions the server checks (`conditions`); the map maker
  writes nothing to an editor whose list lacks one, and checks `required` in every answer. A page's save, import and
  picture name none and are unchanged.
- **A write it makes there is kept until it is read back as made.** Before its first request, publish and put keep
  what they send in the map's folder (`maps/<key>/published/pending.json` and `transfers/<operation>/`), and every
  answer lost or refused is followed by reading the project before anything is sent again. `mapmaker recover <key>`
  decides from what the editor holds ([transfer_decisions.py](../tools/mapmaking/transfer_decisions.py)): the same
  create, the rest on the very revision made, nothing (the baseline taken), or a stop with the difference. A prefab's
  import is written only with the reference its preview gave the proposal (what is sent and what the library held),
  keeps its transfer in `.mapmaker/published-prefabs/<id>/`, records the verified revision before it sends the
  preview, and `mapmaker prefab recover` sends the preview alone: it never posts `/prefabs/import`.
- **A project it reads there is named exactly.** `GET /projects.json` gives each project's id, exact name, base map,
  revision and whether drafts are kept (`recovery`), and a file the server can't read as an entry with `error`, named
  by its file: `mapmaker projects` lists both, apart. `mapmaker fetch` takes an id or an exact name; with
  `--from-key <key>` it takes the id and the editor's projects folder and game the map's folder recorded (its
  baseline's `record.json`, a transfer under way, or an older publishing record's address), asks the editor for that
  id alone and stops when the store is another or the id is gone: it never searches by name and never takes another
  key.
- **Page steps** run headless on the workspace's server through the page's test hooks, the names held by
  `tools/viewer/tests/viewer_api_names.json`: clearing a map, saving in the current schema, pasting prefabs, making
  a prefab from a building, the time of day, pictures ([page_steps.py](../tools/mapmaking/page_steps.py),
  [page_runner.py](../tools/mapmaking/page_runner.py)). A page step is the editor's own code doing what its user
  would: the map maker writes no record the page computes (a pasted prefab's buildings, the sun's numbers).
- **Records a generator writes** are the project document's own (sections 4, 15 to 20): copies, made pieces, cover
  blocks, invisible floors and ladders, lights, effects, groups ([map_doc.py](../tools/mapmaking/map_doc.py)), and
  placed models (section 26: `d.model`, `p.model`, the change list's `model` and `model-set`). The
  document starts from the cleared base as the server saved it, so its schema is the server's.
- **What a project needs of assets, and what it may send.** A placed model needs its asset, never a map (its `from`
  is a hint only): `project_needs.requirements` gives a row of role `asset` (`kind`, `id`, the `revision` its records
  name) judged against the workspace's assets ([project_needs.py](../tools/mapmaking/project_needs.py)) and, asked
  of the user's editor, against their library. `publish`, `put` and `prefab import` refuse a document placing a model
  the user's library lacks or holds at an older revision than the workspace's (`assets-not-in-library`,
  `assets-older-in-library`, unavailable, nothing written), naming the offer that brings it there, `mapmaker asset
  import <id> --editor --proposal`, written only with its reference and `--apply` (section 27c;
  [asset_transfers.py](../tools/mapmaking/asset_transfers.py) `library_check`). The page's `viewer.modelMeshReady(id)`, where the page has it, is what `mapmaker drop` waits on for a
  model's mesh ([surface_drop.py](../tools/mapmaking/surface_drop.py)).
- **Intact layouts and variants.** New with --keep-layout saves the original grid and layout through the page.
  Variant starts from the saved copy with independent identity and keeps the source as @parent.
  Validate combines the existing checks for the saved revision and one verified attempt. Its report includes
  steps, complete and remaining, with gameTested false.
- **Comparison.** Review opens temporary snapshots on the workspace server and removes them afterwards.
  The picture pair uses the same camera. Check play keeps the measured floor and link data compressed
  with the attempt for comparison only. Review needs both snapshots for tile deltas. The comparison is
  historical evidence and never makes an older check current.
- **Optional design review.** `init` lists the two `map-making` entry points in `data.skills` and the
  [map-review](../tools/mapmaking/map-review/SKILL.md) entry points in `data.reviewSkills`. `skill update`
  manages both with the usual local edit protection. The `skill` and `reviewSkill` fields identify their
  respective source versions. An agent can offer a review at handoff. The user chooses whether to start it.
  The `review` comparison command and the normal build checks remain independent.
- **Map features.** Features reads the prepared source, imported mission donors, original patches,
  current overrides, diagonal cover and copy hash. The same operations in patch apply and Doc.feature
  write the existing project schema. Hold areas include the capture group. A patch script switch and
  a part override are independent. A project's compile remains the check of the effective mission.
- **Project previews.** The receipt under the workspace's .mapmaker/project-proposals identifies
  the specific source bytes, destination, content and picture decision. Publish and put require
  the preview's data.proposal with --proposal and --apply. Fetch and carry keep the baseline hash
  beside its revision. A second file with the same revision must be reconciled too. Resolve any
  workspace draft before editing, fetching or proposing a write.
- **A change list** (`mapmaker patch apply`, [change_lists.py](../tools/mapmaking/change_lists.py)) edits a working copy
  in the document's own records, as the editor's operations write them: an override `{target, location, rotation}`
  with the record's other values kept for a move or turn of one of the map's things (a map's assembly moved whole, as
  the compiler's `assemblies` joins it), `{target, deleted: true}` alone for a deletion, `sizeBy` and `flags` as the
  size tool and the Flags panel write them, groups pruned as the page's `pruneGroups` prunes them, and new copies made
  by the generator's own helpers (`map_doc.Doc`). A cover block's `cover` is written in units as its handles and the
  piece panel write it (`{type, size, heights}`, a floor's `{type, size}`; an older record of whole tiles anew in units
  once it is changed), its `template.version` kept while that recipe makes its type, its corner moving only with its low
  sides, and it is held to the compiler's `cover_shape` as a block a generator makes is (`map_doc.cover_problem`).
  It is saved with `expectedRevision` and the copy's `created`, so the
  server keeps the project's creation time; the compiler's report on the copy before and the candidate is compared,
  and an error or a record left out that the change brings refuses it ([change_ops.py](../tools/mapmaking/change_ops.py),
  [project_edits.py](../tools/mapmaking/project_edits.py)). A prefab is pasted by the page into a disposable copy of
  the candidate, saved on the same workspace server under an id the operation gives, a name and map names of its own,
  and taken out of the workspace's store after (its file and its `.workshop/<id>` folder: the server has no route that
  deletes a project); only the records the paste made are taken from it. Spawn points, no-spawn volumes, landing zones
  and the missions list are written as the Spawns and Missions views write them
  ([change_missions.py](../tools/mapmaking/change_missions.py)).
- **A result** is one object with `--json`: `{mapmaker: 1, command, status, target, revision, run, summary, counts,
  findings: [{level, code, message, ...}], evidence, data, next}`, and the exit code is 0 (ok), 1 (failed), 2
  (usage), 3 (conflict) or 4 (unavailable) ([command_results.py](../tools/mapmaking/command_results.py)). The number
  rises when a field changes its meaning.

### Keeping agent use discoverable

Every change to an editor capability, including a fix, must keep the corresponding task available to an agent
using the installed tools. Follow the [architecture checklist](../ARCHITECTURE.md#6-a-checklist-for-a-change).
When a contract changes, update the producer, all affected consumers and the shipped instructions together.

- **Discovery.** Give the operation a route from launcher help or `mapmaker api` and the
  [skill](../tools/mapmaking/skill/SKILL.md). Describe accepted identifiers, units, defaults, prerequisites and
  side effects. Keep examples usable in a workspace created or updated by the installed launcher.
- **Behaviour.** Test the public command or API against the same case as the editor. Compare the saved result,
  build evidence or reported finding. Exercise invalid inputs and verify that unrelated user work survives.
  A changed page hook needs a behaviour test even if its name stays the same.
- **Compatibility.** Preserve existing scripts and result meanings where possible. Document migrations, version
  changed formats and give a clear next step for unsupported versions. Report skips, conflicts and failures
  distinctly. Keep user-only actions explicit and respect the write boundaries above.

## 24. The user's assets on disk (asset schema 1; 18 December 2026, asset library stage L1a)

The user's own models, materials made from pictures and saved looks are kept in the **assets folder**: the folder the
`assets` setting names, else `Documents\XCOM Map Workshop\assets` (`settings.assets_default`), for every copy of the
editor, installed or portable, run from a release or the repository, its own folder writable or not. It does not
follow the projects folder, which in a release is the editor's own: what a user imports is kept across editor
upgrades, so it is never in a copy's own folder, a newer copy unpacked into a new folder finds the same library, and
deleting an older copy's folder deletes none of it. One exception keeps imports in sight: while the Documents folder
holds nothing and an `assets` folder beside the projects holds something (the default of earlier, unreleased builds of
the asset library), that one is taken; nothing is moved or copied, and once the Documents folder holds anything it is
the library. A workspace keeps its own in `.mapmaker/assets` (section 23).
[asset_store.py](../tools/viewer/asset_store.py) (`AssetStore`) is the one reader and writer.

| Path under `<assets>` | Holds |
| --- | --- |
| `models/<id>/asset.json` | a model's record (`xcom-map-workshop/model`, `schemaVersion` 1) |
| `models/<id>/model.glb` | the self-contained `.glb` imported, as it was, or made from a `.gltf` and its files |
| `models/<id>/source/scene.gltf`, `source/buffer-<k>.bin`, `source/picture-<k>.<png or jpg>` | a model imported from a `.gltf`: the `.gltf` and the files it names, as given (role `source`; the names given kept as text in `origin.sources`, `[{file, name}]`) |
| `materials/<id>/material.json` | a material's record (`xcom-map-workshop/material`, 1) |
| `materials/<id>/<slot>.<png, jpg or dds>` | its pictures, each named by its slot and its kind told by its bytes |
| `looks/<id>.json` | a saved look (`xcom-map-workshop/look`, 1) |
| `.workshop/store.lock` | the store's lock (`publication.FileLock`), held by whoever writes, against other programs too |
| `.workshop/journal/<kind>-<id>.json` | a revision being swapped in (`publication.swap_folder`) |
| `.workshop/staging/<token>/` | a revision written whole before its swap |
| `.workshop/previous/<kind>/<id>` | the revision before the current one, whole (a look: `<id>.json`) |
| `.workshop/deleted/<kind>/<time> <id>/` | a deleted asset (its folder or file, and `.previous` (a look's: `.previous.json`) when it had one: a name no id can take; an entry written before 20 December 2026 names it `previous`, which a restore still reads) |

- **Ids** are the folder's (a look's file's) name, local to their kind: 1 to 64 lower-case letters, digits and
  hyphens, starting and ending with a letter or digit, no Windows device name (`asset_refs.id_problem`). An import
  makes one from the asset's name (`-2`, `-3`... when taken). A file's name is its role or slot and kind, never the
  file the user chose; the original's name is kept as text only (`origin.file`).
- **Every record** holds `schema`, `schemaVersion`, `id`, `revision` (from 1), `name` (1 to 120 characters), `tags`
  (up to 32 words of up to 40), `created` and `savedAt` (UTC, `YYYY-MM-DDTHH:MM:SSZ`), `origin` (`{how: import|made,
  file?, at?}`), `licence` and `credits` (text or null) and, for a model or a material, `files`: `{<name>: {role,
  bytes, sha256}}`. A field the editor doesn't know is refused, so a hand edit is never silently dropped.
- **A model** adds `size` (one factor, 0.01 to 100: the file's metres `(x, y, z)` are `(x, z, y) * 64 * size` game
  units), `pivot` (three game units at size 1: the point of the model at the placement's origin, so a change of size
  keeps it), `slots` (`[{name, source, glow?, material?}]`, one for each of the file's materials its triangles take,
  `source` its index in the file or null for triangles with none; 1 to 16; `glow` the slot's glow strength, the
  game's `EmsValue`, 0 to 16, 1 left out; `material` a material drawn instead of the file's own, `{asset, revision}`
  of this store, at that revision or an earlier one, or `{game}` (a save naming one the store lacks is refused,
  422 `slot-material`; the Build draws the file's own until a later stage binds it, and says so); a slot of `name`
  and `source` alone is the file's own, `asset_store.reset_slot`), `collision` (`{mode: hulls|boxes|given|own|none, cell?:
  12|24|48, boxes?: [{centre, size, turn?}]}`; an import takes `given` when the file has usable `UCX_`/`UBX_` helpers,
  else `boxes` with `cell` 24; a record without `cell` reads as 24, and one of `hulls` written before stays `hulls`:
  section 26.3; `boxes` the user's own, read in mode `own`: up to 256, each `centre` three numbers and `size` three of
  0.1 to 100,000, in game units at size 1 in the model's own frame (from the file's origin, game axes: the file's
  metres `(x, z, y) * 64`), so a change of size or pivot keeps them on the mesh, and `turn` degrees about the up axis
  through its centre, +X toward +Y as a placement's yaw, within 360, left out for none; kept whatever the mode, as
  `cell` is, so a mode tried and left loses none), `light` (`{density}`,
  lightmap texels a unit, 0.001 to 4; imports take 0.2), optional `flags` (`walking`, `cover`, `sight`, `floor`,
  `mouse`, each true or false) and optional `detail` (`{level}`, 0 to 99: the level of detail built where the file's
  drawing nodes are named as levels, `_LOD0`, `.lod1` and the like, [model_detail.py](../tools/bake/model_detail.py);
  the nodes of no level are built at every level; an import of a file of two or more levels takes the finest, a save
  naming a level the file lacks is refused, 422 `detail-level`; left out, every part is built and a note says so). Its one file is `model.glb` (role `model`).
- **Schema 1 grew in place** before its first release (asset library stage L1c): `collision.cell`, a slot's `glow`
  and `material`, `detail`, `light.charts` (`auto`, `second`, `first` or `split`: section 26.5) and `origin.sources`.
  A record written without them reads with their defaults (cell 24, glow 1, the file's own material, every part
  built, charts `auto`, no sources), is listed `ok` and is never rewritten by a read; the asset geometry's cache entry
  (`ASSET_MODEL_VERSION` 4) is made again for every asset. It grew again, still before its first release (stage B1):
  a model's optional `breaks` (section 24a); a record without it reads, digests and stays byte for byte as it was.
  And again (stage C1): the collision mode `own` and `collision.boxes`; a record without them reads, digests and
  builds as before.
- **A material** adds `base` (`{game: "Package.Group.Name"}` or null), `pictures` (`{<slot>: <file>}`: every file a
  slot's, every slot's file kept), `repeat` (two numbers or absent) and `values` (`{<name>: a number, or three or
  four}`). Its pictures are PNG, JPEG or DDS (told by their bytes, which must match the name), at most 4,096 pixels a
  side by their headers.
- **A saved look** (stage M6; section 27j) adds `piece` (`wall`), an optional `setting` (words for the picker's
  setting filter, bookkeeping like its name) and `choices`: a made wall's look-bearing numbers, taken by exclusion
  ([saved_looks.py](../tools/viewer/saved_looks.py) `LEFT`), plain data (at most 8 deep, 4,096 values), held to the
  rules a made wall's numbers are held to. It keeps no files: its materials are references. (L1a reserved `look`,
  `trims`, `body`, `mappings` and `materials` beside `piece`; no editor wrote them, and schema 1 grew in place before
  its first release to `choices`, which keeps every one of them and the fields later stages add to a wall.)
- **References** (section 3's records will carry them from the next stage): `{asset: "<id>", revision: n}` or
  `{game: "Package.Group.Name"}` (two to four dotted parts), checked by one validator on both sides
  ([asset_refs.py](../tools/viewer/asset_refs.py), [asset_refs.js](../tools/viewer/web/asset_refs.js), held to one
  case file, [asset_ref_cases.json](../tools/viewer/tests/asset_ref_cases.json)). A placement's `scale` is three
  finite signed factors, each 0.01 to 100 in magnitude; an asset's `size` one positive factor in that range.
- **A save** names the revision it was based on (`expected`, 0 for a new asset; 409 `conflict` with the revision when
  another was saved since) and may name a tool's conditions (`require`: `revision`, `drafts`, as for projects; an
  asset keeps no picture of its own to require). It writes the whole revision into `.workshop/staging`, every file
  flushed and read back against its hash, checks the record whole (a model's file through the one checked reader,
  [model_file.py](../tools/bake/model_file.py), its slots against it), then under the lock: the journal written, the
  current folder renamed aside, the staged one renamed into place, the journal marked committed, the older previous
  revision deleted and the one set aside kept as `previous`, the journal deleted. Files the new revision does not
  give anew are the current revision's, read and checked. A look is one file, replaced atomically with the one
  before copied to `previous`.
- **Recovery** runs before every read, listing and write: each hold of the store's lock settles the journals first
  (`AssetStore.locked`, so a record read, a capture for a Build or an agent's read never sees an asset set aside or a
  bundle half put in), and `recover()` says what was settled since it last ran. A journal whose new folder is wholly
  in place (its record's hash) is finished; otherwise the folder set aside comes back; a staging folder no journal
  names is removed (by `recover()`, at a listing or a write). A
  journal that can't be read, or whose paths leave the store's folder, is reported `blocked` and nothing moves on a
  guess; writes to that asset are refused (409 `swap`) until it is looked at.
- **Reading** never writes: a record of a schema this editor reads is checked whole (a file put in by hand is
  trusted no more than an import) and listed `ok`; one of a newer schema is listed `newer` with its `schemaVersion`
  and refused for any change (409 `newer`); one that can't be read is listed `unreadable` with why. A store that has
  never been written is read without making `.workshop`. A file whose bytes are not those its record names is a 409
  `damaged` and is never carried into a new revision.
- **Import** reads the chosen file whole (at most 256 MiB, refused before it is read), checks it with the reader and
  decodes its pictures, then saves it as revision 1 of a new model. Nothing refers to the original afterwards. A
  `.gltf` is imported with its files ([model_bundle.py](../tools/bake/model_bundle.py), `AssetStore.import_gltf`):
  the files given (or its folder's, links refused) are the only ones read; each buffer's and picture's address is
  decoded and resolved against them (a `data:` address in base64 decoded in place; a scheme, an absolute, drive,
  parent or device path, a stream refused, `bundle-uri`; a name missing, `bundle-missing`; names differing only in
  case, `bundle-case`); at most 63 files, 256 MiB read and 64 Mi pixels decoded (read from the headers), each limit
  with both numbers; the buffers and pictures joined into one `.glb`, which is what the asset's `model.glb` is and
  everything reads; the files it names nowhere left out and noted (`bundle-unused`).
- **Delete** moves the asset and its previous revision to `.workshop/deleted`, whole or not at all: a move refused
  part way puts back what had moved and answers 500 `delete`, the asset as it was. `restore` puts one back while its
  id is free. Any id is safe for both, `previous` too.
- **The content digest** (`asset_store.content_digest`) is a SHA-256 over `xcom-map-workshop asset content 1`, the
  kind and the canonical JSON (sorted keys, no spaces) of the record without its bookkeeping (`id`, `revision`,
  `created`, `savedAt`, `name`, `tags`, `origin`, `licence`, `credits`, a saved look's `setting`) and with each file as
  `{role, sha256}`. A
  rename leaves it as it was; a new file, size, pivot, slot, collision or light changes it.
- **Derived data** lives in the cache, never in the assets folder: `<cache>/assets/<digest>/geometry`, an entry in
  the made shapes' format (`made_store.encode`: a header with its kind `geometry`, its name, its payload's length
  and CRC; its name the SHA-256 of `asset_model.SOURCES`' code, `ASSET_MODEL_VERSION` and the digest), written to a
  temporary file and moved into place, the folder held to 2 GiB with the entries read longest ago going first
  ([asset_model.py](../tools/bake/asset_model.py)). Anything missing, damaged or of other code is made again from the
  asset's files.
- **The model reader** takes a self-contained glTF 2.0 binary only: every count, offset, stride, index and number
  checked before an array is made; the default scene (or the sole one) walked from its roots with each node's
  transform and each instance of a reused mesh; skins, morph targets, compressed or sparse geometry, points, lines,
  strips, fans, a texture transform it can't apply, a second texture coordinate set as a picture's, and any required
  extension but `KHR_materials_emissive_strength` and `KHR_texture_transform` refused with the node, slot or file and
  what to do; no path outside the file followed. Triangles of no area are dropped and counted; a model with none left
  is refused. Limits: 250,000 triangles after instancing, 16 slots, 4,096 pixels a picture's side, 256 MiB a file,
  64 collision helpers, each error giving both numbers. A node named `UCX_<part>[_<n>]` or `UBX_<part>[_<n>]` (any
  case, Blender's `.001` kept off) is a collision helper, never drawn or counted as the model's triangles: its corners
  are returned in `helpers` (`{name, kind: hull|box, target, node, matched, points, mirrored}`), one that matches no
  drawn node's name noted `helper-unmatched`, one of no volume `helper-degenerate`; a file of helpers alone is refused.
- **Agents** read and write a workspace's store with `mapmaker asset list|show|import|check`
  ([asset_commands.py](../tools/mapmaking/asset_commands.py), the skill's
  [models page](../tools/mapmaking/skill/references/models.md)), and the user's through their editor (section 27c).
- **A revision as another library holds it** (`AssetStore.adopt(kind, id, record, files, expected)`): a model or a
  material put in whole, its revision, dates, origin and other fields kept, its id this store's, written, checked and
  swapped in as a save is, only while this store's revision of that id is `expected` (0: none); every file the record
  names given and held to its hash. A map maker's copy of one of the user's assets.

## 24a. A model that breaks: its record's `breaks` and one asset naming another (19 December 2026, asset library stage B1)

A model's record (section 24) may say how it breaks in battle. Absent, it stays whole: it has no hit points, and a
placement's durability does nothing (warned of, never refused).

```json
"breaks": {"hitPoints": 90, "wreck": {"asset": "crate-wreck", "revision": 2},
           "wreckOffset": {"move": [0, 0, 4], "turn": 90, "size": 0.8},
           "effect": "dust", "blast": "car", "burnsFirst": false, "bakedShadow": "none"}
```

- **`hitPoints`** 1 to 2,147,483,647, required. A placement's `durability` goes over it (a number, or
  `indestructible`: it keeps them and takes no damage).
- **`wreck`** a reference to another model of the library (asset_refs' form), left where it stood; absent, it leaves
  nothing and its tiles are freed. **`wreckOffset`** only with a wreck: `move` three numbers within 1,000,000 units,
  `turn` degrees within 360, `size` 0.01 to 100, pivot on pivot, each optional; identity is written as none.
- **`effect`** and **`blast`** a preset by name only (lower-case words, at most 40 characters): the table is the
  Build's ([break_presets.py](../tools/bake/break_presets.py)), its `VERSION` in every build's identity. A name it does
  not know, or one no game run has shown (its `OFFERED`: every preset since stage B3), is kept and built without it,
  said. A preset is shown by its
  label (`label`: `dust` is shown as Rubble, the record keeping `dust`); the map maker takes a label for its name
  (`--effect rubble`) and `asset show` lists the presets (`data.breakPresets`). **`burnsFirst`** a
  boolean, only with a blast: whether it burns a turn before it explodes (the car's does by default).
- **`bakedShadow`** (stage B2) `none`: it casts no baked shadow, before or after it breaks (the Build's component
  saves `bCastStaticShadow` off, section 26.7, F-850); absent or `kept`: it casts one, which stays on the ground after
  it breaks, as the game's props' do (F-710). The editor and the map maker write `none` or nothing, so a record that
  keeps it digests as before.
- **The record's own rules** ([asset_breaks.py](../tools/viewer/asset_breaks.py) `check`, through the store's
  validator): every field above, refused with what to do; a model may not be its own wreck (`wreck-self`).
- **One asset naming another** (`references`, at every save, `adopt` and `commit_many`): a wreck that breaks is
  refused, and so is a break on a model that is another's wreck (`wreck-breaks`, naming the models); a wreck named at
  a revision later than the library holds is refused (`wreck-revision`); a wreck the library lacks is let through
  with a note (`wreck-missing`: it leaves nothing until it is there). A delete of a model that is a wreck goes ahead
  (it is restorable) and answers `wreckOf` [{id, name}] with a note.
- **`breaks` is the model's content**: in its content digest, so a change to it makes a build stale. The listing's
  rows carry `breaks` {hitPoints, wreck}; the page's record and listing rows carry `breaks` and `breaksWords`
  (`describe`'s lines). A reimport keeps it. The asset view edits it whole and saves it with the asset (stage B2:
  section 27h); the rules of references are split for it into `wreck_refusal` and `users_refusal`, said before a save.
- **A build's capture follows the reference** ([asset_pins.py](../tools/viewer/asset_pins.py)): each breaking model's
  wreck is captured with it under the same hold, its row's `wreckOf` naming the models that leave it (out of the
  table's digest), and a capture with a model that breaks keeps `breakPresets` (the presets' version), which the
  table's `tools` carry and `changes` compares (`break-presets`).
- **Bundles** carry a model's wreck before it; an import judges the wreck as a row of its own and the model by its
  content with its wreck reference read as the wreck's content (`judged_digest`), writing the reference to where the
  wreck ends up (section 27e).
- **A pair from one file** (stage B3, D26, F-768): a model and its wreck imported together from one file (section 27h)
  are written in one commit, the wreck first, the whole model's `breaks` `{hitPoints: 90, wreck: {asset: <the wreck's
  id>, revision: 1}}`, with a `wreckOffset` only where the halves' pivots or sizes differ.
- **What a placement built broken builds** (stage B3, D30, F-767): its record read as above, the wreck under its
  `wreckOffset` alone, or nothing where it names none (section 26.7).

## 25. The game's materials by name (material index version 2)

The index of every material the donor maps hold ([material_index.py](../tools/viewer/material_index.py), stage M1 of
the asset library plan): what a later stage reads to put a game material on a made wall, floor or ground shape by its
path, with no donor map to choose. Its format is `MATERIAL_INDEX_VERSION` (2 since stage M2's first half: an entry's
`usage`), apart from the library's
`MATERIAL_VERSION` (a material's page record) and `PIECE_VERSION`; `test_material_index.py` holds what a record and an
entry hold to `material_fingerprints.json`, so a change to either that does not raise it fails. Everything is in the
cache folder; nothing leaves the computer.

**Files**, under `<cache>/materials/`:

- `packages/<Package>-<sha16>-m<version>.json`: one donor map's record, made from its bytes alone (`sha16` the first
  16 hex digits of its SHA-256). Read once for those bytes: a scan reads only the donors it has no record of. A map
  that could not be read has a record with its `error`, kept until its file changes.
- `index.json`: the records merged (below), published by an atomic replace when a scan finishes and only then.
- `scan.json`: how the last scan ended: `{state: running | done | cancelled | failed, startedAt, endedAt, seconds,
  total, read, kept, failed [{package, error}], pending [the donors it did not finish], error?}`.
- `textures/<digest>.dds` (or `.png` for a format the page takes no blocks of) and `<digest>.swatch.png`: a texture
  the index names, exported on first request by `texture.export_texture` (`container` auto) and `swatch_png`. A
  digest is 16 hex digits over the texture version, its holder's SHA-256, its path and the identity (size, time) of
  the texture cache its large mips stream from (none for a texture whole in its package).
- `scan.lock` (one scan of a cache at a time: `publication.FileLock`), `scan.stop` (a scan asked to stop).

**A package's record**: `{version, package, role, imported, sha256, size, mtime, licensee, seconds, materials {path:
material}, textures {path: texture}, imports {path: sections}, failed {reason: count}}`; its form, field by field, is
[material_scan.py](../tools/viewer/material_scan.py)'s docstring. A material is `material_facts.material_record`
without its GUIDs, with `dependencies` (`{objects, bytes, textures, cached [texture caches]}` of a copy brought into a
map that has none of it, or `{refused}`) and `uses` (`[{mesh, slot, kind (plain | debris | fracturing | instanced),
count, scale?, repeat [u, v] world units a repeat, spread [u, v], extent [u, v] repeats spanned, area, paint (B, G,
R, A as stored), painted (component | mesh), twin (its DestroyedMaterials material)}]`).

**The index**: `{version, install {kind, label}, inputs {shaderCache {sha256, size, mtime} | null, caches {name:
{size, mtime}}}, packages [{package, role, sha256, size, mtime, materials, imported?, error?}], failed [{package,
error}], counts {materials, game, imported, roots, instances, ownPermutation, levelOwn, tiles, unheld}, materials
[entry], unheld [{path, importers}], textures {digest: {package, sha256, path, cache, format}}, scannedAt,
seconds}`. An entry, one a path ([material_rows.py](../tools/viewer/material_rows.py)):

- `path`, `name`, `cls`; `holders` `[{package, bytes, objects, imported?, refused?}]` (game maps first, then by the
  bytes a copy brings, then by name: the first is the source), `differing` `[{packages, differs [fields], imported?}]`
  (holders of another version of the path, never the source), `imported` (only maps of the library of imported maps
  hold it), `importers` (maps that only import it: none of them can supply it);
- `root`, `chain` (itself to its root), `rootHeld`, `blend`, `lighting`, `twoSided`, `usage` (its root's
  `bUsedWith...` flags that are on; null where the root is held by no map read), `permutation` (`none` | `own` |
  `parent`), `switches` `{name: on}` (as it draws), `parameters` `{textures, scalars, vectors}` (its textures as it
  draws them, its own scalars and vectors), `phys`, `dependencies`;
- `shader` `{match (exact | values | base | none | unknown), map, factories {vertex factory: shaders}}` (audit A1);
- `uses` `{plain, debris, fracturing, instanced, meshes [{mesh, kind, count}] (the six most used), distinctMeshes}`
  (the game maps' uses; an imported map's only where no game map holds it);
- `repeat` `{u, v, spread [10th, 90th percentile over the median], uses, source (uses | bands), measured?}` and
  `tiling` `{kind (tiles | bands | once | ambiguous | unknown), why}` (audit A2; the band catalogue's measure where it
  has the material);
- `paint` `{colour, share, painted}` | null, `twin` (what a fracturing piece draws in its place once broken) | null;
- `support` `{plain, fracturing}`, each `{status, reason, evidence?}`: `played` or `failed` (a game run on that base,
  permutation and kind of mesh, on the install kinds it was played on: `material_rows.RUNS`, held to
  [the support table](evidence/asset-library-support.md)), `incompatible` (confirmed: no shader map, or none with
  FLocalVertexFactory, F-430), `measured` (its shaders are there and the game's maps draw it so), `untested` (its
  shaders are there, no map draws it so), `unknown` (not read: its root in no map read, or the shader cache
  unread). Unknown is never incompatible;
- `catalogue` `{walls, slabs, ground (looks that use it), bands {kind, worldPerRepeat}, paint}`, `tags` (the looks'
  settings, then those its names suggest), `textures` `[{parameter, path, digest, format, size, cache}]` (its colour
  texture first), `swatch` (that texture's digest);
- `restrictions` `[{code, words}]`: `imported`, `variants`, `root-not-held`, `no-shaders`, `level` (a map's own
  instance under its level, made for one placed piece: never a search's answer), `refused`.

**What makes it stale** (`stale(index, game, imported)`): a donor whose file's size or time differs from its row
(`changed`), a donor it has no row of (`missing`), a row whose donor is gone (`gone`), a changed shader cache or
texture cache (`inputs`). A scan then reads only `changed` and `missing`, drops `gone` from every entry and
re-merges; a changed input only re-merges (new texture digests, the shaders matched again). Exports no entry names
are pruned, as are records of another version.

**Routes** ([viewer.py](../tools/viewer/viewer.py) `handle_materials`, after `library` in `Handler.ROUTES`; changes
only from the editor's own origin):

- `GET /materials.json`: `{ready, summary, stale, scan {state idle | running | ready | cancelled | failed, seconds,
  progress {what, done, total, fraction}, error, startedAt, result}, last (scan.json)}`.
- `GET /materials/index.json`: the index itself (409 `materials-not-scanned` before the first scan).
- `POST /materials/scan` (202, the job), `GET /materials/scan.json`, `POST /materials/cancel` (the scan stops between
  packages; what it read is kept, the last good index left).
- `POST /materials/search.json {words, setting, tiles, on (plain | fracturing), imported, limit (at most 200)}`:
  `{total, entries [compact], stale, summary}`; a compact entry is `{path, name, cls, root, permutation, blend, tags,
  tiling, repeat, support {plain, fracturing: status}, uses {plain, fracturing}, holders, source, bytes, paint, twin,
  swatch, imported?, restrictions? [codes]}`.
- `POST /materials/entries.json {paths}` (1 to 64): `{entries {path: entry | null}}`, now: from the index when it is
  current, else from the maps that hold them alone (`resolve`: which maps hold a path is read from their tables, each
  holder not read yet is read whole and its record kept for the scan; `importers` then counts only the maps read).
  No scan is waited for and no swatch made.
- `POST /materials/records.json {paths}`: the page's records of them, `{version, answers [what POST
  /library/materials.json answers, one a source map], found {path: {package, key}}, missing, entries {path: compact}}`.
  `POST /library/materials.json {package, names}` is unchanged.
- `GET /materials/textures/<digest>.dds` (or `.png`) and `GET /materials/swatches/<digest>.png`: made on first request;
  404 for a digest the index does not name, 409 `materials-stale` when its map changed since.

**Made with Cache everything.** `viewer.py library precache` scans the index after the pieces, with the same stop file
(`material_index.precache_scan`); its result has `materials {state, read, kept, failed, total, seconds}`, and
`GET /precache.json?plan=1` has `materials {ready, stale, packages, missing}` and its part of the pieces' estimate
(`estimates.pieces.materials`). On the command line: `python -B tools/viewer/viewer.py materials scan|status|search
[words] [--cache <cache>] [--game <install>] [--imported <library>] [--jobs 6] [--stop-file <file>]`.

**What the map maker reads of it.** `mapmaker looks material <words> [--setting <words>] [--tiles] [--on plain |
fracturing] [--scan] [--limit 60]` ([piece_sources.py](../tools/mapmaking/piece_sources.py) `run_materials`) asks the
workspace's server `GET /materials.json`, with `--scan` `POST /materials/scan` and follows `GET /materials/scan.json`,
then `POST /materials/search.json`; its answer's `data` is `{materials [compact entries], total, index (the summary)}`.
An index not made is a stop (`materials-not-scanned`, next `mapmaker looks material --scan`), an editor without the
routes another (`no-material-index`), a stale one a warning (`materials-stale`). A running scan is one of the jobs
that keep the workspace's server from being stopped (`workspace_server.busy`).

### Where the Build takes a material named by its path (stage M2, first half; 18 December 2026)

[material_source.py](../tools/bake/material_source.py) is the one rule; the Build does not call it yet (the second half
of stage M2 does), but `wall_faces.stage` finds and brings a face look's and a skin's materials through its `find`,
`missing` and `bring_roots` (built bytes the same as before). For each path, in order:

1. `here`: the destination holds it (an export, or an import of a package loaded before any map) or an earlier bring of
   the Build did; another version there is still the one drawn, with the note `here-differs` naming what differs.
2. `startup`: an always-loaded package (`material_control.ALWAYS_LOADED`) holds it as an export, read from its tables
   (`always_loaded(game)`): the destination imports it, its packages' imports first.
3. `holder`: of the index entry's holders (game maps first), the one whose copy adds the fewest bytes to the
   destination (`transplant.closure` against it), then the fewest objects, then the index's own order (bytes into an
   empty map, objects) and the package's name, whatever order the entry lists them in; at most `LIMIT` (4) weights
   are opened, one map of each. The index's `differing` maps are rejected without opening; an opened holder is
   compared with the entry (`describe`, `reference`, `differs`: its class, parent, static switches as it draws and the
   textures its parameters bind, where both sides hold the root, its physical material, each instance of its chain's
   scalar and vector values, each bound texture's format and size) and rejected as `another version` with what
   differs.
4. `pinned` (`pins {path: map}`): the map named, found with `find`'s spelling rules; its import is `startup`.

A source is `{path, how, package, file, sha256, cls, bytes, objects, differs, notes, rejected [{package, why,
differs}]}`; `how: unavailable` adds `code` (`not-indexed`, `not-held`, `level`, `refused`, `no-compatible`) and
`words`. `bring(dest, sources, opener)` brings each map's paths in one closure (what the destination holds or a bring
brought is reused, so a dependency comes once), refuses an unavailable source (`Unavailable` with its code) and a map
whose file is not the one chosen (`source-changed`); `changed(sources)` lists those. `lookup(cache, game, paths)`
gives the entries (with their chains' instances) and its notes: `materials-not-scanned` where the cache has no index
(every holder was read now; Cache everything or `mapmaker looks material --scan` makes it), `materials-stale` where
the install changed since.

**Whether a material can be offered on a piece** ([material_fit.py](../tools/viewer/material_fit.py), from an entry
alone): `fitness(entry, use)` for `use` `plain` (a made shape), `fracturing` (a made wall, breakable floor or roof) or
`ground` (a ground shape) is `{path, use, status (offered | refused | unknown), evidence (played | measured | inferred),
reasons [{code, words}], notes [{code, words}], repeat {u, v, source} | null, tiling, destroyed, facts {factories,
permutation, blend, twoSided, lighting, staticLighting, fracturedFlag, drawn {plain, fracturing}} | null}`. Refused: `not-indexed`,
`level`, `refused`, `shaders`, `failed`, `no-static-lighting` (F-594); unknown: `shaders-unknown`, `usage-unknown`.
Notes: `not-drawn-so`, `masked`, `see-through`, `two-sided`, `unlit`, `paint`, `imported`, `variants`, `no-repeat`,
`bands`, `repeat-ambiguous`, `repeat-unknown`, and on a fracturing piece `break`; `destroyed` is the entry's `twin`, the
`DestroyedMaterials` entry F-592's rule writes. Index version 2 gives an entry its root's `usage` for it.

**The Build's hook for materials by name** (the first half's, for EXP-193's trial; the compiler writes it since the
second half, section 25a): a native
edit copy of a made piece may carry `materialSlots` `[{slot, material {path, source}, destroyed? {path, source} |
null}]`, `source` being `choose`'s `{how, package, sha256, cls}`. `transplant.stage_edit` brings every named source
(`material_source.stage_named`; its report's `namedMaterials`: `bring`'s, refused as `donor-changed` for a file that
changed and `no-donor` otherwise); the copier carries the key to `frac_walls.add_walls`, where `named_slots` writes
`Materials[slot]` and, where the row names `destroyed`, `DestroyedMaterials[slot]` (null: an empty entry), growing a
list with empty entries; a row without `destroyed` writes an empty entry too (since the second half: the donor's
entry is never left on a named slot, F-592), and a plain piece refuses one. A copy without the key builds as before.
The Build's own `transplant` step runs the staging tool for foreign pieces, effects, sounds, faces or skins, and since
the second half for named materials that are not the map's own.

## 25a. Materials by name on a made piece's zones (project schema 24, prefab schema 12; 19 December 2026, stage M2, second half)

**The record** ([made_materials.py](../tools/viewer/made_materials.py) and [made_materials.js](../tools/viewer/web/made_materials.js),
one rule on the shared [made_material_cases.json](../tools/viewer/tests/made_material_cases.json)). Only a free-form
made piece (`free: 1`: fracWall 5, fracSlab 4, ground 5) names materials; a zone is `{material: {game: path},
mapping?}` (`mapping` a uv_mapping value). The zones:

| Kind | Zone | Where it lives | Offered |
| --- | --- | --- | --- |
| wall | a face's surface, `A.surface`, `B.surface` | `wall.sides.X.surface` | yes |
| wall | a face's band (the base band at its foot), `A.band`, `B.band` | `wall.sides.X.band` | yes |
| wall | a face's trims alone (its trims' strips, the crown on its side among them), `A.trim`, `B.trim` | `wall.sides.X.trim` | yes (since stage M3b, 19 December 2026) |
| wall | the trim (every trim and cap slot no face draws: both faces' trims and the caps, after a face's own) | `wall.materials.trim` | yes |
| wall | `inside` (the faces a break shows: the look's interior slot; named, mapped by its material's own repeat, each face by its own plane, since stage M3b) | `wall.materials.inside` | yes (since stage M3a, 19 December 2026: the Build lights those faces as the game's walls', F-830) |
| wall | `caps`, `ends` | `wall.materials.<zone>` | no: left to the look, warned |
| floor or roof | `top` (with its edges: one slot), `underside` | `slab.materials.<zone>` | yes |
| floor or roof | `edges`, `inside` | `slab.materials.<zone>` | no |
| ground shape | `top` (with its sides: one slot) | `ground.materials.top` | yes |
| ground shape | `sides` | `ground.materials.sides` | no |

A face's entry in `sides` is a letter or `{look, side}` as before (what the face shows), or `{base?: <letter or
{look, side}>, trims?: 'none' | <letter or {look, side}>, surface?: zone, band?: zone, trim?: zone}` with its trims or a
zone: `base` is what it shows (absent: its own side). So every value saved before reads unchanged. `trims` (stage M3b,
the plan's 12.2) is not a zone but the face's shape: what its trims are apart from what it shows, a side of the wall's own
look (a letter), a side of another look, or `'none'`; absent, those of what it shows. A wall's numbers hold no `trims` of
their own (`trims-field`): the shape reads them as the Build's numbers' `trims` (`stripped`, `trims_of`), and
`set_trims(generated, X, value | None)` sets one. **The crown:** a look's crown is among its sides' trims, so it is each
face's Trims (the plan's section 40, answer 2): `X.trim` names face X's trims alone, and the older one-a-wall
`materials.trim` keeps reading as before, taking every trim and cap slot no face draws, after any face's own `trim` in
`ZONE_ORDER` (a face naming its own takes its slots first; the wall's trim loses them, warned, where its material
differs). No slot is made: where a look draws both faces' trims and its caps in one slot (the Bar's and most looks'), a
face's trims named alone show on the other face's trims and the caps too, noted (`zone-shared`, its row's `shared`
naming `B.trim` and `caps`); a face whose trims come from another look has that look's slots of its own, so its trims
take a material alone (a limewash coping on one face of a sandstone wall).
Naming the surface alone takes the band's slot too; naming the band apart puts its own material there. A zone may
name a material made from the user's pictures instead, `{material: {asset, revision}, mapping?}` (section 27g, stage
L4a), on every zone a game material is offered on. A malformed zone makes the record malformed (the compiler leaves the piece out, the record
kept: `zones-free`, `zone-unknown`, a path the rule of section 24's asset_refs refuses). `set_zone(generated, zone,
entry | None)` and `zone_of` set and read one zone (clearing a face's last zone gives back its plain value).

**The slots** ([made_zones.py](../tools/bake/made_zones.py) and [made_zones.js](../tools/viewer/web/made_zones.js) on
[made_zone_cases.json](../tools/bake/tests/made_zone_cases.json)). A zone takes the slots the look already draws it
in; no slot or section is made. A wall's face takes its side's face slots (of the look the face shows: another look's
after the wall's own, at its offset), its band the first of them where the face has two or more (a look splits a
face at its storeys: CROWN's band is 12 to 192 high on a 384 face, Bar's default the same; looks differ by their
catalogue `splits`), its trims (`X.trim`) the slots of the trims its `trims` names (those of what it shows; a side of
another look that look's after the faces' looks, one look once; none for `'none'`; a face whose look draws no face of
its own there keeps its look's), the trim every trim and cap slot no face draws, `caps` (no zone: what a face's trims
are told they share) the caps' slots no face draws, `inside` the interior slot; a slab's top and underside one slot
each; a ground shape's top its one slot. A slot two named zones take goes to the first in `ZONE_ORDER` (`A.surface`,
`A.band`, `A.trim`, `B.surface`, `B.band`, `B.trim`, `trim`, `top`, `underside`), the other warned
(`zone-shares-slot`) unless the material is the same; a slot an unnamed zone draws in too is noted (`zone-shared`; a
face's trims share with the other face's and the caps, never with the wall's trim they are part of).

**A face's trims in the Build** ([wall_profile.py](../tools/bake/wall_profile.py) `faced`, stage M3b). The Build's
numbers' `trims` (`{A?, B?}`: `'none'`, a letter or `{look: {mesh, measure}, side}`, in `wall_profile.tidy_trims`'
spelling, its looks' recipes put in by `looks.resolved`) gives a face the outline across its side from those trims: a
side of a look is that look shaped alone at the wall's faces and heights with the face showing that side (as a face of
another look is), its trims' strips in their own slots and textures, its face strips in the face's own slots by height
(what the face shows: its slots, textures, storeys' splits and texture rise); `'none'` is `flat_side`, one strip on the
face's plane from foot to top. A trims look's slots come after the faces' looks' (`faces` names it `'<face>.trims'`,
with `face`, where no face shows it: its donor's materials and paint, wall_faces.face_donors and frac_walls.painted).
The caps, ends, inside faces, collision, cells, seed, colours and lightmap stay the body's; the outline is checked whole
(`thickness`). A face whose look draws no face there keeps its trims (the compiler warns `trims-no-face`); a face with
none is noted with how far in from its look's trims it stands (`trims-none`). The page's mesh (`GET
/generated/fracwall.glb`) takes the same `trims`.

**A wall's fragments** ([wall_fragments.py](../tools/bake/wall_fragments.py), stage M3b). A free wall's numbers may
carry `fragments`, `'smaller'` or `'larger'`: the cells a break cuts it into are its look's scaled by 1/sqrt(2) or
sqrt(2) each way (about twice or about half the fragments, its mesh about as much heavier or lighter), kept inside the
range of the game's own walls (42.6 to 153.6 along, 42.8 to 189.9 up: no preset makes a piece no game wall has); its
jitter (every look's 0.3) and its seed stay, so it breaks the same way each Build. Left out (or null, which the
compiler takes out), its look's cells: the outline, collision and fragments as before. It sits in the wall's numbers,
not in its materials: it is the body's (the plan's 12.3), and a saved look that keeps a wall's look-bearing fields
keeps it. Another value is refused (`malformed` with `field: fragments`, the piece left out); one the Build makes is
noted (`fragments-preset`: its cells, about how many fragments against its look's). The page's mesh takes it as is.

**The compiler** ([zone_edits.py](../tools/editor/zone_edits.py), a compiler family). Every zone is judged before
anything is written, from the capture of the index's entries (`material_source.capture`, once per compile): the
fitness rule (section 25) for `fracturing` (walls, floors, roofs) or `ground` (ground shapes) decides. Left off, the
zone keeping its look's own, each a warning naming the piece, the zone, the material and the reason:
`material-refused`, `material-unknown`, `material-missing` (`not-indexed`: no map holds it), `zone-not-offered`,
`custom-material-missing` and `custom-material-use` (a material from pictures not captured, or its use's base not
offered: section 27g), `zone-empty`, `zone-shares-slot`, `materials-look` (the look's slots unknown); with no index,
`materials-not-scanned` (what makes it: Cache everything, `mapmaker looks material --scan`). The rest are noted
(`named-material`). A named zone lowers into the copy's `materialSlots` rows, in slot order: `{slot, material {path},
destroyed {path} | null}` on a fracturing piece (its twin `<material>_Destroyed` where the index's entry names one
the index holds, else null: no entry), `{slot, material {path}}` on a ground shape. Its mapping: the zone's own, else
the piece's explicit mapping of that role, else the material's default for a tiling material (`{mode: size, u, v,
world: true}` at its repeat: it runs on across joins), else the look's; the trim keeps its strips' own. A wall's
inside (stage M3b, KB-153's fix) lowers into the numbers' `insideMapping`, `{mode: size, u, v}` at its material's own
repeat (a material from pictures' own; 192, a storey's height, along an axis it gives none on), which
frac_wall.mapped_inside lays on each face inside the wall by its own plane (an upright one across the wall and up its
run, its picture standing up; a level one along its run and across the wall), not aligned to the world; a record's own
`insideMapping` is not taken, and a wall naming no inside material keeps its look's mapping there. A wall's face
zones lower into the numbers' `slotMapping` `[{face, slots, surface}]` (frac_wall.mapped_faces applies each over its
slots' own heights: `{mode: size, modeV: fit, ...}` repeats along the wall and fits the zone's height once, its
picture's foot at the zone's foot), a slab's and a ground shape's into `mapping.surfaces[role]` (a ground top into
`top` and `sides`). The report's `namedMaterials` lists the rows and `namedTable` the capture's state.

**The Build** ([build_materials.py](../tools/editor/build_materials.py), [build.py](../tools/editor/build.py)): the
capture is taken once as an attempt starts and the compile reads it; after the native edit exists `choose` gives
each row's material and twin its source in the map being built (`material_source.choose_named`: the map's own, an
always-loaded package's, the lightest holder, a twin from its intact's map), takes a material no source is had for
off its slots and a twin none is had for out of its row; the staging step runs when any source is not the map's own,
and brings each material once (and its twin). The manifest's `namedMaterials`: `{version, indexed, stale, notes,
materials [{path, how, package, sha256, file, cls, bytes, objects, zones [{actor, zone}], twinOf?}], maps, objects,
bytes, leftOff [{path, code, words, twinOf?}]}`; a holder's file that changed since makes the build stale
(asset_pins.build_changes: `material-source`). The package's info (builds.py `named_weight_of`) and the build window
say what they add beside the assets; `mapmaker check size` too, each material once per map.

**The page** reads the same lowering: `POST /materials/zones.json {generated}` gives `{kind, slots [{slot, path} or
{slot, asset, revision, digest}], rows, slotMapping?, surfaces?, zoneHeights?}` (zone_edits.page_answer on the
server's capture, a material from pictures read from the store as it is now: material_page.Live; its row's `label` is
its name and id; `zoneHeights` [{face, slots, heights [bottom, top] or null}] a wall's mapped face zones' heights in
the piece's frame, those frac_wall.zone_heights maps each over, where the page stands a zone's texture handles),
and `POST /materials/records.json
{paths}` the materials' records and textures in /library/materials.json's shapes; the page puts the mappings into the
numbers its mesh is made from and the records on the slots, in the map view, the prefab builder, the Add panel's
cards and the pointer ([made_zone_wiring.js](../tools/viewer/web/made_zone_wiring.js), the answers kept in
editor_state's `zoneAnswers` by made_free.js `zoneKey`). A material it can't draw falls back to the look's own, the
piece's row saying so. Test hooks: `setZoneMaterial(id, zone, path, mapping)` and `zoneMaterialOf(id, zone)`.

**The page's rows (stage M4; 19 December 2026).** The read-only line is gone: the Wall, Floor, Ground and Room sections
show a row a zone ([zone_rows.js](../tools/viewer/web/zone_rows.js) `ZONE_ROWS`, filled by
[zone_rows_wiring.js](../tools/viewer/web/zone_rows_wiring.js)). A wall: its face rows (a face's Choose… opens the
look picker with a Looks side, which sets the face's look whole and takes its surface and band out, and a Materials
side, which sets its surface alone), a Band row under a face whose look draws a band (a face naming its surface alone
shows its band "with the surface"), one Trims row for the wall (the record keeps one `trim` zone; its strips on both
faces), and under the Body fold what a break shows (settable since stage M3a) and its fragments (a zone moved from
made_materials.js `LATER` into `ZONES` switches its row on). A floor or roof: "Top and edges", its
underside under a fold; a ground shape: "Top and sides". A row's Choose… opens the picker on its Materials side (a
band's and the trims' with no Looks side), its reset icon gives the look's own back; a choice or a reset is one undo
step on the piece and the pieces a look change takes (made_looks_wiring.js `lookTargets`; a room's rows: its walls),
recorded immediately, including changes to the zone's texture mapping. Saving and undoing work while the server
reads the new materials. The drawing waits for the slots, and a later edit invalidates the pending draw.
A row's warning repeats the server's row (`zone_rows.js
warnOf`: refused, unknown, missing, empty, lost, left, and a zone sharing slots). A row clicked is picked
(`editor_state.zoneActive`): the Texture mapping fold then shows and sets that zone's own mapping (its Original the
mapping the Build gives its material: the answer's `slotMapping` or `surfaces`), its handles in the view the same under
Snap, a drag drawn from the answer with the new mapping put in (`zone_rows.js previewAnswer`) until the server answers;
the fold's new mode Along is `{mode: size, modeV: fit}`. I with a row picked starts the eyedropper: a click takes the
material of the section hit (the part of the piece under the pointer, its slot read from the drawing), judged by
`POST /materials/offer.json {on, paths}`; one not offered leaves the zone as it was and the hint line says why;
Shift+click on a face's row takes the wall's whole look. Test hooks: `zoneRowsState()`, `zoneActive()`,
`pickerSide(side)`; `lookPickerState()` gives `side`, `sides`, `title` and the Materials side's `materials`.

**A face's Trims line and the Body fold (stage M3b; 19 December 2026).** A made wall's face shows a Trims line under
its rows (`A.trim`, `B.trim` in `ZONE_ROWS.fracWall`), always, since every look has trims to take off: As the look,
None and Choose… ([zone_rows_wiring.js](../tools/viewer/web/zone_rows_wiring.js) `trimsRowOf`; the pure rules in
[wall_body.js](../tools/viewer/web/wall_body.js)). None writes the face entry's `trims: 'none'` and drops a material
named on that face's trims (it has none left to show); Choose… opens the look picker in face mode titled "Trims for
face N", its Looks side giving the face the trims of another look's side (a side of the wall's own look written as its
letter, `trimsValue`) and its Materials side a material on that face's trims alone (`X.trim`), which the line then
names with its reset; As the look takes the face's trims back. Each is one undo step on the piece and the pieces a look
change takes, kept through `changeWallFaces` (made_looks_wiring.js), so Save, Duplicate, copy and paste, Match,
Select all of a kind and a prefab keep it with the record; Mirror across a wall's thickness is a mirror along it and a
half turn (mirror.js), so the record's faces keep their trims and the face of no trims looks the other way. The Body
fold holds the wall's one Top and trims row (`trim`, "both faces": every trim and cap slot no face's trims name), its
Inside row and the Fragments choice (As the look, Smaller, Larger: `FRAGMENT_CHOICES`, one undo step, the words saying
what a break then makes). The mesh drawn is the server's for the new numbers (made_free.js `freeNumbers` sends `trims`
and `fragments`): no second rule in the page. Floors, roofs and ground keep their one row each; a room's rows set its
walls. Test hooks: `zoneRowsState()` rows give `trims` (`look`, `none`, `other`) and `line`; `fragmentsState()` gives
`{value, words}`. The browser check `wall-body` (the `materials` run) holds it, Select all of a kind and the room's
rows with it.

**The map maker**: `materials={zone: path}` on `d.wall`, `d.slab`, `d.ground` (`A`, `B` for a face's surface; a value
a path, `{game, mapping}`, a material from pictures `{asset, revision, mapping?}` or a zone; piece_sources.zoned); the
change list's `material` operation (`target`, `zone`, `material` a path, `{asset, revision}` or null, `mapping`), and
`materials` on `wall`, `slab` and `ground`; `mapmaker looks material --on
wall|floor|ground` by the fitness rule; `check project`'s `materials` part; `inspect`'s `materials` by zone;
`needs`' rows of role `material`; the build's answer (`namedMaterials`, `material-left-off`) and the proof of a
build stale when a material's map changed (`stale-materials`).

**The map maker's trims and fragments (stage M3b; 19 December 2026).** `d.wall(..., trims={face: value},
fragments=...)` on a map's and a prefab's document ([piece_sources.py](../tools/mapmaking/piece_sources.py) `bodied`):
a face's value `'none'`, a side of the wall's own look (`'A'`, `'B'`, or that look with a side, written as its letter),
or another look with a side (`{look, side}`, the look a catalogue entry or a `{mesh}`), into the record's face entries
(made_materials `set_trims`); `fragments` `'smaller'` or `'larger'`. A value the rule refuses is a `ValueError` naming
the face or the field, nothing added. The change list's `trims` operation (`target`, `face`, `trims` none, A, B,
`{look, side}` with the look a mesh or a look's name or words, or null) sets one face; the `wall` operation takes
`trims` and `fragments`, the `made` operation `fragments`, the `material` operation the zones `A.trim`, `B.trim`, `trim`
and `inside` ([change_lists.py](../tools/mapmaking/change_lists.py), [change_things.py](../tools/mapmaking/change_things.py)).
`inspect` gives a made wall's `body` (`{trims, fragments}` where it names them) and says them on its line
([project_view.py](../tools/mapmaking/project_view.py) `wall_body`); `apply` refuses a value the record's rule refuses
(`bad-trims`, `bad-made`), nothing written; `mapmaker compile` answers the compiler's words for them (its warning
`trims-no-face` a finding, its notes `trims-none` and `fragments-preset` counted in the answer's `notes`, their words
in the kept compile report); `needs` reads a record as the Build does
(made_materials `stripped`), so a face naming a material, or taking its trims from another look, asks for that look's
map ([project_needs.py](../tools/mapmaking/project_needs.py)). The skill's `references/pieces.md` "A face's trims and a
wall's fragments".

### The picker's list of materials for a kind of piece (stage M4; 19 December 2026)

`POST /materials/offer.json {on (wall | floor | ground), paths?}` ([material_offer.py](../tools/viewer/material_offer.py),
the runner's `offer` in [material_index.py](../tools/viewer/material_index.py)) answers every game material of the
index judged by the fitness rule (`material_fit.fitness`, the use `material_index.ON_USE[on]`) for the install the
editor builds for: `{on, use, total, offered, refused, levelOwn, kinds [{key, words, count}], rows, stale, summary}`.
A row is `{path, name (readable), kind, tags, tiling, repeat [u, v] | null, source, maps, bytes, twin, swatch,
walls (sections of game walls and floors drawn in it), status (offered | refused | unknown), evidence, notes,
imported, why?, code?}`; rows not offered come last, each with the fitness rule's reason; an `unknown` status is not
offered (the compiler warns `material-unknown` of it). A level's own materials (`TheWorld.`) are counted in
`levelOwn` and left out. `kind` is the material's kind by its name, colour texture, tags and package
(`material_offer.KINDS`, in the picker's group order). The whole list is computed once an index (about 0.1 s for
5,000 materials, about 1.5 MB of JSON) and kept while the index's file is unchanged. With `paths` (at most 64) it
answers `{rows: {path: row}}` for those alone (a path the index lacks: refused, `not-indexed`), which the
eyedropper asks of the material of the section clicked. 409 `materials-not-scanned` until the index exists; 400 for
an unknown `on` or bad paths.

## 25b. Ground paint

Project 25 and prefab 13 store ordered edits on a single added ground component. See the
[record example](../tools/viewer/tests/surface_paint_cases.json), the [shared Python reader](../tools/bake/surface_paint.py)
and [agent examples](../tools/mapmaking/skill/references/ground.md). A painted patch is a
free-form ground request v5. A supported v2 patch converts at its existing thickness and height
on the first effective stroke. Inspection and dry runs keep the source unchanged.

- `surfacePaint` v1 on drawn ground has one `top` in `surfaces` with local origin [0, 0].
  The native recipe `vp-terrain-sharp-dirt` v1 requires the GroundForest dirt material
  on grassPlaneFlat, measure 1, with the original parameters. Build checks the resolved binding
  and shader. Named replacements use the texture brush below.
- `fill` sets earth or grass within its saved clip. `paint` moves the weights toward that layer
  and `erase` toward the original. Stroke paths contain pairs in local game X and Y, with breaks
  between paths. A point is a dab. Store the resolved diameters, degrees, strength and hardness
  in [0, 1] for the last two, seed and clip bounds [x0, y0, x1, y1]. Replay never snaps again.
  Apply maximum coverage within a stroke and blend separate strokes in order. On the two-layer
  native recipe only top red changes. The leaves layer adds the green control.
- A document admits up to 20,000 strokes, 200,000 points and 8 MiB of compact paint JSON.
  [Mesh planning](../tools/bake/paint_mesh.py) checks a 60,000-vertex limit on native paint.
  The [field sampler](../tools/bake/paint_field.py) bounds local work. The compiler passes the validated record into the lowered
  v3 ground numbers. POST `/generated/ground.glb` takes that ground object in `{ground}` so a
  long path fits in the body. Unpainted patches retain GET and their existing geometry.
- A painted copy uses carried format 2. Preserve the clip through resizing, translate it with
  a pivot change and reflect it with the path on mirror. Invalidate baked results even for a
  fractional change of a control point. Build options and the agent forecast report added
  render vertices and triangles separately from user asset bytes.

### Independent ground textures

For a patch, block or ramp below 60 degrees, a brush can take an independent source.
Use `POST /materials/offer.json` with `{"on":"paint"}` for static pictures or
`mapmaker looks material --on paint`. Give the stroke a `source` material reference and
optionally a size `mapping` with signed repeats and turn. The editor and mapmaker write
`mode: baked`, recipe `texture-ground` v1, standard detail. The palette's `material` and first
layer (`base`) both name the original top assignment or look. Subsequent layers are
`paint1`, `paint2` and so on in order of creation. Each carries its own source and mapping.
Stored strokes name their layer. Erasing restores the base, whose UVs follow the top mapping.
The older `baked-ground` and tiled palettes remain readable.

Preview and Build use the [same sampler](../tools/bake/baked_pages.py). POST
`/generated/baked-pages.json` takes lowered `ground` numbers and an optional `known` array
of page keys. Reuse matching textures and read changed images from the returned pages.
The new grid normally spans eight tiles per axis per 512² page. Beyond 256 pages it reduces
density while retaining the footprint. Page slots follow all original slots. Build writes
opaque colour, normals and packed maps, preserves the assigned sides and uses the receiving
material's physical response where present. See [EXP-225](experiments/EXP-225-texture-brush.md).

## 26. A placed model (project schema 23, prefab schema 11; 18 December 2026, asset library stage L1b)

A model of the user's assets (section 24) stands in a map or a prefab as a made piece of kind `model`: an added record
(a prefab's piece) with the usual `id`, `actor`, `from`, `components`, `location`, `rotation` and optional `flags`, and

```json
"generated": {"kind": "model", "version": 1, "model": {"asset": "market-stall", "revision": 3}, "scale": [-1, 1.25, 1]}
```

- **`model`** names the asset at the revision last seen when the record was saved (asset_refs's form: the asset's id
  and a whole revision). The Build takes the asset's current revision when it starts (section 24's capture, D5) and
  says in its report which it took.
- **`scale`** is the placement's own: three finite numbers, each 0.01 to 100 in size, a negative one mirroring that
  axis; left out, identity. The asset's `size` (section 24) multiplies it.
- **Nothing else** is in it: a field the check does not know (a cut, a file, a digest, a package index, a size of a
  copy's kind, blasts) is refused, so a client can never hand the Build a resolved path or the compiler's cut. One
  check on every side, [asset_refs.py](../tools/viewer/asset_refs.py) `model_problem` and its page twin
  [asset_refs.js](../tools/viewer/web/asset_refs.js) `modelProblem`, held to one case file,
  [model_record_cases.json](../tools/viewer/tests/model_record_cases.json): the compiler, the prefabs' check
  ([prefabs.py](../tools/viewer/prefabs.py) `check_made`), the Build's and the page's (`project.js` `validAdded`).
  A record it refuses is carried unchanged by the page and left out by the compiler with its reason.
- **Not on a model:** a top-level `sizeBy` (its size is `generated.scale`), `state` and `blasts`. Each is refused with
  its reason. A model breaks as its asset says (section 24a); its `durability` is read by its shape (section 26.7).
- **`from`** is only a hint (section 25's donor): the compiler chooses the copy's donor in the map being built each
  time, so neither a project nor a prefab is tied to the map it was placed on.

### 26.1 How a placed model is compiled and built

- **The donor.** [model_donor.py](../tools/viewer/model_donor.py) `choose` (and its page twin `chooseDonor`, both held
  to [model_donor_cases.json](../tools/viewer/tests/model_donor_cases.json)): a piece of the map's own level, of class
  `XComLevelActor` or `StaticMeshActor`, one mesh component, collision on, a mesh with simple collision, actor scale one
  and its component not set off, shown, of no assembly; the hint taken while it is one, else the lightest (an
  `XComLevelActor` first, then fewer materials, no paint, then its path). A map with none leaves the model out
  (`model-donor`) saying what to do. A New map's starter planes and the blank stage's plates lend; nothing is read of
  the hint's map, so neither a project nor a prefab ever asks for a map because of a model.
- **The compiler** ([model_edits.py](../tools/editor/model_edits.py)) leaves a model out, its record kept, with a code:
  `malformed` (its request, `model_problem`'s reason), `durability-kind`, `model-field` (a state, blasts, a partner or a
  tint set on it), `model-missing` (the build's capture lacks its asset: missing, newer, unreadable or damaged, with
  the store's words), `model-donor`, `model-lightmap` (one triangle's chart past the limit at its light density). Its
  notes: `generated-model`, `model-revision` (the record names another revision than the one taken), `made-model-cut`,
  `model-quick-light` (KB-41). Its copy stands in its own geometry's box at its scale, takes none of its donor's lights
  or loot, and its flags are its roles (below) with its own over them. It is listed in a building floor as a made shape
  of the structure role is (KB-170): by that box and its asset's collision, never its donor's box, collision or saved
  listing, in the map's buildings left as they are (`list_made_walls`), made and edited; with `hidesWithFloor: true`
  (section 15, carried to each of its copies) though it collides with nothing. Its copy keeps its donor's component,
  and so its cutout flag: a floor lists it by that flag (on its lowest floor, cut down to its highest). The editor's
  cutaway lists it the same way (`floor_listings.js`; its template's `cutout` its donor's, `model_wiring.js`
  modelSource; KB-202). One that neither collides nor is asked,
  standing in a building floor of the map or of one of the project's own buildings (F-982), is warned of
  (`building-floor`): it stays drawn when that floor hides.
  One that collides with its Floor on is a deck (`made_cursors.is_deck`): the compiler's cursor floors and the
  Build's (`build_slabs`, its fixture's `nativeCopies.madeCursors`) break under each of its tops (KB-172, F-980).
  Its tops are the tiles the forecast makes a floor on it ([model_tiles.py](../tools/bake/model_tiles.py) `tops`, from
  its whole collision at its pose on the map's tile grid), each from the underside of the solid under it along the
  tile's middle line (a gap narrower than 150 taken as solid) to its top, over the tile cut to its collision's box,
  joined where they meet (`made_cursors.deck_slabs`): its first copy's request carries them (`build.tops`), and the
  compiler's ladder and floor checks count each top as a flat piece's (`floor_edits.added_floors`). A deck's top whose
  solid reaches its foot (a solid block, a step) breaks nothing within half a storey of the floor's bottom, as the
  game's maps keep their floors over a raised solid platform. The report's note `model-deck` says the tops and breaks.
- **The report** gains `models` (a row a placement: `placement` (its id, else its actor), `actor`, `asset`, `named`
  and `revision` (the record's and the one taken), `digest`, `scale`, `key` (its variant's), `cuts` (the copies' names),
  `donor`, `hint` (whether the record's `from` was taken), `slots`, `sections`, `mirrored`, `collision`) and `assets`
  (each asset the capture holds: `kind`, `id`, `state`, `revision`, `digest`, `placements`, `reason`).
- **The Build's request** of each copy is the record's `generated` with the compiler's `build`: `{digest, cut: [k, n],
  placement, roles, collides, box}` (`roles` the five flags as [piece_flags.py](../tools/viewer/piece_flags.py)
  `model_roles` gives them: a structure's, or scenery's with collision `none`, with a floor where it collides and its
  record breaks into a wreck (`piece_flags.MODEL_WRECK`, F-776), the asset's `flags` over them; `box` the cut's box in
  its mesh's frame), and where it is a deck its first cut's `tops` ([[x0, y0, z0, x1, y1, z1]] in world units:
  `made_cursors.deck_slabs`). [model_writer.py](../tools/bake/model_writer.py) `check` holds it to those fields and
  the writer holds it to the capture (its digest and box).
- **What the Build writes** ([made_model.py](../tools/bake/made_model.py), [model_writer.py](../tools/bake/model_writer.py),
  [material_make.py](../tools/bake/material_make.py)): a mesh a variant (the asset's content digest, signed scale,
  collision mode, light density, cut), named `XComMapEdGeo.Model_<id>_<12 hex>[_<k>of<n>]`, a section a slot; each
  slot's instance `XComMapEdGeo.Materials.XMW_<id>_<12 hex of the asset's content>_M<slot>` and its textures
  `XComMapEdGeo.Materials.XMW_<id>_<12 hex of the texture's inputs>_<DIF|NRM|SPC>`, each once. The group `Materials`
  is a package export under `XComMapEdGeo` (68-byte entry, no generations), its objects' net indices after the meshes'
  and body setups', the package's count raised to take them. Actor and component at scale one; the copy retyped to
  `XComLevelActor`, shown, collision as its mode, flags written always. The copy tool's record (`<Map>.fixture.json`)
  lists each model copy in `generatedWalls` (`kind: model`, `asset`, `digest`, `placement`, `cut`, `scale`,
  `sections`, `slots`, `materials`) and what it wrote in `models` (`meshes`, `instances`, `textures`, `shared`).

### 26.1a The map maker's placed models

A map maker's generator places a model with `d.model(asset, x, y, z, deg=0, scale=None, tag=None, flags=None)` and
`p.model(...)` ([map_doc.py](../tools/mapmaking/map_doc.py), [prefab_doc.py](../tools/mapmaking/prefab_doc.py);
`hides=True` the record's `hidesWithFloor`), a
change list with `model` and `model-set`: the record above, at the asset's current revision, checked by
`asset_refs.model_problem` and against the workspace's assets ([model_assets.py](../tools/mapmaking/model_assets.py)),
its `from` and component the donor rule's choice on the map the generator runs on (a hint). Its checks read the
model's box as its asset's at its scale and its roles as its asset's with the placement's flags over them; the cover
audit judges it over its built cuts and warns of a face in a tile's cover gap by `compiler.cover_gaps`
([cover_checks.py](../tools/mapmaking/cover_checks.py)). `mapmaker check size` reads the manifest's `assetWeight`
(never weighing again); `mapmaker asset show` forecasts one placement with `model_weight.weigh` over the exports the
Build's own writers make of its mesh, collision and textures ([model_forecast.py](../tools/mapmaking/model_forecast.py)).
`mapmaker asset set <id>` ([asset_commands.py](../tools/mapmaking/asset_commands.py) `changed_record`, stage L1c)
changes a workspace model's `collision` (mode, cell), `light` (density, charts), `detail` and a slot's `glow`, or puts
a slot back to the file's own (`asset_store.reset_slot`), in one save through the store's validator at the record's
revision: a mode, a cell or a level is only ever the one given; with `--preview` nothing is written.

A model from Blender comes through [export_for_workshop.py](../tools/blender/export_for_workshop.py), the script the
release ships for an artist to run inside Blender (never imported by the editor): the selection's evaluated meshes,
triangulated, with their `UCX_`/`UBX_` helpers, tangents and an optional second texture set, in one `.glb`.

### 26.2 A build's capture of the user's assets (asset_pins.py)

Each build attempt captures the assets its document names once ([asset_pins.py](../tools/viewer/asset_pins.py)
`capture`), into `<attempt>/assets` beside the server's snapshot (at start, at each queue dispatch, a Resume's too), or
into `<work>/assets` for a build given an assets folder (`build.py --assets`, default the settings'). The folder holds
`pins.json` (`{schema: "xcom-map-workshop/asset-pins", version: 1, rows: [...]}`) and `models/<id>/asset.json` and
its files. A row: `{kind, id, state: ok|missing|newer|unreadable|damaged, named: [revisions the document names],
revision, digest, files: {name: SHA-256}}` (the last three when ok) and `reason` otherwise. Every file read back is
checked against its row. The table's digest (`table_digest`) is over the rows without `named` and `reason`.

- **The manifest** gains `assets` (`{version, digest, rows, tools: {assetModel}}`), `models` (the compile report's
  rows) and `assetWeight` ([model_weight.py](../tools/bake/model_weight.py): `{version, assets: [{kind, id, exports:
  [{kind: mesh|material|texture|light, name, bytes, disk, role?, placement?, collision?}], bytes: {by kind}, disk,
  memory}], disk, memory}`, from the final compressed package: `disk` the exports compressed alone in 128 KiB lzo1x
  blocks, `memory` their bytes; a texture once, a mesh once a variant, light once a placement). The build log says
  `assets: ...`, `models: ...` and `assets weigh ...`.
- **Staleness.** `asset_pins.build_changes(manifest, root)` lists each asset whose state or content differs in the
  assets folder `root` from the manifest's table (`{kind, id, built, now, words}`); a rename changes no content. Tactical
  Preview refuses a stale build; the package summary (`assetsChanged`), the baked light's record (`assets`,
  `assetsChanged`) and Play's result name the changes; an install warns. The queue's attempt rows and a job carry the
  table's digest as `assets`.

### 26.3 A model's collision and the tiles it forecasts (asset library stage L1c)

[model_collision.py](../tools/bake/model_collision.py) `make(geo, collision)` makes a model's collision once, in the
asset's frame (game units at its size, about its pivot), kept in the cache with its geometry as `geo['collision']`:
`{mode, cell, pieces, notes, leaks, closed, counts}`, a piece `{kind: box, lo, hi}` or `{kind: hull, part, points,
loops, miss}`. One that can't be made keeps `error` (`{code, message, limit, found}`) and the compiler leaves the
placement out with that code.

| Mode | Its pieces |
| --- | --- |
| `given` | the file's helpers: a `UBX_` box on the axes is a box; one turned in whole quarter-or-other turns becomes the hull of its eight corners (`collision-helper-turned`), one a parent's uneven scale skews too (`collision-helper-skewed`); a `UCX_` is the hull of its corners (`collision-helper-concave` when they are not convex). None usable: no collision, `collision-given-none` warned |
| `boxes` | filled boxes: the cells of a grid of `cell` units (12, 24 or 48) that a triangle touches, an empty cell more each way, the outside flooded and the rest solid, joined into boxes along x, then y, then z in a stable order, each box's sides drawn in to the triangles they hold (a thin sheet: 2 units about it). The grid is bounded before it is made (2^24 cells, `limit-collision-grid`) and the boxes after (8,000, `limit-collision-boxes`), both numbers given with the remedy. `leaks`: hollows the flood reached through a narrow opening (`collision-leak`, a note); `closed`: open space under or between parts the boxes fill, found at half the cell (`collision-closed`, warned: a doorway or a passage a coarse cell seals) |
| `hulls` | a true convex hull round each drawn part (qhull), at most 32 corners: a part whose hull needs more is built up from its farthest corners, its `miss` the farthest any corner lies outside (`collision-hull-built`); a flat or empty part has none (`collision-part-flat`) |
| `own` (stage C1) | the record's `boxes` (section 24), taken into the asset's frame (`own_boxes`: their centres less the pivot, centres and sizes times the size): a box on the model's axes, or turned by a whole number of quarter turns, is a box (its sides swapped on an odd one; the game's mesh takes it, as every box the Build writes, as a convex element of its eight corners); one turned by any other angle is the hull of its eight corners (`collision-own-turned`, a note): nothing is rounded to an axis. `closed`: the spaces the drawing leaves open (the half-cell flood of `boxes`' check, at half of 24) whose middles lie a unit or more inside a box or hull (`collision-own-closed`: a passage or doorway the boxes fill). No boxes: no solid (`collision-none`). `made['boxes']` keeps them in the asset's frame, which a wreck's offset takes along (`moved_boxes`) |
| `none` | nothing: scenery walked and seen through |

- **Placed** (`model_collision.placed(made, scale)`, the Build's and the forecast's): the placement's signed scale is
  baked in as into the mesh, the actor at scale one (F-319). A box stays a box under any scale (a mirror swaps its
  ends); a hull's corners are scaled and, under an odd number of mirrors, its faces' loops reversed so they face out.
  A turn stays on the actor: boxes are boxes of the mesh's frame.
- **The forecast** ([model_tiles.py](../tools/bake/model_tiles.py) `forecast(solids, location, rotation, origin,
  floor, roles)`): the Build's own tile emulation (`tile_world`, `tile_batch`, `tile_build`, `tile_rule`;
  [cover-build.md](native/cover-build.md)) over a world of flat ground at `floor` and the placed solids, on the tile
  grid whose lines pass through `origin`: `{corner, dims, tiles: [{tile, at, filled, partly, floor, cover: {-X|+X|-Y|+Y:
  low|high}, gaps, onModel}], filled, partly, floors, gaps: [{tile, at, ways}], counts}`. A gap is a free tile beside a
  filled one that gets no cover from it because that side ends 32 to 56 units into the filled tile (F-318).
  `model_tiles.words` says it in a line. Used by the compiler's `cover-gap` warning on a placed model (its place, turn
  and scale on the tiles the game counts: `origin` the map's `tileGrid.tiles`, a unit under its level volume's grid on
  every axis, `compiler_tables.tile_corner`; a side a unit or two from a tile's middle line is met or missed by the
  cover sweep as the game's grid has it, KB-135), by `mapmaker asset show` and `asset check` (one placement at its pivot on a tile
  corner: `data.collision`, `data.tiles`) and by `mapmaker check project`'s `models` part; the page may call it through
  a route of its own. It is bounded before it makes a tile (KB-163): a region (`model_tiles.region`: the solids' box,
  two tiles round it, the levels to two over its top) of more than `model_tiles.TILES` tiles (131,072) is
  `ForecastLimit`, a `made_model.ModelBuildError` of code `limit-forecast-tiles` with `numbers {limit, found, dims}`:
  an error of `asset show` and `asset check`, a 422 of the Tiles route, a note of the compile (the placement built as
  any), a skip of `check project`'s `model-forecast`.
- **Own boxes in the Build** (stage C1): mode `own` is a mode as the others are: its solids are in the variant's mesh
  (the content digest holds the boxes, so two placements of one asset and signed scale share one mesh and its body
  setup, and a change of the boxes alone makes a build stale, `asset_pins.build_changes`), baked under the placement's
  signed scale by `placed` (a turned box's hull under a mirror and an uneven scale too), given to the cut that holds
  its middle, forecast by `model_tiles` and weighed with the mesh (its body setup's bytes). The compiler's
  `generated-model` note says "the n boxes of its own", and a space they fill that the drawing leaves open is its
  note `model-collision-own-closed`. A wreck of mode `own` keeps its boxes on it under the breaking model's offset
  (`model_wrecks.placed`: `model_collision.moved_boxes`, sized, turned and moved with the wreck).

### 26.4 A model's slots in the game (asset library stage L1c)

[model_slots.py](../tools/bake/model_slots.py) works out what each slot becomes and says it;
[material_make.py](../tools/bake/material_make.py) (`WRITER_VERSION` 2) writes it:

- **Diffuse**: the base colour's picture times its factor times the vertex colours (`COLOR_0`, linear), once: one
  colour into the factor, varying ones painted into the texture through the first texture coordinates (wrapped),
  averaged in a texel several faces share. Where the emission (its picture times its factor and
  `KHR_materials_emissive_strength`) is lit, the emission's hue at full value, wholly from a mask of 0.25 and blended
  with the base colour below it, so the game's glow (Diffuse times the packed green times `EmsValue`, F-483) is the
  file's emission.
- **Packed mask**: red `(1 - roughness) * (0.35 + 0.65 * metallic)`, green the emission's brightest channel clipped
  to 1. `EmsValue` the slot's `glow`.
- **Notes** (`model_slots.notes`, `rows`), at the import (`facts.slots`), in the asset's geometry (`materials`),
  in `mapmaker asset show` (`data.materials`) and in the compile report once an asset (`model-<code>`, with the
  slot's name): `slot-glow` (the share of the texture that glows and its colour there before and after),
  `slot-glow-bright` (an emission brighter than 1, clipped, with the strength that keeps it), `slot-metal`,
  `slot-occlusion` (left out), `slot-opaque` (a MASK or BLEND slot drawn opaque), `slot-one-sided` (a double-sided
  slot drawn from its front), `slot-vertex-colour`, `slot-vertex-colour-shared`, `slot-library` (a slot naming another
  material, built with the file's own).

### 26.5 A model's mesh: tangents, joined corners and light charts (asset library stage L1c)

- **Tangents** ([model_mesh.py](../tools/bake/model_mesh.py) `frames`): the file's `TANGENT` where its primitive gives
  it (a direction under the node's and the placement's transform, its sign times -1 under each mirror: in the game's
  frame the sign is the file's, the frame's mirror and the game's v running the other way from glTF's bitangent
  cancelling), made square to the corner's normal; else derived as the made shapes' are and averaged over the corners
  that meet in place, normal, texture coordinates and sign, a flip of handedness keeping two corners.
- **Joined corners** (`assemble`): one vertex for corners equal in everything the mesh stores (position as single
  floats, packed tangent, packed normal and sign, colour, both texture coordinate channels as half floats after
  packing) within one section; sections in slot order, `first` an index's place, `minVertex`/`maxVertex` the
  section's own; the k-DOP triangles the same joined triangles. A layout counts a cut's corners before packing
  (`pre_keys`: what packing could join only lowers it). `made_mesh.assemble`, the made shapes', is unchanged.
- **Light charts** ([model_charts.py](../tools/bake/model_charts.py) `make`): `second` (the file's `TEXCOORD_1`, whole,
  finite, of area and not overlapping within a part, its islands repacked at world density), else `first` (the first
  set's islands joined through shared edges whose ends meet in place and texture coordinates; one that overlaps itself
  by more than 0.05 texel or has no area split), else `split` (pieces facing one of six directions laid flat, then
  single faces); the asset's `light.charts` (`auto`, `second`, `first`, `split`) asks for one, one that can't serve
  noted (`light-charts-fallback`) and the next tried. After packing, `check` reads the coordinates as half floats:
  every triangle placed, inside the rectangle, none overlapping another by more than half a texel (refused,
  `model-lightmap-check`, else); triangles of some area rounded to none are counted (`counts.collapsed`). A triangle
  that alone takes more than 1,022 texels a side is refused naming it (lower the density or cut the face); the
  density is never lowered.
- **Counts**: the layout's and the build's `counts` give `vertices` (joined), `corners` (three a triangle) and
  `charts`; the build's `charts` says the method and how many islands were split.
- **A file's unwrap too thin to light** (stage C1, KB-139 traced, F-822): `auto` passes over `second` where more
  than a quarter of the surface (by world area) lies in charts narrower than 2 texels at the asset's light density (a
  chart's width its area in texels over its longest side) and `first` leaves at least 10 points less of it so; the
  layout's note `light-charts-thin` gives both shares, and `tried` names `second` with them. `second` asked for is
  kept, the same said as a note, as is a thin unwrap `auto` keeps where its texture's islands are as thin. The page's light layout record gives `chartsWhy` (contracts 26.6, `model_light.py`
  VERSION 3): the asset view's Light section and its light chip's tip say which charts and why.
- **A placed model's sun shadow field** (stage C1, F-821): the relight's `--charted-copy <actor>` (beside its
  `--fresh-copy`, given by `native_copy.relight_command` for a section whose `generated` is `model`) has the fresh
  shadow map's distance field searched within each chart of the mesh's lightmap alone (`shadowmaps.chart_labels`:
  triangles sharing an edge in lightmap coordinates; `charted_distance`), its report `charted: true`. Before, a
  texel near one chart's border took the distance to the shadowed texels of the chart packed beside it wherever
  their points lay within the field's reach in the world (a box's faces across an edge): dark smudges on lit faces
  that moved with the packing. A map's own pieces and the other made pieces keep the whole window, their bytes as
  before.

### 26.6 A placed model's baked light, part by part (asset library stage L3a)

A baked Build lights each mesh of a placed model as its own component, a model cut into n meshes as n components. What
binds a part's light to the page's drawing of it is the identity of its **light layout**:

- **The light key** ([made_model.py](../tools/bake/made_model.py) `light_key`): 64 hex over the variant's key
  (`variant_key`: the model and mesh versions, the asset's content digest, the signed scale, the collision mode, the
  light density) and the chart method. Every mesh of a variant has it; two placements of one variant share it.
- **The layout digest** (`light_digest`, version `LIGHT_LAYOUT` 1): 64 hex over one mesh's triangles (their indices
  among the placed triangles, `<i4`) and their corners' lightmap coordinates as the mesh stores them (`<f2`, in 0..1
  of the mesh's rectangle). `cut_light(layout, k, density)` gives a mesh's triangles, rectangle and coordinates
  (`model_mesh.lightmap_coords`, the one rule `assemble` writes them by), from which the page's layout is made too.
- **What the Build records.** `made_model.build`'s `light` (`{key, layout, rect, triangles}`) goes into the copy
  tool's record of the copy (`<Map>.fixture.json` `generatedWalls`, `layout`), and the manifest of a baked Build
  (beside `builtActors`) gains `modelLight` (build.py `Build.model_light`, version 1): `{version, placements:
  [{placement, actor (the project's added actor), asset, digest (the content built), scale, key, parts: [{cut,
  actor (the built actor), layout, rect, triangles}]}]}`, the parts in cut order. A placement whose meshes the record
  or `builtActors` don't name in full is left out (the editor lights it live). A quick Build has none.
- **`build-light.json`** gains `models` where the manifest has `modelLight`: the same table with each part's built
  `component` (the one mesh component of its built actor, read from the package; null where it has none), and
  `pieces` holds each part's light as any built component's (build_light.py `components` reads the parts' components
  too, a cut model's among them). The cache's `light.json` is format 2 (`modelComponents`); one of format 1 is
  exported again where the manifest names models, and served as it is otherwise. A Build without models answers as
  before, byte for byte.
- **The page's light layout** ([model_light.py](../tools/viewer/model_light.py), version 1): `GET
  /assets/models/<id>/light.json?scale=x,y,z` (`Cache-Control: no-store`) answers for the asset as the store holds it
  now at that signed scale (six decimals): `{version, asset, digest, scale, key, density, charts (the method the
  layout took), triangles (the page mesh's), primitives: [{slot, triangles}] (its parts in order), cuts: [{cut,
  layout, rect, triangles}], none: 65535, url}`. It is worked out on the server with the Build's own `layout` and
  `cut_light`, never again in the page's code: the charts, the packing, the half-float rounding and the cuts would
  drift in a copy. Its file (`/cache-assets/<digest>/light-<code>-<16 hex of the key>.bin`, served as the cache's other
  files are) holds, for the page mesh's triangles in its order (`page_order`: asset_page's page GLB, those with area
  at scale one, by slot), each one's cut as `<u2` (`none` for one the Build leaves out as having no area at this
  scale), then each corner's lightmap coordinates as `<f4` pairs, the half floats the mesh stores, in the page's corner
  order (the placed triangle's corners 0, 2, 1). It is made once a variant and kept as `<cache>/assets/<digest>/light-
  <code>-<key>.json` and `.bin` (`code` twelve hex of the page mesh's and the layout's code), so 24 placements of one
  variant read one file and draw one geometry. A missing asset is 404, a scale out of bounds 400, a layout the Build
  can't make 422 with its code.
- **The page's mesh** of a placement keeps the cut boundaries: at scale one a vertex is its corner of the page mesh,
  and a part made at another scale (`made_models.js` `scaledArrays`, which leaves out a triangle of no area at that
  scale and names those it keeps, `kept`) carries `modelCorners`, its vertices' corners of the mesh at scale one
  ([model_light_rules.js](../tools/viewer/web/model_light_rules.js) `keptCorners`). A layout is read for the parts
  drawn only where it fits them (`layoutFits`: every corner within it).
- **The match rule** (`modelLightState`): in the Game look a placement is lit by the last baked Build's light only for
  an exact match, else live, and the Model section says "Live light: " and the first reason that holds, in this order:
  its asset missing; the Game look off; the Build's light (`unbuilt`: no baked Build of the project, `quick`, `unlit`:
  it relit nothing, `asking`, `failed`); `placed-since` (not in the project as built), `left-out` (in it, but the
  Build made no light of it: left out of the build, or named in part); its record changed since (`sized`: its scale or
  asset; `moved`: its place or turn, as for any added piece, whose light is the one baked where it stood; `changed`:
  another field that lights it; flags, prefab, partner and recipe light nothing, as `sameRecord` has it); `reading`;
  `asset-changed` (the content the page draws is not the content built); `light-changed` (a light changed since
  reaches it); `drawing` (its own mesh not drawn yet); `loading-layout`; `unreadable`; `layout` (the layout's key, its
  parts in order or a part's layout digest not the Build's, or a layout that does not fit the parts drawn);
  `part-missing` (a part's built component has no record in `pieces`, or the page could not place it); `no-lightmap`
  (a part's record has no lightmap, the sun's shadow alone: the Build gives a model a lightmap of its own only where
  its donor has a texture lightmap, F-572, and the page draws it live, as it does any added piece without one). The
  prefab
  builder says `builder`: it draws live light, and a prefab's test build is not drawn there; a prefab placed in a map
  is a placement of that map's project like any other. A baked placement says "Baked light: the last Build's" (", in
  n parts" for a cut one).
- **On the page** ([model_light.js](../tools/viewer/web/model_light.js), [baked_light.js](../tools/viewer/web/baked_light.js)):
  each placement is decided after each edit, undo, redo and Build (build_light.js's `plan`), its layout asked for only
  where everything before it holds, once for each asset's content and signed scale (an answer is kept by what it was
  asked for, so a late one lights only a placement still of that content and scale; one whose content is no longer
  the page's says `asset-changed`); a baked one's `bind` (`{model, key, parts: [the built components in cut order],
  layout}`) gives each drawn part a geometry whose every vertex takes its own cut's record (`modelBakedArrays`: the
  packed atlas's place by `packedAffine`, the scales, the mark 5 to 7), its parts at scale one sharing those arrays. A
  placement is one geometry for every placement of its variant and one layout file; each baked placement adds its own
  `bakedUv` (16 bytes a vertex) and scales (28 bytes a vertex), as each lightmapped piece of the map does. The test hook
  `viewer.modelLight(id)` gives `{baked, reason, words, parts, layout}`; `postHooks().baked().build.models` how many
  placements are drawn baked.
- **A Bake preview** (section 27f) is a baked Build of one model on the blank stage, and its light is this
  section's: its manifest's `modelLight` names the one placement and its parts, `build_light.read` reads its
  `pieces`, and `model_light.made` makes its layout, which must have the manifest's key and each part's layout digest.
  The page binds it as it binds a placement (`modelBakedArrays`, `bind`), through a baked light of its own (a stage
  instance of baked_light.js with its own atlases), so the map's baked light is never written. Its parts take mark 3
  (their sun baked, no live sun).

### 26.7 A placed model that breaks (asset library stages B0 and B1, 18 and 19 December 2026)

A placed model whose asset breaks (section 24a) is built as a game prop that breaks: the compiler makes its request
from the record ([model_breaking.py](../tools/editor/model_breaking.py)), the Build writes it
([model_breaks.py](../tools/bake/model_breaks.py)). A model whose asset stays whole is built the same bytes as before.
The findings are F-610 to F-617, F-710 to F-717 and F-729 to F-735.

- **The placement's `durability`** (project schema 24, prefab schema 12, grown in place): `indestructible` or 1 to
  2,147,483,647, held to one case file on every side ([model_durability_cases.json](../tools/viewer/tests/model_durability_cases.json):
  the prefabs' check, the projects' and the page's `validDurabilityOf`). Whether its asset breaks is the compiler's
  and the checks' to say: on a model that stays whole it is ignored with a warning (`durability-model-whole`).
- **What the compiler asks.** The first cut's request `breaks`: `{version: 2, health, invincible?, wreck?: {asset,
  digest, offset?: {move, turn, size}, slots?}, light?, presets, effect?, blast?, footprint?, burnsFirst?}`;
  every further cut's the same without wreck, effect and blast (it hides). The health is the placement's durability,
  else the asset's hit points. A preset no game run has shown is left out with a note (`break-preset-waits`), one
  unknown likewise (`break-preset-unknown`); a blast is warned of with its reach (`model-blast`: its `reach` from the
  model's middle and `beyond`, the least and the most it reaches past the sides of the whole model's collision box at
  its scale, `model_breaks.footprint`). A blast counted from the model's sides (the small one, F-729) carries that box
  as `footprint`, from which the Build places it. The wreck comes from the build's
  capture: a wreck missing from it, that breaks, whose collision can't be made or that is more than one mesh at the
  placement's scale builds as leaving nothing, warned (`model-wreck-missing`). The wreck's tiles after the break are
  noted (`model-wreck-tiles`: model_tiles.of_wreck, its roles the whole model's, F-776). The report's model row carries `breaks`
  {health, invincible, wreck, effect, blast, burnsFirst, cuts, bakedShadow}. With the asset's `bakedShadow` none every
  cut's request says `shadow: 'none'` and the note says it casts no baked shadow.
- **A placement built broken** (stage B3, the plan's D30; project schema 24 and prefab schema 12, grown in place): the
  record's `state: 'destroyed'` on a placed model (section 17's field, a prop's; a model has no damaged look). The
  compiler (`ModelBreaks.built_broken`, [model_edits.py](../tools/editor/model_edits.py)) builds it as its asset leaves
  it once broken: where the asset leaves a wreck, a plain placed model of the wreck asset at the placement's pose and
  signed scale, its geometry under the whole model's `wreckOffset` (the request's `build.offset: {move, turn, size}`,
  its variant key model_wrecks.offset_digest's, [model_writer.py](../tools/bake/model_writer.py) drawing the wreck
  under it), its roles the whole model's (model_tiles.wreck_roles: a floor by default, F-776) and its collision the
  wreck's: no destructible actor, no event, effect, blast or sound, lit by the bake at the wreck's own light density as
  any model (`model-built-broken` note; its tiles noted as `model-wreck-tiles`; the report's model row `builtBroken:
  {model, wreck, offset?}`). Where the asset leaves nothing, or its wreck is missing or breaks itself, nothing is built
  (`model-built-broken`, a warning for the latter). A state but 'destroyed', or a model whose asset stays whole, is left
  out with `model-state` saying why and what to do. A durability on it is ignored (`durability-built-broken`).
- **Its Floor** (F-776): the game keeps a prop's flags when it swaps its mesh, so a wreck's top is a floor after the
  break only where the whole model's actor saves `bPathColliding`, as the game's own props that leave a wreck to stand
  on save it. So a model whose record breaks into a wreck takes a floor over a structure's roles
  (`piece_flags.MODEL_WRECK`, in the page's contract as `modelWreck`), its whole model's top a floor too; its asset's or
  placement's Floor off makes neither a floor, built broken or swapped.
- **Groups.** A breaking model is breakable in a group that breaks together (an indestructible placement stays, as a
  prop's); a model of several cuts in no such group gets a break group of its own, numbered after the user's
  (`model-cuts-break`), so its actors break as one.
- **What it plays.** The native edit's `breakAssets` (`[{path, donor: {package}}]`, break_presets.DONORS: a map of
  the game's holding each) lists every effect, sound and impact definition the breaking models play; the Build keeps
  those the base map lacks and the staging brings each as an asset ([transplant.py](../tools/bake/transplant.py)
  `stage_edit`, its classes `BREAK_ASSET_CLASSES`; its report's `breakAssets` rows name what each brought, `names`).
  The blank base new maps are made on holds no impact definition, so it gets the one a preset names (F-733).
- **The presets.** Each effect writes its reference prop's whole parameter set (break_presets' tables, held row for
  row to the game's props of URB_Bar by a test, with the impact definition each action names); the fire is the car's
  lasting fire, on the destroyed event, the actor saving `TimeBeforeDeath` -1 so it stays in its destroyed state
  (F-712, F-713). `OFFERED` says which a game run has shown: the car's blast (EXP-194); the large blast, fire, metal
  and dust, shown as Rubble (EXP-198, F-724 to F-726); sparks, glass and splinters (EXP-201, F-739, F-763; the
  splinters' sound action runs, its wave not caught); and the small blast (EXP-201 played it counted from the model's
  sides, F-738), offered since stage B3, where the page draws its true reach (section 27h's on-model rows and
  reach.json). Nothing waits for a trial now (`XMW_TRY_BREAKS` still builds what a later preset's trial names). The
  small blast is one blast at the middle of the request's `footprint`,
  at its foot, of radius 48 plus the footprint's larger half (`edge`, break_presets.placed_blasts; F-729); the others
  are their own offsets from the pivot. Splinters, glass and sparks are made as their reference props' (Size_Z the
  whole height, `heights`; the impact definition, `impacts`: F-732, F-733); dust and metal stay as EXP-198 played
  them (EXP-201's make-up of dust as its prop's, F-762, was not taken). The table's `VERSION` is 4 since stage B3. A load replays a broken model's started actions as it replays
  the game's cars' (F-735, KB-136).
- **What the Build writes.** The copy retyped to `XComDestructibleActor` with no archetype, its component's archetype
  `Default__XComDestructibleActor.StaticMeshComponent0`; what its old archetypes saved (but their subobjects, its place
  and tag) written on the actor and the component, and `bPathColliding` and `bCanClimbOnto` written where the class
  defaults would change them. The actor saves `DestroyedEvents` (a `Hide`, or a `SwapStaticMesh` to the wreck first,
  then each event's action in order), `DamagedEvents`, a `Toughness` of its own under it (`Health`, `bInvincible`),
  `bDestroysSurroundingArea` false and, for a lasting preset, `TimeBeforeDeath`. An event saves `Turns` where it waits,
  then `Action`. An effect's action owns its `EffectCue` and an `EmitterInstanceParameterSet` of the preset's rows
  (colours, scalars, vectors; `Size_X/Y/Z` the model's half extents, `Size_Z` its whole height where the make-up says
  `heights` 'whole'), saves its `PositionAdjustment` where it has one and names the map's
  `XComDestructibleActorImpactDefinition` in `WeaponImpactDefinitions` where its make-up gives one; a blast's
  `RadialDamage` saves `DamageRadius`, `DamageAmount` and `Offset`; a swap's action owns its `StaticMeshCue` and
  saves `MaterialOverrideMode` `OVERRIDE_Keep` (and `bDisableCollision` for a wreck of collision `none`). The wreck is
  a mesh `XComMapEdGeo.Model_<id>_<12 hex>_W<n>`, made as the wreck's asset's at the placement's signed scale (moved
  first by the model's offset, [model_wrecks.py](../tools/bake/model_wrecks.py): a variant of its own), its sections'
  slots after the model's `n`, so the component's `Materials` are the model's and then the wreck's; it must be one
  mesh. The component's destroyed mesh-swap record names the wreck's mesh, unlit (`light` 'none', the default of
  every request, absent too: the Build bakes no light into a swap, F-711, and by day one texel of light reads as none,
  F-723) or one texel of the nearest lit piece and its shadow map ('even', a trial's).
  A gone model's baked shadow stays, as every game prop's does (F-710), unless the request's `shadow` is 'none': then
  the component saves `bCastStaticShadow` false, which `shadows.is_caster` reads, so the relight leaves it out of the
  scenes before and after the edit (no edit box of it, no piece relit for it), and lights it itself (F-850).
- **The record.** The model's row of `generatedWalls` gains `breaks`: `{version, actorClass, health, invincible,
  toughness, look ('gone' or 'wreck'), destroyed and damaged (the actions' exports), kept, presets {version, effect,
  blast, burns, lasting, footprint?}, plays [paths], shadow? ('none'), wreck?: {name, asset, export, box, collides, slots, offset, solids,
  triangles, vertices, placedBy?}, record?: {light, lightmap, shadowMaps, shadowMap?, piece?}}`.
- **Weight** (section 27b, weight version 4): the wreck is a mesh of its asset's row (`wreckOf`), its pictures and
  instances as any model's; a lit wreck's shadow map is light; what the staging brought is the kind `effect`, with
  the first asset by id that plays it. The forecast counts the same, the effects at break_presets' measured
  `BRING_BYTES` and `BRING_DISK`, left out where the map read on the install holds them.

### 26.8 A model's slots on their bases (19 December 2026, asset library stage L1d)

Each slot is built on a **base**, a master of the game's (`GEN_MaterialParents.Master_Materials.<base>`, Firaxis's own,
the same in every map that holds it; URB_Bar holds all five), by one of two **routes**:
[material_bases.py](../tools/bake/material_bases.py) is the table, [model_writer.py](../tools/bake/model_writer.py)
writes it. The findings are F-690 to F-701.

| base | what it draws | texture parameters (role) | values | route | a slot of kind |
| --- | --- | --- | --- | --- | --- |
| `PROP_Objects` | masked by its packed mask's alpha past 1/3 | Diffuse, Spc_Ems_Mpc_Opc, Normal | EmsValue | copy (default), recipe | opaque; a cut-out by the mask's alpha when asked |
| `PROP_DifOpc_Nrm` | masked by the colour's alpha past 1/3 | Diffuse (DXT5), Normal | SpcColor_SpcGloss | recipe | a cut-out (the default) |
| `PROP_DifEms_Nrm` | opaque; glow = colour × its alpha × EmsValue | Diffuse (DXT5 where it glows), Normal | EmsValue (only where it glows: the master's is 0), SpcColor_SpcGloss | recipe | opaque, when asked |
| `PROP_Glass` | translucent; its compiled program reads ReflectionMap and a folded opacity of 0.1 | ReflectionMap (Tint: one colour, 4 by 4) | none | recipe | see-through (the default) |
| `BLDG_Enterable` | opaque (its switches off) | Diffuse_Base, Normal_Base | SpcColor_SpcGloss | recipe | none: a made piece's (groundwork) |

- **The copy** (`material_make.instance_data`): the played control (URB_Bar's `ArcadeMachine.Materials.ArcadeMachine`)
  copied, its textures and EmsValue set. **The recipe** ([material_recipe.py](../tools/bake/material_recipe.py)): every
  byte made from the master's facts (`master_facts`: its LightingGuid, its count of ReferencedTextureGuids, each
  parameter's ExpressionGUID from its Expressions) and the slot's values: a net index; ScalarParameterValues,
  TextureParameterValues, VectorParameterValues (each element ParameterName, ParameterValue, ExpressionGUID, None;
  an array with no value left out); PhysMaterial (`PhysicalMaterials.PM_Metal`, XComGame's, imported; none on
  `PROP_Glass`, whose master names `PM_Glass`); Parent; ReferencedTextureGuids (the master's count, zero);
  ParentLightingGuid (the master's LightingGuid); LightingGuid (`lighting_guid(name)`); None; no native data. Its export:
  class `MaterialInstanceConstant`, object flags `0x000F000500000000`, export flags 1, no archetype, under the
  `XComMapEdGeo.Materials` group; a recipe's textures the same with `0x000F000400000000`. Given the control's values it
  is the control's 760 bytes exactly (F-697).
- **The table** (`OFFERED`) gives each (base, kind, route) and `('backs',)` a status. Only `played` is offered.
  `PROP_Glass` passed in EXP-209 (matched against stock glass in shade, F-995). `BLDG_Enterable` is
  `built` (checked offline, see section 27g). A trial builds those by
  `TRYING` or the environment variable `XMW_TRY_BASES` (`base/kind/route`, `backs`, `*`), which the Build's own tools
  read too. `state()` names the table as it stands; the geometry cache's entries, the page's files and the forecast's
  kept tables are made under it.
- **What a file's slot gets by default** (no `base`, no `backs` in its record): an opaque slot the `PROP_Objects` copy
  (the played route, kept the default); a cut-out (MASK) `PROP_DifOpc_Nrm` by the recipe, cut by its colour
  picture's own alpha at the colour's size (up to 1,024 a side), where `PROP_Objects` would cut by its packed mask,
  at most 512 a side, halving a fine grille's edge; `base: PROP_Objects` is the choice for a cut-out that glows or
  whose shine varies across it (`PROP_DifOpc_Nrm` has one shine value and no glow). Glass (BLEND) uses the
  `PROP_Glass` recipe. Its fixed opacity is 0.1 (F-692). The tint is the product of the base colour factor and
  the mean picture and triangle corner colours in linear light. `slot-glass` warns of the fixed opacity and the
  details lost. A double-sided slot is built from its front
  (`slot-one-sided`) until its record asks `backs: true`: backs double its triangles and light charts (the plan's
  8.4), so they are never added by themselves. `mapmaker asset show` gives each slot's kind as read and as built.
- **A slot bound to a material made from pictures** (`slots[k].material: {asset, revision}`, stage L4a, section 27g):
  built as that material's instance on `PROP_Objects` by the recipe with the material's own textures and physical
  material (`model_edits.bound_slots`, `model_writer.material_group`, shared with every zone naming it), its file's
  own picture, kind, `base` and `backs` not read (`model-slot-library` names it); a slot bound to a game material is
  as before. One the build did not capture keeps its file's own (`model-slot-material-missing`). A breaking model's
  wreck (26.7) is built so too (`model_breaking.wreck`, its request's `breaks.wreck.slots`): the capture takes the
  materials a wreck's slots name with it, a bundle carries them, and the weight box counts them, once each.
- **A slot's plan** (`material_bases.plan(material, slot)`): its kind from the file (`OPAQUE`, `MASK`, `BLEND`), its
  base (the record's `base` where it serves that kind, else the kind's default), its route (the base's first), its
  cutoff (the file's, MASK only), its backs (the record's, double-sided or not). A kind whose base is not offered is
  built opaque on `PROP_Objects` by the copy, never silently: `slot-opaque` names the base it would be built on;
  `slot-base-unavailable` for an opaque base asked, `slot-backs-unavailable` for backs; a base that draws another kind,
  `slot-base-kind`. The compiler warns for the three unavailable cases and for the glass approximation
  (`model-slot-glass`). An opaque picture material that replaces the glass gets no glass warning.
- **The geometry's slot rows** (`model_slots.rows`, `asset_model.geometry`'s `materials`): `alpha` (as read), `built`
  (`OPAQUE`, `MASK` or `BLEND`), `base`, `route`, `cutoff`, `backs`, `bases` (those that serve it, the default first),
  `asked` (the record's base), `doubleSided`, `glow`, `notes` (adding `slot-cutout`, `slot-glass`, `slot-glow-lost`,
  `slot-shine-one`, `slot-backs`).
- **The record** (asset schema 1, [asset_store.py](../tools/viewer/asset_store.py)): a slot may carry `base` (one of
  `SLOT_BASES`: PROP_Objects, PROP_DifOpc_Nrm, PROP_DifEms_Nrm, PROP_Glass) and `backs` (true or false). Both are
  optional and none is written by itself, so a record without them reads, builds and stays byte for byte as it was;
  `reset_slot` takes them away with the glow and the material.
- **The request** (the compiler's `build.slots`, [model_edits.py](../tools/editor/model_edits.py) `slot_plans`): each
  slot's `{base, route, built, cutoff, backs}`, left out where every slot is opaque on the control's copy with no backs
  (such a request is as before L1d). `model_writer.slot_plans` reads it; a request without it builds every slot as
  before. A base's master that a map lacks is brought from URB_Bar by the staging (`material_bases.needs`, through
  [wall_faces.py](../tools/bake/wall_faces.py) `skin_donors`).
- **Textures** ([material_make.py](../tools/bake/material_make.py), `WRITER_VERSION` 3; [dxt5.py](../tools/bake/dxt5.py)):
  a role whose base reads an alpha is DXT5 (`PROP_DifOpc_Nrm`'s Diffuse with the cut-out's alpha, `PROP_DifEms_Nrm`'s
  with the glow mask, `PROP_Objects`'s packed mask with the cut-out's alpha), saving `Format PF_DXT5` and no
  `CompressionNoAlpha` (the install's DXT5 colour textures save none, F-690); every other DXT1 as before. A cut-out's
  alpha is the file's mapped so its cutoff falls on the masters' folded 1/3 (`cut`), each mip's coverage held to the
  first's (`keep_coverage`) and its texels kept on their side of 1/3 by the encoder (`dxt5.encode_alpha`'s threshold).
  Mips under 4 by 4 are one block with their texels at its top left (F-691). The glass's ReflectionMap is one colour
  (Tint, 4 by 4, sRGB): the base colour's factor times its picture's mean.
- **Backs** ([asset_model.py](../tools/bake/asset_model.py) `with_backs`, `ASSET_MODEL_VERSION` 5): each triangle of a
  slot whose plan has backs drawn again, corners turned round, normals reversed, tangent signs turned, in a part of its
  own (`<part> (back)`: light charts of its own; a second unwrap's coordinates, shared with the front, overlap no
  front's), the collision the front's; the geometry's `back` marks them. The writer refuses a request whose backs and
  geometry differ ("compile it again").
- **What the page draws** ([asset_page.py](../tools/viewer/asset_page.py), `PAGE_VERSION` 3): each slot on its base,
  section 27's record adding each slot's `base`, `draws` and `backs`, each texture's `format`, and an `approximation`
  naming a slot drawn plainly and why. See 27's note.
- **Weight** ([model_weight.py](../tools/bake/model_weight.py) `WEIGHT_VERSION` 3,
  [asset_weight.py](../tools/viewer/asset_weight.py)): DXT5 textures, a recipe instance at its own length
  (`material_bases.recipe_length`), backs among the mesh's triangles, and a brought master (`master_rows`: the master,
  its expressions, the textures they name, its physical material; measured where the map the project was made on lacked
  it, forecast for a map other than URB_Bar).

## 27. What the page reads of the user's assets (18 December 2026, asset library stage L2a)

The page reads the user's models through the server ([asset_page.py](../tools/viewer/asset_page.py), the store
`builds.assets` from the settings), never the assets folder itself. These are the reads; section 27a has the writes.

- **`GET /assets/models.json`** (`?q=words`, matched as `AssetStore.list` matches: every word in the name, id or a
  tag): `{version: 1, folder: bool (the folder exists), models: [row]}`, a row `{id, name, tags, revision, savedAt,
  state: ok|newer|unreadable, error?, record: "/assets/models/<id>.json", digest?, drawn?, facts?}`, `facts` as
  `asset_model.facts` (`box` [x0, y0, z0, x1, y1, z1] game units at scale one, `size`, `tiles` [x, y], `levels`,
  `storeys`, `triangles`, `parts`, `slots`, `dropped`). `drawn` is what its card's picture shows and is kept by
  (`asset_page.drawn_of`): its `digest` for a model bound to no material from pictures, else a SHA-256 of it and each
  bound material's recorded content (or its state, such as `missing`). No store set: `{version: 1, models: [],
  folder: false}`.
- **`GET /assets/models/<id>.json`**: the model's page record `{version: 1, kind: "model", id, name, tags, revision,
  savedAt, digest, facts, mesh: {url, sections: [slot index of each primitive, in order], bounds: [centre x, y, z,
  half x, y, z, radius]}, slots: [{name, material}] (a slot bound to a material from pictures: its material's id ends
  with twelve hex of that material's content, so a page that keeps materials by id draws a material saved since),
  materials: {id: record}, textures: {id: {url, container: "dds",
  format: "PF_DXT1", role, side, srgb}}, collision: {mode, solids: [[x, y, z, ...] each solid's triangles, game axes,
  scale one]}, light: {density}, flags (the asset's own, or null), approximation (words, or null), notes: [words]}`.
  `Cache-Control: no-store`. A missing model: 404 `{error, code: "missing", id, deleted}`, `deleted` null or the newest
  deleted copy's `{entry, when: "YYYYMMDD", name, revision, facts?}` (its box read from the copy, which is not restored).
  A newer schema's: 409 (`code` newer); damaged files: 409 (`code` damaged); a model the reader can't take: 422.
- **The files**, under `/cache-assets/`, served as the cache's other files are (`Last-Modified`, revalidated: fetched
  once) and by their exact form only (`asset_page.file_path`; anything else is refused):
  `/cache-assets/<content digest>/page-<code>.glb` (the geometry at scale one, written by `mesh.py`'s writer: the
  Build's triangles in the page's axes, a triangle of no area left out, one primitive a slot that has triangles in slot
  order, each corner's normal and tangent as the Build makes them, UV channel 0) and
  `/cache-assets/textures/<key>.dds` (a slot texture: a DDS file around the exact DXT1 mip blocks the Build writes,
  `material_make.encoded`'s, the levels under 4 by 4 one block each; `.dds.png` for a GPU without the blocks). `code`
  is twelve hex of the code that writes them. They are kept under `<cache>/assets/<digest>/` with `page-<code>.json`
  (what the record is made from) and `<cache>/materials/custom/<key>/page-1.dds`, made on the first read.
- **A slot's material** is the Build's instance: the control's page record (`material_control`: URB_Bar's
  `ArcadeMachine.Materials.ArcadeMachine`, read with `library_assets.materials`) naming the slot's textures, its
  `EmsValue` `material_make.GLOW`, no opacity (the slot's packed mask is opaque throughout, so the control's cut-out
  cuts nothing), and its `program` sliced again from the control's compiled shaders with those values
  (`material_programs.shader_key`, `match`, `shader_slice.slice_material`), its samplers of the three roles the slot's
  textures with their sRGB reading (`material_make.ROLE_PROPERTIES`), any other the control's own. Where the control
  can't be read (no game install, its map unreadable) each slot is a plain record of its colour texture and
  `approximation` says so and why.
- **A placement at a scale** is drawn from the mesh at scale one by the page ([made_models.js](../tools/viewer/web/made_models.js)
  `scaledArrays`, made_model.placed's rule and the Build's corner frames), held to `asset_page.page_arrays` by
  [model_scale_cases.json](../tools/viewer/tests/model_scale_cases.json): one geometry for each asset and signed scale
  (`modelMeshKey`), one texture for each key.
- **On the page** ([model_wiring.js](../tools/viewer/web/model_wiring.js)): a placed model is a piece of its own,
  never its donor (its template names the donor `model_donor.js` chooses in the open map as `from`, a hint; in the
  prefab builder the blank stage's plate), drawn as its box until its files come, as a dashed and hatched box at its
  last known bounds when its asset is missing, and listed on floors and picked by its own box. Size writes
  `generated.scale` (one undo step, its mesh drawn again), Mirror turns one factor's sign
  ([made_mirror_cases.json](../tools/viewer/tests/made_mirror_cases.json) `models`), Select all of a kind groups by
  asset id, Drop to surface lands it by its drawn mesh and refuses a box. The test hooks: `viewer.modelMeshReady(id)`
  (its own mesh drawn), `viewer.modelsReady()` (every placed model drawn, or missing), `viewer.modelOf(id)`
  (`{generated, from, mesh, box}`), `viewer.modelsTab`; [browser_models.py](../tools/viewer/tests/browser_models.py)
  is the check (`browser_smoke.py --only models`, its own run in `--all` with a generated model in the run's scratch
  assets folder).
- **A prefab's size** (`POST /prefabs/size`) boxes a placed model by its asset as the store has it now
  (`asset_page.LiveAssets`, read as a build's capture is); the prefab list's own size of a saved prefab still leaves a
  model's box unknown (its store has no assets folder).
- **Added by L2a's second part:** a listing row's `favourite` (true when starred), `schemaVersion` and `bytes`, and the
  listing's `deleted` (how many deleted models can be restored); the record's `size`, `pivot`, `origin`, `schemaVersion`,
  `bytes` (its file's), `collision.modes` (the modes the store takes and the Build makes, in `model_collision.MODES`
  order: given, boxes, hulls, none), `collision.cells` (a filled box's cells, `asset_store.COLLISION_CELLS`), `pictures` (each slot's
  `{name, textures: [{role: Diffuse|Normal|Spc_Ems_Mpc_Opc, side (stored), limit, pictures: [{role (the file's:
  baseColor, emissive, normal, metallicRoughness), name, width, height, bytes}]}]}`) and, for a model saved by a newer
  editor, `readOnly: {code: "newer", words, schemaVersion}` (its fields this editor knows, read to be shown; the store
  still refuses every write to it), and `roleDefaults: {structure, scenery, wreck}` (the roles a placement takes before
  the asset's own `flags`: `piece_flags.MADE_SHELL`'s, scenery's where its collision mode is `none`, `wreck`
  (`piece_flags.MODEL_WRECK`) over a structure's where its record breaks into a wreck; the asset view's Flags).
  **`GET /assets/models/<id>/collision.json?mode=<mode>&cell=<cell>`**: `{id, mode, cell, solids, notes}`, the solids
  a mode (and for boxes a cell; none: the record's) would make at the saved size and pivot, with their notes (leaks,
  closed spaces, a file without helpers).
- **Added by stage C1** (a model's own boxes): `collision.modes` holds `own` (between given and none),
  `collision.boxes` (the record's own boxes as section 24 keeps them, whatever the mode, `[]` for none),
  `collision.helpers` (how many `UCX_`/`UBX_` helpers its file gives that the editor takes, for Start from…) and
  `collision.most` (`asset_store.OWN_BOXES`, 256). `collision.json?mode=own` and `tiles.json?mode=own` on a model of
  another mode read the boxes it keeps (`asset_page.own_mode`).
- **`POST /assets/models/<id>/collision.json`** ([asset_collision_page.py](../tools/viewer/asset_collision_page.py),
  stage C1; reads only, writes nothing): with `{collision: {mode: "own", boxes}, tiles?: true, turn?: 0-3}` the
  draft of the asset view's boxes, saved or not: `{id, mode, ok, problem, solids, notes, closed, tiles?}`, the solids
  at the saved size and pivot as `collision.json` gives them, what they fill that the drawing leaves open (`closed`,
  its note `collision-own-closed`), the forecast as `tiles.json` gives it; boxes the store would refuse give `ok`
  false and `problem` (`{code: "boxes", words}`, the store's words) and no solids. With `{start: "boxes"|"hulls"|
  "given", cell?}` Start from…: `{id, from, boxes, said, count, most, over, cell?}`, that mode's solids as boxes of the
  user's own in the model's own frame (`model_collision.as_own`: a box as it is, a hull as the box round it, said in
  `said`), none and `over` true where there would be more than `most`. Anything else is a 400.

**Slots on their bases** (stage L1d, 26.8): a slot's material is its base's record (`asset_page.control_material(
library, base, values)`: the control for PROP_Objects; the master for another, its program sliced from its own
compiled shaders with the slot's values over the master's, EmsValue worked out on the page), its textures named by the
base's parameters. A cut-out keeps the base's cut (`render.opacitySource`), drawn by the program's mask; glass keeps
`BLEND_Translucent`, see-through by its program's opacity; backs are triangles of the page's mesh. Where a base can't
be read or its program sliced, `plain_material` by kind (a cut-out cut by its colour's alpha where its base cuts by
that, glass a fixed see-through) and `approximation` names the slot, its base and why. Each texture record gives its
`format` (PF_DXT1 or PF_DXT5) and the DDS file says it.

## 27a. What the page writes of the user's assets (18 December 2026, asset library stage L2a)

[asset_writes.py](../tools/viewer/asset_writes.py), routed by `handle_assets` beside the reads (GET, POST, PUT and
DELETE in `Handler.ROUTES`), every write behind the server's same-origin check, each answered as JSON with
`Cache-Control: no-store` and a refusal `{error, code?, ...}`.

- **An upload** (`POST /assets/uploads?name=<the file's name>`, the file's bytes as the body): `201 {upload, bytes,
  fileName}`. `upload` is 32 hex the server makes; the file is kept as `.workshop/uploads/<upload>.glb` with its record
  `<upload>.json` (`fileName`, `bytes`, `sha256`, `at`), its name words only. Bounds: the body's length at most
  `UPLOAD_BYTES` (`model_file.FILE_BYTES`, 256 MiB), refused before a byte is kept (`413 {code: "limit-bytes", limit,
  found, remedy}`); at most `UPLOADS_MOST` (4) waiting (`409 code busy`); room on the disk for it and 64 MiB more (`507
  code disk`); read in 1 MiB pieces, and one cut short keeps nothing (`400 code short`). An upload left six hours is let
  go by the next.
- **Its check** (`GET /assets/uploads/<upload>.json`): `{upload, fileName, bytes, container, ok}`; `ok` true adds `id`
  (proposed), `name`, `tags`, `exists`, `found: {facts (asset_model.facts at size one), slots: [{name, source,
  pictures: [{role, name, width, height, bytes}]}], metres, mirrored, islands, pictures, notes: [{code, message,
  where}], limits (asset_model.limit_table), collision (asset_model.collision_facts of the model as the Build makes it: mode, cell, pieces, boxes, hulls, leaks, closed, notes), light: {density}}` and `weight` (what one
  placement adds: section 27b's table for one asset) or `weightError`; `ok` false adds `refused` (model_file.ModelError's
  `{code, message, where, remedy, limit?, found?}`), and the upload is let go there and then: nothing of it is kept.
- **The import** (`POST /assets/uploads/<upload>/save {name, tags}`): `201 {kind, id, name, revision, digest}`, read
  again by `AssetStore.import_model`; the upload let go either way. **Cancel**: `DELETE /assets/uploads/<upload>`.
- **An edit** (`PUT /assets/models/<id>.json {expectedRevision, changes, asNew?}`): the saved record with `changes`
  over it, of `EDITABLE` (`name`, `tags`, `size`, `pivot`, `collision`, `light`, `flags`) only (another field is a 400),
  `collision` and `light` field by field, `flags` null or `{}` taken out; every field not changed is sent back as it
  was read, so a newer tool's field is never dropped. `expectedRevision` the revision the edit was made on: another
  saved since is `409 {code: "conflict", revision}` (Overwrite sends again with that revision; Open the saved one reads
  it). `asNew: {name}` saves a new model of the same file at revision 1 (`{..., asNew: true, source}`). A rename is an
  edit of `name` (the id stays).
- **Duplicate** (`POST /assets/models/<id>/duplicate {name?}`, default "<name> copy"), **favourite** (`POST
  /assets/models/<id>/favourite {on}`: `.workshop/favourites.json`, `{"starred": ["model/<id>"]}`, this computer's,
  no revision of the asset; a deleted model keeps its star for its restore).
- **Delete** (`DELETE /assets/models/<id>.json?expectedRevision=<n>`): moved to the deleted assets
  (`AssetStore.delete`): `{ok, kind, id, entry, kept, name, revision}`; the page says first what in the open document it
  affects (its placements, drawn as missing boxes until it is restored). **`GET /assets/deleted.json`**: `{deleted:
  [{kind, id, entry, name, revision, when: "YYYYMMDD"}]}`, newest first. **Restore** (`POST /assets/restore {kind:
  "model", entry}`): `{ok, kind, id, revision, name}`; `409 code taken` while another model has its id.
- **The log** (section 18): each write an `asset` line `{do: upload|upload cancel|import|save|rename|save as
  new|duplicate|favourite|unfavourite|delete|restore, assetKind: "model", id, name?, revision?, ...}`, and an upload's
  check a `job` line (`job: "asset import"`, `state: checked|failed`, `seconds`).

## 27b. What the user's assets add to a map: the weight box (18 December 2026, asset library stage L2a)

One module, [asset_weight.py](../tools/viewer/asset_weight.py), makes both figures wherever they are shown (the Build
options window, the Build window's result, an asset's card, the asset view, an import's check, `mapmaker asset show`
through [model_forecast.py](../tools/mapmaking/model_forecast.py)):

- **On disk** (`disk`): what the assets add to the built map's file, each export compressed alone as the Build stores a
  block (`model_weight.compressed_alone`). **Memory in the game** (`memory`, shown with "about"): what the game holds
  for the whole battle because of them, each export's bytes as the package keeps them (every mip of a custom texture,
  which never streams; the meshes' buffers and collision; each slot's instance; each placement's own light).
- **Counting:** a mesh once a variant (an asset at two scales is two meshes), a texture once, light once a placement.
- **Measured** (`measured_box(manifest, map_bytes, names)`): the manifest's `assetWeight`, never weighed again, its rows
  named as the library names them now (`names_of`: the manifest keeps ids only; a row the library can't read keeps its
  id); the package
  summary (`GET /projects/<id>/build.json`'s `package.assetWeight`) carries it with `map: {disk}` (the built map's
  file) and `since: {disk, memory}` from the manifest's `assetWeightBefore` (the totals of the package it replaced,
  `build.last_weight`; zeros when it placed none).
- **Forecast** (`forecast_box(store, cache, document, last)`; `POST /assets/weight {document, project?}`): each asset
  the document places captured from the store as a Build would, each scale's mesh variant and the textures made by the
  Build's own writers and weighed (kept in the cache as `<cache>/assets/<digest>/weight-<code>-<variant>.json` and
  `weight-<code>-textures.json`, `<code>` counting the writers' code with the light charts' since stage C1; a
  variant's `counts` give the mesh's charts, `tried` and, stage C1, `thin`: a kept thin unwrap's `light-charts-thin`
  words, which `mapmaker asset show` notes); a placement's light taken from the project's last package where that placement is
  the same there (its asset's content digest and its scale), the rest left out and counted (`light: {known, left,
  quick?}`); each slot's material instance counted where the server reads a game install (section 27d), left out
  and said where it does not; an asset the store can't give listed in `missing`. A placement built broken (`state:
  'destroyed'`) is counted as the Build makes it (KB-138): a placement of its asset's wreck, that wreck's variant under
  the asset's `wreckOffset` at its scale, its light the last package's where it was built broken there the same (its
  model row's `builtBroken.offset`); nothing of its whole model, nothing played, and nothing at all where the asset
  leaves nothing. A breaking whole model's wreck is counted as its swap (`_W<n>`, under the offset), a mesh apart from
  the wreck's own variant. The materials from pictures counted are those its made pieces' zones name and those the
  slots of the models the Build makes name: its whole placements', their breaks' wrecks' and the wrecks' of those built
  broken, never a model built broken alone (KB-194). The Build options window sends the document on screen as the
  Build reads it ([weight_request.js](../tools/viewer/web/weight_request.js)): `{added: [{id, generated, state?}],
  source: {map}}` of a map's project (every model placement and made piece, those carried for a map the install lacks
  too, each with its record's own `id`, the Build's placement id by which the last package's light is found) or
  `{pieces}` of a prefab, and asks only where it places a model or a made piece names a material from pictures.
  `mapmaker check size` does not forecast: it reads the built package's measured `assetWeight`.
- **One asset** (`asset_box`; `GET /assets/models/<id>/weight.json?project=<id>`): `{id, name, disk, memory, bytes,
  disks (on disk by kind, as `bytes` is memory by kind), meshes, textures, density, light: {disk, memory} | null, limit}`, `light` a placement's in the project's last
  package where it holds one of this content.
- **The box:** `{version: 1, state: forecast|measured, disk, memory, parts: {mesh, material, texture, light, effect} (memory by
  kind), assets: [{kind, id, name?, placements, sizes, meshes, density?, disk, memory, bytes}] heaviest first, limit,
  warn}`. `warn` is null under `WARN_MEMORY` (64 MiB of memory, provisional until a game run measures what the game
  holds for custom art), else `{id, name?, memory, remedy: {what: light|pictures|sizes|triangles, saves, density?,
  sizes?}}`: the heaviest asset and what halving its largest part saves. It never blocks a Build.

## 27c. What an agent reads of the user's assets and offers to them (18 December 2026, asset library stage L2a part 3)

[asset_offers.py](../tools/viewer/asset_offers.py), asked first by `handle_assets`, beside the page's reads and writes.
(Saved looks, stage M6, are read and offered the same way under `/assets/looks/`: section 27j.)
A read writes nothing in the assets folder (a model's geometry and weight are derived into the cache under its content
digest); a write is behind the server's same-origin check and answered with `Cache-Control: no-store`.

- **`GET /assets/library.json?q=<words>&weight=0|1`**: `{version: 1, offers: 1, folder (the assets folder's path, or
  null with no store set), conditions: ["revision", "drafts", "digest"], models: [row], deleted: [{kind, id, entry, name,
  revision, when}], recovered}`, a row `{id, name, tags, revision, savedAt, state: ok|newer|unreadable, error?,
  schemaVersion, bytes, drafts, digest, size, slots, collision (its mode), facts {box, tiles, levels, storeys,
  triangles, parts}, weight {disk, memory} | weightError}` (`weight` one placement's, `asset_weight.forecast`; left out
  with `weight=0`). An editor without this route answers 404 with no `code`: the map maker calls it an older editor
  (`old-editor`) and reads or writes nothing more of its assets.
- **`GET /assets/models/<id>/files.json`**: `{version, kind: "model", id, revision, savedAt, schemaVersion, digest,
  name, record (the record as the store keeps it), files: [{name, role, bytes, sha256}], pictures: [{name, width,
  height, bytes, sha256}] (its file's), drafts}`; 404 `missing` (with `deleted`, how many deleted copies are kept),
  409 `newer`, 409 `damaged`.
- **`GET /assets/models/<id>/file?name=<file>&sha256=<digest>`**: one of its files, its bytes checked against its
  record; a digest that is not the record's now, 409 `changed` with `found` and `revision` (the model was saved
  meanwhile); a name its record lacks, 404.
- **`GET /assets/offers/<upload>.json`**: `{upload, waiting, bytes?}`: whether an upload is still waiting, nothing read
  as a model and nothing let go (an upload's check, section 27a, lets a file it can't read go).
- **An offer**: the bundle first, `POST /assets/uploads?name=<id>.zip&bundle=1` (section 27a's upload with
  `BUNDLE_BYTES`, twice the model's limit and 1 MiB, for a model with its kept `source/` files), a zip of stored files
  holding every file the record names; then **`POST /assets/models/<id>/offer {upload, record, expectedRevision,
  require, proposal}`**: every file of the zip held to the record's `files` (names, bytes, SHA-256; a file it does not
  name, one missing, one compressed, other bytes: 422 `bundle`), then `AssetStore.save` with the store's own checks
  (the record whole by the validator, the model through the one checked reader, `expectedRevision` and `require`
  (`{revision, drafts, digest?}`) in its lock). A mismatch returns 409 with `conflict` or `failed`. The upload is
  let go either way. A successful write returns `201 {kind, id, revision, savedAt, digest, files, required, by: "agent"}`.
  The record's bookkeeping (`name`, `tags`,
  `origin`, `licence`, `credits`) is the agent's; `id`, `revision`, `created` and `savedAt` the store's. The log's
  `asset` line: `{do: offer, by: agent, assetKind: model, id, name, revision, expected, proposal, bytes}`.
- **The map maker's side** ([asset_transfers.py](../tools/mapmaking/asset_transfers.py)): `asset list --editor` reads
  the listing; `asset fetch <id> --editor [--as <id>] [--type material]` reads `files.json` and each file by its hash
  (a material from pictures through `/assets/materials/<id>/files.json` and `file`, its link
  `asset-links/material-<id>.json`, its transfer under `asset-transfers/material-<id>`), reads `files.json` again (a
  save meanwhile stops it, `moved-while-read`), and keeps the user's record whole in the workspace
  (`AssetStore.adopt`: its revision, dates and origin kept, so the content digest is theirs); `asset import <id>
  --editor [--as <id>] [--proposal [<reference>]] [--apply]` judges the offer by content digest and the workspace's
  link to the user's model (`.mapmaker/asset-links/model-<id>.json`: `{kind, id, how: fetched|offered|same, theirs {id,
  revision, digest, savedAt, name}, library, editor, at, workspace {revision, digest}, history}`): `add` (their library
  has none of that id), `revise` (theirs is the very revision the workspace's copy came from: written over it),
  `same` (nothing to write), else refused with nothing written: `id-taken` (another model), `theirs-changed` (they
  saved theirs since), `theirs-newer`, `theirs-unreadable`, `draft`; each refusal names `--as <new id>`. The preview
  writes the proposal (`.mapmaker/asset-transfers/model-<id>/proposals/<reference>.json`: `{action, id, source,
  library, workspace {revision, digest, files}, theirs {revision, digest, drafts} | null, expected, at, editor, words,
  differs [{field, theirs, ours, words}], weight {disk, memory}, record}`, `differs` and `record` over the fields
  `asset_transfers.review_fields` gives: those that name the asset (`name`, `tags`, `licence`, `credits`, a look's
  `setting`) and every field of either record its content digest covers, so a change to `breaks` or a material's
  `roughness` is said and kept; `record` adds `origin`); the reference is the first 16 hex of the
  SHA-256 of the canonical review (`action, id, source, library, workspace, theirs, expected`). `--apply` reads the
  library again and sends only when the review is the same (`changed-since-review` says what moved), keeping
  `pending.json` before the first request, the bundle beside it, and requiring `{revision: expected, drafts: "none"}`
  plus the reviewed content `digest` for an update, so reusing an id at the same revision cannot bypass review.
  A lost answer is read back before anything is sent again, and at most twice. Once the offer is sent, an outcome not
  known keeps `pending.json` (phase `sent`) for `asset recover`: an answer lost and its read back lost or refused
  (`unknown-outcome`), or an answer that came and a read back that did not (`not-read-back`). An upload that
  disappears after a readback leaves the outcome pending until recovery. Each library numbers
  its own revisions: an offer sends each `{asset, revision}` a record names (a slot's or a look zone's `material`, a
  model's `breaks.wreck`) as the user's revision wherever their library's current revision is the very asset the
  workspace holds, by content digest, its own references read the same way
  ([offer_references.py](../tools/mapmaking/offer_references.py); a note `reference-as-theirs` each, the review's
  `sent {digest, references}`, the proposal's `record` as sent, the transfer's `digest` that of what is sent, with
  `workspaceDigest` beside it), and a fetch keeps the user's record with those references named as the workspace's
  revisions (`reference-as-ours`, the transfer's `theirsDigest` the user's). Every comparison of the two libraries
  (the listing's `here`, fetch, the offer's `same`, `library_check`, `needs --editor`) takes the user's asset for the
  workspace's when its digest is the workspace's own or that of the record as an offer would send it now, and a link's
  `workspace.digest` says the workspace's copy is unchanged since it was tied. Offered under `--as`,
  the workspace keeps a copy under that id (the user's saved record with the workspace's own content, its references
  as the workspace numbers them). `asset recover [<id>] [--editor] [--apply]` settles a transfer cut short: a fetch
  whole in the workspace (recorded) or not (its half-copied files taken away); an offer by what the user's library
  holds (as offered: recorded; as found: closed, its waiting upload let go by `DELETE /assets/uploads/<upload>`;
  otherwise a stop, nothing written over). Recovery checks the original assets folder before settling an offer
  (`other-library` on a mismatch). The link records the workspace revision and digest offered, so a later fetch
  protects any local edits made in the meantime (`workspace-changed`). Nothing is sent again.
- **What a write may name.** `publish`, `put` and `prefab import` hold the models a document places to the listing
  (`asset_transfers.library_check`), by content digest: a model their library lacks (`assets-not-in-library`, the
  step `asset import <id> --editor --proposal`; or, when the workspace has none either, the step that brings its file
  in), one it holds at the revision the workspace's newer copy came from (`assets-older-in-library`), one offered under
  another id (`asset-offered-as`), another model of that id (`asset-id-taken`) and one both sides changed
  (`asset-both-changed`) refuse it with nothing written; one the user's own copy places, one they hold as the workspace
  does or newer than the workspace's unchanged copy, needs nothing. `needs --editor` and a fetch name `asset fetch <id>
  --editor` (a material's with `--type material`) for a model or a material the workspace lacks, or holds an
  unchanged older copy of, and the user's library holds, and add the offer's line (`offer`, a `need-offer` warning)
  for one their library lacks or holds older.

## 27d. The asset view's tiles and cover, a slot's glow, and the instances weighed (18 December 2026, asset library stage L2a part 3)

- **`GET /assets/models/<id>/tiles.json?mode=<mode>&cell=<cell>`** ([asset_page.py](../tools/viewer/asset_page.py)
  `tiles`, beside `collision.json`): what one placement does to the tiles round it with the collision a mode (and for
  boxes a cell; none given: the record's) would make, at the saved size, pivot and flags, its pivot on a tile corner,
  unturned, on flat ground at its foot: `{id, mode, cell, counts {filled, partly, covered, low, high, floors, gaps},
  words, filled, partly, gaps [{tile, at, ways}], covers {low: [ways], high: [ways]}}`, or with no solid `{id, mode,
  cell, none: true, counts: null, words}`. The forecast is `model_tiles.of_asset` (the Build's tile emulation:
  tile_build's two passes, tile_rule's cover step), the same `mapmaker asset show` says. A mode or cell the store does
  not take is a 400, a model it lacks a 404, a collision whose forecast is past its bound (`limit-forecast-tiles`,
  section 26.3's forecast) a 422 saying both numbers; it writes nothing.
- **A slot's glow strength** is an edit (`PUT /assets/models/<id>.json`, section 27a): `changes.slots` a list of
  `{source, name?, glow}` (`EDITABLE` gains `slots`), only a slot's `glow` (0 to 16, `asset_store.SLOT_GLOW`); 1 takes it out of
  the record, as an import leaves it; another field of a slot or an unknown slot is a 400. A slot is named by its
  `source`, the file's material it is (its place in the file, which no two slots share; null for the triangles with
  none), a `name` beside it checked against it; a name alone names a slot only where no other has it, and one two
  slots share is a 400 asking for the source (two of a file's materials may be named alike, KB-176). The record the
  page reads gives each slot's `source` and its own `glow` and binding, by its place (`slots: [{name, source, material,
  glow}]`, the record's slots in order), and its material's `scalars.EmsValue` is that strength.
  The page's program for the control is sliced once at `material_make.GLOW`, its constants that `EmsValue` feeds marked
  with `scalars` (`asset_page.live_scalar`: one uniform expression a component, `material_program.js` `constantAt`), so
  each slot's material works its glow out from its own `EmsValue`, on its first frame and again when it changes; the
  asset view sets it as the edit changes and puts the saved strength back on leaving.
- **What one placement adds** (section 27b) now counts each slot's material instance (`asset_weight.forecast`'s
  `instance`, `instance_bytes(game)`: the data of the control on the install, `material_control.resolve`'s
  ArcadeMachine of URB_Bar, which each copy is as long as): a `material` export a slot, named as `model_writer`
  names it. Without a game install the instances are left out and `counted.left` says so; the weight box and
  `mapmaker asset show` take the server's or the workspace's install. Counted, a quick build of the fixture model came
  within 3.2% on disk and 1.8% in memory of the Build's measure (before: 10%); the rest is the mesh.

## 27e. Passing the user's assets on: reimport, bundles and their import (19 December 2026, asset library stage L2b)

- **Reimport** ([asset_exchange.py](../tools/viewer/asset_exchange.py) and
  [asset_reimport.py](../tools/viewer/asset_reimport.py), `AssetStore.reimport`). A new file is sent as an import's is
  (`POST /assets/uploads?name=`, section 27a), then:
  - **`GET /assets/models/<id>/reimport.json?upload=<token>`** answers what it would change, writing nothing:
    - `{id, name, revision, file, fileName, bytes, ok: true, before, after, slots, helpers, notes, pivot, pivotPlace,
      size, collision, digest, same, record, weight {before, after}}`. `before` and `after` are the model's facts at its
      saved size and pivot: box, size, tiles, storeys, triangles, parts, slots and collision.
    - `slots` gives each of the new file's slots, then each that is gone: `{state: kept | renamed | added | removed,
      name, was?, kept? | lost?}`, where `kept` and `lost` name the overrides the slot carries or loses.
    - `notes` holds warnings, which never refuse: `larger` (a side 1.5 times or more), `moved` (the box's middle moves
      more than 24 units against the pivot, and the pivot's place in its box changes by a quarter), `slot-gone` (a
      slot that held an override), `helpers-gone` (the mode is the file's own helpers and the new file gives none: a
      placement has no collision until another mode is chosen), `helpers-new`, and `detail-level` (a saved level the
      new file lacks goes to its finest).
    - A file the reader refuses answers `{ok: false, refused}` and the upload is let go.
  - **`POST /assets/models/<id>/reimport {upload, expectedRevision}`** saves the next revision. A revision other than
    `expectedRevision` is a 409 `conflict`. The upload is let go either way.
  - **What the save keeps:** every field of the record is kept, including fields this editor does not know. It changes
    only `files` (the new file alone; no source file of the old one is carried), `origin` (`how: import`, the file's
    name, the time) and `slots`. The slots are in the new file's order; each is matched to an old one by name, then by
    order among the rest, and carries every field of that old slot but `name` and `source` (glow, a bound material, and
    fields added later).
  - Placements follow as for any save: the Build goes stale, and the page reads the model again
    (`assetView.reimported`).
- **A bundle** ([asset_bundles.py](../tools/viewer/asset_bundles.py)):
  - **Its file** is one zip, every entry stored, in name order, dated 1 January 2026. `stored_zip` is the one writer;
    an agent's offer of one model (`asset_transfers.bundle_of`) uses it too. The same content makes the same bytes.
  - **Its entries:** `bundle.json`, `README.txt`, `models/<id>/asset.json`, `models/<id>/model.glb`,
    `models/<id>/source/<file>` and `prefabs/<uuid>.json`.
  - **The manifest:** `{schema: "xcom-map-workshop/bundle", bundleVersion: 1|2, editor, selected?, readme {path, bytes, sha256},
    contents [{kind, id, revision, name, digest?, licence?, credits?, uses?, files [{path, role, bytes, sha256}]}],
    missing [{kind, id, by, words}]}`.
  - The editor accepts `model`, `prefab`, `material` (`materials/<id>/...`, section 27g) and `look`
    (`looks/<id>/look.json`, section 27j). Unknown kinds are refused by name (`bundle-kind`).
  - [Asset packs](../tools/viewer/asset_packs.py) carry `selected`, a nonempty list of distinct
    `kind/id` keys. Every other record must be required by the selection. The reader follows actual
    model slots, wrecks, wreck slots and look zones. Missing, repeated or unrelated assets and prefabs
    are refused. Version 2 allows several saved looks. Exports with at most one look stay at version 1.
  - **It holds** nothing of the game's, nothing derived (cache geometry, textures, pictures), none of a library's
    bookkeeping (previous revisions, deleted assets, uploads, favourites) and no folder of the computer. A record
    carries its file's name alone, as the library keeps it.
- **Exports:**
  - **`POST /assets/packs/preview`** takes `{selected}`. It checks the saved set under a single library
    read lock, then validates models, pictures and ZIP limits. It returns `{selected, stamp, file, bytes,
    zipBytes, bundleVersion, gameReferences, missing: [], contents}`. Each content row also gives
    `requiredBy`, the keys of the assets that directly depend on it.
  - **`POST /assets/packs/export`** takes `{selected, stamp, name}`. The response is the reviewed ZIP,
    or 409 `changed` if the bytes differ. Both routes require the editor's origin. The workspace command
    `mapmaker asset export --select model/crate --select material/blue --preview` uses the same checks.
    Repeat without `--preview` and with `--stamp <stamp>` to write that selection.
  - **`GET /assets/bundles/model/<id>.json`** and **`GET /assets/bundles/prefab/<id>.json?models=1|0`** say what the
    bundle would hold: `{contents [{kind, id, name, revision, bytes}], missing, bytes, zipBytes, file, kind, id, name,
    withModels}`.
  - **The same address with `.zip`** sends the bundle as `application/zip`, saved as `<name>.zip`.
  - A prefab's export with its models carries each model it places once. A model its library lacks, and every model
    when `models=0`, is named in `missing`; the export still goes on.
- **Importing a bundle:**
  - It is sent as **`POST /assets/uploads?name=<x>.zip&bundle=import`**, up to `asset_writes.IMPORT_BYTES` (1 GiB),
    capped while it streams.
  - **`GET /assets/bundles/<upload>.json`** checks it whole, then judges it against the library
    (`asset_exchange.plan`):
    - The answer is `{upload, fileName, bytes, ok: true, editor, plan {models [{key, kind, id, name, revision, digest,
      licence, credits, bytes, triangles, slots, collision, facts, here, state, reuse?, keepAs?, choices?, uses?}],
      prefab, missing, writes}}`.
    - A refused bundle answers `{ok: false, refused {code, message, where, remedy}}` and the upload is let go.
    - **The check:** the zip's structure (a file cut short is `bundle-zip`); at most 4,096 entries; every entry one the
      manifest declares, by a name of the forms above, and the bundle never chooses a path (`bundle-name`,
      `bundle-undeclared`); none twice in any case; each file at most its kind's limit (a record or the manifest
      1 MiB, a prefab 16 MiB, a model file `model_file.FILE_BYTES`) and the whole at most 1 GiB; each read in pieces,
      stopped past its declared size, and held to its SHA-256 (`bundle-digest`).
    - **Then each asset:** a model's record by the store's validator; its files to its record's; its .glb through the
      one checked reader; its slots and detail level to the file; its content digest to the manifest's. A prefab goes
      through `prefabs.validate`.
    - A newer bundle version, model schema or prefab schema is `bundle-newer`, with "Update XCOM Map Workshop".
  - **A model's state:**
    - `add`: its id is free here.
    - `same`: this library holds it at that id with the same content digest. Nothing is written.
    - `reuse`: this library holds the same content under another id. The prefab is pointed there and nothing is
      written.
    - `conflict`: its id holds another model. `keepAs` is a free id; `choices` are `keep` and `replace`, or `keep`
      alone where the model here is newer or can't be read; `uses` lists the saved prefabs and projects that use it,
      for what a replace changes: `placements` counts the pieces placing it or a model that leaves it as its wreck
      (`asset_exchange.uses_of`, following the library's records). The Import window's Replace adds the placements
      in what is open that use it by the same rule (`model_wiring.js` `usesHere`, on the page records it has read of
      the placed models: `asset_breaks_rules.js` `usesOf`, both held to `break_cases.json`'s `uses`, KB-195).
    - A larger revision number never decides anything.
    - **Content** is judged with each slot's material from pictures read as that material's content (the bundle's
      where it carries it, else the library's) and the wreck's reference as the wreck's, for the library's models as
      for the bundle's: a model bound here to a material of other pictures is neither `same` nor reused. A saved look
      is judged the same way by the materials it names.
    - **What the import relies on** (`same` or `reuse`) is never a library asset it may change: one whose id comes in
      with other content, one naming a material from pictures that may be replaced so, or one leaving such a model as
      its wreck. The incoming asset is then `add` (a duplicate of content is harmless) or a `conflict` of its own.
  - **A prefab's state:** `add`; `same` (the same content, its models' revisions aside, and each model it places
    `same` or reused at its own id); or `conflict` (`keep` takes a new id and "(imported)" after its name, `replace`
    takes its next revision).
  - `missing` names a model the prefab places that the bundle lacks, and a library material a slot binds (not carried
    yet). The import does what its words say: a slot, a zone or a look naming a material the bundle does not carry
    takes the library's own at the library's revision where it holds one; where it holds none, the slot keeps naming
    it and is drawn in its file's own material until a material of that id is imported (`commit_many` notes it,
    `slot-material-missing`, instead of refusing it as an ordinary save does).
  - **`POST /assets/bundles/<upload>/import {choices {key: keep | replace}, seen {key: {state, revision, digest,
    reuse}}}`**:
    - `seen` is `asset_exchange.seen_of(plan)`: each row's state, the revision and content digest of the asset of its
      id here (`here.revision`, `here.digest`; a prefab's digest is `asset_store.prefab_digest`), and the asset it
      reuses. The Import window and `mapmaker asset import <bundle.zip>` send it.
      When the bundle leaves dependencies to the receiving library, send the plan's
      `dependencies` digest under `seen.dependencies` too. It covers the current status,
      revision and content of those models and materials, including absence.
    - A plan that differs now from `seen` is a 409 `changed` with the plan as it is: an asset deleted and made again
      at the same revision is a fresh review. A conflict left unanswered is a 400 `choice` naming each.
    - A replace's write holds the content digest it was reviewed over (`commit_many` items' `digest`, checked in its
      lock with the revision), so a change between the import's own plan and its write is a 409 `changed` too.
    - On a pack the plan includes `selected`, `gameAssets` and each row's `requiredBy`. Local files
      that an import would reuse are checked before relying on them. The result returns `selected`
      with the resolved source and destination IDs in `imported`.
    - Otherwise the writes form one change (`AssetStore.commit_many`).
      - Every model, material and saved look is staged whole first. All steps use one journal
        (`.workshop/journal/many-<id>.json`, `publication.swap_many`). Journals with individual
        look files use version 2. Recovery also understands the earlier final-look receipt.
      - The prefab, its references remapped to the ids and revisions written here and its schema this editor's, is
        validated, then saved last by its own store.
      - A failure at any step leaves every asset and the prefab as they were.
      - A stop part way is settled whole by the next `recover()`. It keeps the change if the journal is committed, or
        if it is placed and the prefab landed at its revision with its digest; otherwise it rolls the change back.
    - The answer is `{imported [{kind, id, source, revision?, name?, action: add | same | reuse | kept both |
      replaced, notes?}], written, missing, prefab?}`. A written row's `notes` are its write's (`{code, words}`: a
      wreck or a slot's material the library lacks). Each write is logged as `asset` `do: bundle import`.
- **A prefab's file alone** (`POST /prefabs/import`) now answers `missingModels`: the models it places that the
  library lacks.
- **A bug report** ([asset_report.py](../tools/viewer/asset_report.py), bug_report.py):
  - With `project`, the zip adds `project/assets.json` for a project that places models, or whose last build took
    some: `{schema: "xcom-map-workshop/report-assets", models [{id, placements, named, library {state, revision,
    digest, bytes, files, triangles, slots {count, names}, collision {mode, cell}}}], build [{id, state, revision,
    digest, files, sameAsLibrary}]}`. It names no file: a record's origin and its kept source files carry the names
    of the user's computer.
  - The build's `package/manifest.json` in the zip names its assets' files by place (`model.glb`, `source/1`, ...).
  - **`GET /bug-report.json`** offers, after the five parts, `{key: "originals", available, checked: false, bytes,
    files [{name: "<id>: <file>", bytes}]}` when the open project places models the library holds.
  - **`POST /bug-report`** takes `originals` among its parts. It adds `assets/<id>/model.glb` and
    `assets/<id>/source/<n>`, smallest first, each whole while the zip stays under `REPORT_MAX` (9,500,000 bytes).
    A file that does not fit is named in `leftOut` and never cut.
- **The Tiles view** (`GET /assets/models/<id>/tiles.json?mode=&cell=&turn=<0-3>`, section 27d's route): `turn` quarter
  turns of yaw (16,384 each) about the pivot (`asset_tiles.forecast`); the answer gains `turn`, `corner`, `dims` and
  `rows` [{tile, at, filled, partly, floor, onModel, cover {way: low | high}, gaps}], a way being the world axis from
  the tile toward the side it takes cover from. A turn that is not 0 to 3 is a 400. Turned about a tile corner, the
  forecast is the unturned one turned with the model (F-670). The page draws the rows with Tactical Preview's overlay
  (`tactical_overlay.js` `forecast`) and turns the model with them (`assetView.info()` gives `tilesView`, `turn`,
  `tilesDrawn`).

## 27f. The asset view's light: Bake preview, the stage's light, Source look, Game camera and the Lightmap view (19 December 2026, asset library stage L3b)

- **Bake preview** ([bake_preview.py](../tools/viewer/bake_preview.py), the routes under `/assets/bakes`):
  - **`GET /assets/bakes.json?asset=<id>`** gives `{version, running, estimate, triangles}`. `running` is a job running
    now (its view), or null. `estimate` is `{seconds, from: last | size, last?}`: the last preview's time, or 12 s
    plus 0.5 s for each thousand triangles.
  - **`POST /assets/bakes {asset, revision, digest, changes, stage, turn, look?}`** answers in one of three ways:
    - 200 `{state: ready, key, asset, kept: true, preview}` when a preview of exactly these inputs is kept;
    - 202 when it starts a job, giving the job's view `{id, asset, key, phase, progress, stage, error, errorCode,
      createdAt, state, seconds}`;
    - with `look`, 200 `{state: none, key, asset}` when nothing is kept: a look never starts a job.

    Its refusals:
    - 409 `asset-changed`: the store's revision or record digest is not the one the page read. The asset view never
      meets it from its own save (asset_bake.js `saving`, `saved`; F-971): a save is sent once every look asked
      before it is answered, and no look or bake is asked until the save has ended and the model is read again.
    - 409 `bake-busy`: another preview is running (`job`).
    - 409 `build-slot`: a build holds the shared slot (`building`).
    - 409 `install-unavailable`.
    - 400 `bake-request` or `bake-stage`: a request that is not of this form.
  - **`GET /assets/bakes/<job>.json`** gives a job's view. Its `state` is running, ready (with `preview`), failed
    (`errorCode`, such as `bake-build`, `bake-export`, `bake-layout`, `stage-unprepared` or `stage-donor`) or
    cancelled. An unknown job is 404 `bake-job`. **`POST /assets/bakes/<job>/cancel`** stops it.
  - **Inputs:**
    - `changes` holds the asset view's unsaved edits (asset_writes.EDITABLE: size, pivot, `slots` as `{source, glow}`,
      collision, light, flags).
    - `stage` is `{sun: {rotation [three whole units], color [three bytes], brightness 0 to 100}, light: {location,
      color, brightness 0 to 16, radius 16 to 4096} | null, map?: catalogue id}`. As in map supplies the map name.
      The server reads its WorldInfo Lightmass environment from the installed or imported package (F-895).
    - `turn` is 0 to 3 quarter turns, the Tiles view's.
    - The key is the SHA-256 of `{version, asset, revision, base (the saved record's digest, a slot's base and backs
      among it), draft (the draft's, including file digests), stage, turn, tools, materials, stageMap, environment}`
      as canonical JSON.
      `environment` is [R, G, B, intensity] in As in map, omitted in Stage and in a prefab with no map. `stageMap` is
      the SHA-256 of the install's CB2_MP_Blank (left out where no install is set). `materials` is
      `{material id: {textures: {role: texture key}, values}}` of the materials from pictures the draft's slots are
      bound to, on the slot use's base (its glow and shine among the values) (`slot_materials`; a material the store can't give is its state, such as `missing`), and is left out
      for a model bound to none. A picture replaced is a new bake; a repeat changed is not (a slot's mapping is its
      model's). The job's capture is checked against it, so a material saved while the bake is prepared is 409
      `asset-changed`, and the draft's edits are put on the model alone (a bound material is captured as kept).
  - **The build:** one model, and the test light where it is on, made into a project on CB2_MP_Blank by the prefab
    test's preparation. The stage's sky domes are taken out, its ground is shown, and its sun is set from `stage.sun`
    at 13:00 (`day`).
    - Unlike a prefab test, it is not marked as one: the sun stays static and is baked, with no live fill.
    - It is named `bp_<code>` (patch `bq_<code>`) and built in `<builds>/.bake-previews/<short>/`, from that folder's
      capture of the draft (`asset_pins.capture` with its edit), on the shared slot, with origin `bake`.
    - It publishes, supersedes and installs nothing. Its folder is deleted once its preview is kept; a failed job's
      folder is kept until the next job starts.
  - **The kept preview:** `<cache>/assets/<draft digest>/bake-<code>-<16 hex of the key>/`, served under
    `/cache-assets/` (`file_path`: `preview.json`, `layout.bin` and `texture-build-<n>.dds|png` only).
    - `preview.json` holds `{version 1, key, inputs, asset, digest, buildId, builtAt, seconds, triangles, parts, light,
      layout, tiles, sun, diagnostics}`.
    - `light` is `{buildId, pieces, textures, base, models: {version, placements: [the one]}}`: the model's own
      records and atlases, the stage ground's left out.
    - `layout` is model_light.py's record of the draft.
    - `tiles` is `{rows, counts}`: the built grid's tiles round the model in the Tiles view's rows, filled being
      OCCUPIED, partly OCCUPIED with PARTLY, and cover ways from the tile flags.
    - A preview is reused only for an exact key.
- **The page** ([asset_bake.js](../tools/viewer/web/asset_bake.js), rules in
  [asset_bake_rules.js](../tools/viewer/web/asset_bake_rules.js)):
  - The dock's Bake preview button gives the estimate in its tip, and Cancel stops a running job.
  - The light chip is live, baking with its percent, baked (kept), stale, or failed. A stale chip gives its reasons in
    its tip and one line, by the fields its request differs in (`staleReasons`).
  - Opening a model, and each change, only looks for a kept preview (`look`, debounced 250 ms).
  - Opening another model cancels a running job and forgets it. An answer for another model, other inputs or a
    model read again lights nothing.
  - The Lightmap view takes the preview's light off the parts while it is on.
  - The Tiles view draws `tiles` in place of the forecast while a preview lights the model, and says so.
- **The stage's light** ([asset_stage_light.js](../tools/viewer/web/asset_stage_light.js), rules in
  [asset_stage_rules.js](../tools/viewer/web/asset_stage_rules.js)):
  - **Stage** has a sun of `{heading, height}`, starting at 225 and 50 degrees, colour [255, 245, 215] and brightness
    1.1, with a dim fill standing in for the floor's bounce.
  - **As in map** takes the open map's sun, sky light, fog, grade and bloom (game_look.js `atmosphereFor` gives them,
    or none in Stage). A Bake preview under it bakes the map's sun direction, colour and brightness and gathers the
    map's indirect sky light on the stage. The private build passes `--preview-environment` to the relight. Stage
    keeps the blank map's black sky.
  - The map's local lights are off either way.
  - The sun is turned by a gizmo of two rings (view_gizmo.js `tilt`). The test light `{on, at, color, brightness,
    radius}` is moved by its own gizmo. Both follow the Snap rule.
  - `sunRotation` gives whole rotation units, and the page and the server take the same cases
    (`tests/bake_stage_cases.json`).
  - The state is kept for the session (`workshop.assetStage`) and never written into the asset.
- **Source look and Compare** ([source_look.js](../tools/viewer/web/source_look.js)).
  - The model record's `source` is `{url: /assets/models/<id>/file?name=<file>&sha256=<sha>, scale (64 x size),
    offset (the pivot's, in the page's axes)}` (asset_page.py, `PAGE_VERSION` 4).
  - three.js's glTF loader reads the file with its own materials: cut-out, blend and double-sided as the file says.
    It is drawn in a scene of its own under an even studio light.
  - Compare's divider is a scissored pass left of the split.
- **Game camera** ([game_camera.js](../tools/viewer/web/game_camera.js)) takes the game's script defaults, held with
  `tools/shapes/sheets.py` in `tests/twin_constants.json` `gameCamera`:
  - direction (-0.59, 0.52, -0.62), a pitch of 38.25 degrees and a yaw of 138.6 degrees;
  - 70 degrees across;
  - 1256 units at zoom 1, the zoom running from 0.25 to 4;
  - eight turns of 45 degrees.

  It looks at the middle of the model's foot.
- **Lightmap view** ([asset_lightmap_view.js](../tools/viewer/web/asset_lightmap_view.js)):
  - `GET /assets/models/<id>/light.json?scale=&density=` (model_light.py, record version 2) lays the light at a density
    not saved yet. The record gains `counts {triangles, corners, vertices, meshes, charts}`.
  - The view draws a checker cell a texel and a tint a mesh, and the chart edges from the layout's corners
    (`chartEdges`).
- **Notes** (asset_page.py `conversions`) are what the Build changes of the file: the file's notes and each slot's,
  the glow left to Materials. The asset view adds the Build's mesh, its corners joined and its meshes cut, from
  `counts`.
- **For agents:**
  - `mapmaker shots asset <id> [--map] [--light stage|map] [--turn] [--baked] [--timeout]` (asset_pictures.py) takes
    these pictures in a headless page.
  - The test hooks are `viewer.assetView.info()` (`stage`, `bakePreview`, `source`, `lightmap`, `camera`, `builtTiles`,
    `counts`, `notes`), `forPicture(on)`, `gameCamera({turn, zoom})`, `setLightmap(on)`, `setCompare(on)`,
    `stageLight.set(...)`, `stageLight.setMode(...)`, `stageLight.ringPoint(axis)` and `stageLight.gizmoPoint()`.
  - `info().stage.shadows` (F-870): `asked` from a change of the stage's sun, its frame or the model under it until a
    frame has drawn the sun's shadow map again, then `drawn` (`none` where the sun casts no shadow). A frame read for
    its light waits for it; the Source look draws the file without it, so it stays `asked` there.

## 27g. A material made from the user's pictures (material record 1; 19 December 2026, asset library stage L4a)

**The record** (`<assets>/materials/<id>/material.json`, kind `material`, `xcom-map-workshop/material` schema 1;
[material_assets.py](../tools/viewer/material_assets.py) is its rule, the store's one check asks it). Beside section
24's common fields and `files` (each picture's role `picture`, stored as `<role>.<kind>`, its kind told by its bytes):

| Field | Form | Default |
| --- | --- | --- |
| `pictures` | `{role: file}`: `colour` (required), `normal`, and a packed `mask` (red shine, green glow, blue metal) or any of `shine`, `metal`, `glow` (greys), never both | |
| `normal` | `{green: directx \| opengl, by: given \| name \| default}`, with a normal picture only | DirectX (the game's), or what its file name says (`_NormalDX`, `_NormalGL`, `_nrm`) |
| `repeat` | `[along, up]`, game units, 1 to 100,000 | `[192, 192]` |
| `mapping` | `tile` (both ways) or `along` (along only, fitted once across: a band such as a dado, its foot at the zone's foot) | `tile` |
| `surface` | stone, brick, plaster, concrete, tile (PM_Masonry); sand, dirt, earth (PM_Dirt); gravel, metal, wood, glass, cloth, asphalt, foliage, water, alien (their own) | stone |
| `sizes` | `{colour?, normal?, mask?: [w, h]}`, each side a power of two from 64, at most 1,024 (the mask 512) | the picture's, fitted (picture_file.fit_size) |
| `values` | `{shine?: 0..1, glow?: 0..16, tint?: [r, g, b] 0..1}` | shine 0.2, glow 1 where it glows, no tint |

Example:

    {"schema": "xcom-map-workshop/material", "schemaVersion": 1, "id": "blue-dado", "name": "Blue dado",
     "tags": ["tile"], "revision": 1, "origin": {"how": "made"}, "licence": "CC0", "credits": null,
     "files": {"colour.png": {"role": "picture", "sha256": "...", "bytes": 912345},
               "normal.png": {"role": "picture", "sha256": "...", "bytes": 1034567}},
     "pictures": {"colour": "colour.png", "normal": "normal.png"}, "normal": {"green": "directx", "by": "name"},
     "repeat": [128, 64], "mapping": "along", "surface": "tile", "sizes": {"colour": [512, 256], "normal": [512, 256]}}

It names no base: a material is made for no one use. **The pictures** are read by
[picture_file.py](../tools/bake/picture_file.py), the one reader: PNG, JPEG, TGA and 2D DDS (DXT1, DXT5, RGB8,
RGBA8), told by their bytes, at most 64 MiB, 4,096 a side and 16 Mi pixels, held to that from the header before a
pixel is decoded; a refusal's codes `picture-kind`, `picture-bytes`, `picture-empty`, `picture-side`,
`picture-pixels`, `picture-short`, `picture-damaged`, `dds-header`, `dds-2d`, `dds-format`, `dds-short`, each with
what to do. The originals are kept as given.

**The textures** ([material_pictures.py](../tools/bake/material_pictures.py), encoded by material_make): `Diffuse`
the colour made linear, times the tint, resized in linear light, stored sRGB; `Normal` the normal map (an OpenGL one's
green turned once), each mip's vectors unit again, linear, TC_Normalmap, TEXTUREGROUP_WorldNormalMap (flat at 64 where
none); `Spc_Ems_Mpc_Opc` red the shine raised where metal (`shine + (1 - shine) * 0.65 * metal`), green the glow,
stored sRGB as the game's (F-433), 64 square where only values give it. All DXT1, opaque (a colour picture's alpha is
not read, noted `material-alpha`). Each texture's key is a SHA-256 of what it is made from.

**Its uses.** A made wall's face surface or band and its trim, a floor's or roof's top and underside, a ground
shape's top (section 25a's zones, `{material: {asset, revision}}`) and a model's slot (`slots[k].material: {asset,
revision}`): each built on `PROP_Objects` by the recipe (`material_pictures.USE_BASES`; F-746 and F-740), its
`PhysMaterial` its surface's. The Build writes its textures once a map and size and one instance a base, named
`XMW_M_<id>_<digest12>_PO` in `XComMapEdGeo.Materials` ([custom_materials.py](../tools/bake/custom_materials.py)); a
fracturing piece's destroyed entry is left empty, so a broken wall keeps it (F-590). The staging brings PROP_Objects'
master and the physical material from URB_Bar to a map that lacks them. A use whose base is not offered, or a
material the build did not capture, is left to the look (`custom-material-use`, `custom-material-missing`; a model's
slot `model-slot-material-missing`), naming the use and the remedy. The manifest: `nativeCopies.customMaterials`
`{textures [{name, export, role, width, height, mips, bytes, asset, key, format}], instances [{name, export, asset,
digest, base, route, use, bytes, phys, textures}], shared {textures, instances}, phys [...]}`; `assetWeight` a row of
kind `material` a material, counted once.

**The page's reads** ([material_page.py](../tools/viewer/material_page.py), behind `handle_assets`; reads only):

- `GET /assets/materials.json?q=` `{version 1, materials [{id, name, tags, revision, savedAt, state, record,
  sample, favourite?}], folder, deleted}`.
- `GET /assets/materials/<id>.json` `{version, kind 'material', id, name, tags, revision, savedAt, digest, fields
  {pictures, normal, repeat, mapping, surface, sizes, values}, pictures {role: {file, kind, width, height, alpha}},
  built {Diffuse|Normal|Spc_Ems_Mpc_Opc: [w, h]}, uses [{use, base, route, phys, works, words}], mapping (the surface a
  zone takes by default), material (its page material's id), materials {id: record}, textures {id: {url, container
  'dds', format, role, side, size, srgb}}, weight (material_weight.card), approximation, origin, licence, credits}`.
  The page material is the Build's instance drawn by the control's program (asset_page.slot_material) with the
  material's own textures, each `/cache-assets/textures/<key>.dds` around the exact mip blocks the Build writes; where
  the control can't be read, a plain record, said in `approximation`. A missing one is a 404 with `code: missing`.
- `GET /assets/materials/<id>/sample.png` its Diffuse's first mip decoded, a PNG.
- `POST /materials/zones.json` names a material from pictures by the store's live capture (section 25a).
- `GET /assets/models/<id>.json` draws a slot bound to one in it (`slots[k].bound` its id, `slots[k].binding`
  {asset, revision}: section 27i), and gives the file's own material beside it (`slots[k].own`, a page material id,
  `asset:<digest>:m<k>:own`), which a Reset draws at once.

The page draws a zone naming one in the Game look ([made_zone_wiring.js](../tools/viewer/web/made_zone_wiring.js):
the zones' answer, then the material's record, into the scene's tables), and the piece panel's read-only line names it
by its name (`Materials: face 1's band Blue dado (blue-dado).`). A zone's row
([zone_rows.js](../tools/viewer/web/zone_rows.js) `zoneRows`: `asset` {asset, revision}) names it by the zones answer's
row `label`, "your material, from pictures".

**The picker's list** (`POST /materials/offer.json {on}`, [material_offer.py](../tools/viewer/material_offer.py)
`mine`): beside the game's `rows`, `mine` lists the library's materials made from pictures for that kind of piece,
read each time: `{asset, revision, name, mine: true, kind (the picker's, from its surface), tags, tiling (tiles |
bands), repeat [u, v], mapping (the surface a zone takes by default), zone ({material: {asset, revision}}, the entry a
zone names), sample (its sample.png), surface, base, phys, status (offered | refused by the Build's own table of the
use's base, code custom-material-use), evidence (played), weight {disk, memory} once a map}`; one that can't be read
is a row refused with its reason. With `paths` (the eyedropper) no `mine` is given. The Mine chip that shows them is
section 27i's; with `on: 'slot'` only `mine` is given.

**Its weight** ([material_weight.py](../tools/viewer/material_weight.py)): its textures and its instance weighed by
model_weight's rule (disk each export compressed alone, memory its bytes), once a map however many pieces and slots
name it; `card` adds each smaller size's memory and disk (`choices {colour|normal|mask: [{size, memory, disk}]}`, disk
scaled by the size it has now). `asset_weight.forecast_box` adds a row of kind `material` for each one a document's
zones or its models' slots name (`missing` the ids the store lacks).

**Who names it** (`material_assets.users`): the store's models whose slots are bound to it and the documents whose
zones name it. A delete goes ahead and names them.

**The map maker** ([material_commands.py](../tools/mapmaking/material_commands.py), in the workspace's own store):
`mapmaker asset new material <id> --colour <file> [--normal <file>] [--normal-green directx|opengl] [--mask <file> |
--shine/--metal/--glow <file>] [--repeat <u>[x<v>]] [--fit-across] [--surface ...] [--size <n>] [--shine-value]
[--glow-value] [--tint r,g,b] [--preview]`; `asset set <id> [--type material] ...` (a picture given again replaced,
`--drop <role>`, `--tile`), `asset show|check <id> --type material` (data.material {pictures, built, uses, weight},
data.usedBy), `asset delete <id> [--type]` (`material-in-use` warned, it goes ahead), `asset list --type material`,
`looks material --mine` (each one's zone form `{asset, revision}`), `asset set <model> --material <slot>=<id>|file`.
A generator's `materials=` and the change list's `material` operation take `{asset, revision[, mapping]}`; `check
project`'s `materials` part judges them on the workspace's store (`custom-material-missing`, next `mapmaker looks
material --mine`), its `models` part a placed model's (and its wreck's) slot bound to one the store lacks
(`model-slot-material-missing`, as the compile's, its coverage `slotMaterialsMissing`), `needs` gives a row of role
`asset`, kind `material` each, and `check size` the build's row of kind `material`.

**Bundles** ([asset_bundles.py](../tools/viewer/asset_bundles.py), bundle version 1, its kinds `model`, `material`,
`prefab`): a material travels as `materials/<id>/material.json` (its record as the store keeps it) and its pictures
`materials/<id>/<role>.<kind>`, each declared in the manifest with its size and SHA-256 and the content digest; read
back by the store's validator, every picture through `material_assets.check_picture` (a picture the reader refuses
refuses the bundle, its code the reader's). A model's bundle carries the materials its slots are bound to; a prefab's
those its zones name and its models' slots name, each once (left out, they are named in `missing`). `GET
/assets/bundles/material/<id>.json|.zip` exports one alone, as `mapmaker asset export <id> [--type material]` does.
An import ([asset_exchange.py](../tools/viewer/asset_exchange.py)) judges each by content digest as a model is (the
plan's `materials`: add, same, reuse, conflict with `keepAs` and `choices`, `uses` the saved projects and prefabs using
it: pieces whose zones name it, and placements of models whose slots, or whose wreck's slots, are bound to it), writes them first, and points the bundle's models' slots and its prefab's zones at where each ended
(its new id on keep both, its next revision on replace, the library's own where the same or reused). The Import
window's rows and `seen` include them (`asset_exchange_words.judgedRows`). For a conflicting material, `uses.models`
lists the model IDs whose slots or wreck slots use it. Replace counts their open placements and pieces with
directly named zones once per piece, alongside `uses.projects` and `uses.prefabs` for saved work.

**An agent's offer** ([asset_offers.py](../tools/viewer/asset_offers.py), offers version 1): `GET /assets/library.json`
lists `materials` ({id, name, tags, revision, savedAt, state, digest, drafts, pictures, repeat, mapping, surface});
`GET /assets/materials/<id>/files.json`, `GET /assets/materials/<id>/file?name=&sha256=` and `POST
/assets/materials/<id>/offer {upload, record, expectedRevision, require, proposal}` are a model's routes for a material
(each picture held to the one reader before the save's own checks; a write behind the same-origin check). `mapmaker
asset import <id> --editor [--type material] [--proposal [<ref>]] [--apply]` offers one (its links
`asset-links/material-<id>.json`, its transfers `asset-transfers/material-<id>/`, `asset recover` settling one cut
short); `publish`, `put` and `prefab import` hold the materials a document's zones name to the user's library as its
models (`assets-not-in-library` naming the material, next the offer with `--type material`), a material neither
library holds a note (`material-in-neither`: their Build draws the zone in its look's own), never a refusal; `needs`
gives the user's library's row for each (`needs_rows`, keyed `material:<id>`). The editor refuses a model whose slot
names a material its library lacks (`slot-material`), so a bound model is offered after its material.

## 27h. A model that breaks, in the editor: the Breaking section, the Wreck view and a placement's wreck (19 December 2026, asset library stage B2)

The record and its rules are section 24a's (asset_breaks.py); the Build's part is 26.7. The page keeps no rule of its
own about which model may be a wreck or what a save refuses: it asks the server.

- **The routes** ([asset_break_page.py](../tools/viewer/asset_break_page.py)), reads only:
  - **`GET /assets/models/<id>/breaks.json`** gives `{version 1, id, refusal, wrecks, effects, blasts, hitPoints:
    {default, most}, shadows: {kept, none}, bring, footprint}`, `footprint` being the model's collision box at its own
    size as the Build takes it (model_breaks.footprint: `[x0, x1, y0, y1, z0, z1]`, game units in the model's frame),
    or null where its geometry can't be made.
    - `refusal` is null, or `{code: wreck-breaks, words, users}` where the model is another's wreck: it may not break,
      said before any save.
    - `wrecks` is `{id: {ok}}` or `{id: {ok: false, code, short, words}}` for every model of the library: `wreck-self`
      (this model), `wreck-breaks` (one that breaks itself), `wreck-revision`, `unreadable`. The words are the store's
      own refusal, its remedy in it (asset_breaks.wreck_refusal). Models only: a material made from pictures (section
      27g) or any other kind is never a wreck and is not listed; a record naming one meets what the store says of a
      wreck the library lacks (`wreck-missing`).
    - `effects` and `blasts` are the presets as rows: `{name, label, words, offered, plays, disk, bytes}`; an effect's `systems` and `lasting`; a blast's `blasts [{radius, damage, offset}]`, `reach`, `damage`,
      `radius`, `burns`, `burnPlays`, `burnDisk`, `burnBytes`, `system` and `burnSystem`. `offered` is
      break_presets.offered: a preset switched to played in its `OFFERED` table is offered here with nothing else
      changed (the shared cases `tests/break_cases.json` `presets` hold the page's lists to it). A row's `label` is
      break_presets.label (dust's Rubble, stage B1b).
    - The blast rows are this model's (stage B3): each blast where the Build sets it off on this model's footprint
      (break_presets.placed_blasts, the compiler's own call: the small blast one blast at the box's middle, a foot
      high, radius 48 plus the box's larger half, F-729), `reach` from the model's middle, and `onModel: true`,
      `words` (break_presets.words with the footprint: the radius and how far past the model's sides it reaches, as
      the Build's note says it) and `beyond` (`[x, y]` units past its sides). The page draws the ring from these rows
      and keeps no rule of the blast's reach.
    - `bring` is `{path: {disk, bytes}}` of every effect and sound a preset plays (BRING_DISK, BRING_BYTES), so the
      page counts each once.
  - **`POST /assets/models/<id>/breaks.json {breaks, tiles?, turn?, collision?}`** checks a draft's `breaks` (null: it
    stays whole) as a save would (asset_breaks.check and references): `{id, ok, problem, notes, words, wreck?, tiles?,
    footprint?, blasts?}`; with the draft's `collision` (`{mode, cell?}`) `footprint` and `blasts` are the blast rows on
    the draft's collision box, so a change of the Collision view moves the ring before a save;
    `words` being asset_breaks.describe's lines as the editor says them (`page=True`: what the Build makes, a preset it
    does not offer left out; the page records' `breaksWords` are the same).
    `problem` is null or `{code, words, wreck?, users?}`; `wreck` is `{id, name, users}` (the models that would leave
    it, this one counted); `tiles` (with `tiles: true`) is asset_page's wreck forecast of the draft's wreck at the
    draft's offset, the saved model's geometry kept (`_wreck_tiles(..., draft=)`).
  - **`GET /assets/models/<id>/reach.json?scale=x,y,z[&mode=m&cell=c]`** gives `{version, id, scale, footprint,
    blasts}`: the blast rows on the model's collision box at a placement's signed scale (a mirror counted), each as
    breaks.json's on-model rows, `footprint` null where its geometry can't be made. A scale outside the store's range
    is refused (400, code `scale`), as light.json refuses one.
  - **`GET /assets/presets.json`** gives `{version, effects, blasts, bring}` alone (each blast row on a model one tile
    across, no `onModel`), for a placement's panel.
- **The save:** `breaks` is one of asset_writes.EDITABLE. The page sends it whole, or null for a model that now stays
  whole; merged_record takes it whole (a field taken away goes) and the store's validator and references judge it.
- **The asset view's edit** ([asset_view_rules.js](../tools/viewer/web/asset_view_rules.js)): `editOf` copies the
  record's `breaks` (or null) and `changesOf` sends it where it differs, a break whose fields came back in another
  order counting as the same (`sameBreaks`). A Bake preview's request carries the whole break only where its baked
  shadow differs from the saved one, and a preview goes stale on it ("its baked shadow":
  [asset_bake_rules.js](../tools/viewer/web/asset_bake_rules.js)).
- **The Breaking section** ([asset_breaking.js](../tools/viewer/web/asset_breaking.js), rules in
  [asset_breaks_rules.js](../tools/viewer/web/asset_breaks_rules.js)), closed when a model opens, its state on its
  head ("stays whole", "leaves nothing · 90 HP", "a wreck · 40 HP · sparks · car blast"):
  - What is left: Stays whole, Breaks and leaves nothing, Breaks and leaves a wreck. A wreck is picked from a pop-over
    of the user's models beside the panel (search, cards with the Models tab's pictures); a model the store would
    refuse is dimmed with its short reason and its words as the tip, and is not picked. Another wreck starts pivot on
    pivot; the same one keeps its offset.
  - Hit points a placement starts with: a whole number from 1 to 2,147,483,647 (`hitPointsTyped`, held to the store's
    rule by `tests/break_cases.json`); a wrong one is said and the old one kept.
  - Effect: a list of the offered presets, each with what it adds to a map; no row at all while none is offered and
    the record names none (`presetRowShown`). A preset this editor does not offer is not listed or named, with one
    exception: a record that already names one (a newer editor's, a trial's) shows that name in its own row, said with
    what the Build does with it (`leftOutWords`: it leaves it out, and the model breaks without it), and it can be
    changed to an offered one or None there. The head, a placement's words and the page's `breaksWords` leave it out.
  - Blast: None and the offered presets with their radius in tiles and damage (no row while none is offered and the
    record names none; one the record names that is not offered shown as above, greyed); burns first
    (stored only where it differs from the preset's own); the warning (`blastWarning`), which never refuses; and while
    the section is open the blast's rings on the stage in `--ember`, the tiles whose middles a ring reaches tinted
    (`ringsOf`, `tilesReached`: the pivot on a tile corner, offsets in the actor's frame from its pivot), from the
    route's rows on this model (the draft's collision once its check answers). The warning says the reach in the
    Build's words where the row is the model's (`It blasts when it breaks: radius ... beyond its sides`).
  - Baked shadow: Kept (as the game's props) or None, with the server's words of each.
  - Play (Space): the model hidden, its wreck in its place, and the effect's, the blast's and a burning turn's particle
    systems drawn where the open map's export has them (effects_wiring.js `ghostLikeness`); what it can't draw is
    said. It ends by itself after about four seconds.
  - Weight: the wreck's own weight once a map, and what the presets bring into a map that lacks them
    (`presetsWeight`).
- **The Wreck view** ([asset_wreck_view.js](../tools/viewer/web/asset_wreck_view.js)), a row of views.js's Views list
  (`editWreck`, Shift+K), shown while the model open leaves a wreck; one view at a time with the Collision, Tiles and
  Lightmap views:
  - The wreck is drawn solid at its offset (`wreckPose`: game x, y, z on the page's x, z, y, a game turn the other way
    round about the page's up), the whole model as an outline, or faint (the list's switch).
  - The offset is edited with a view gizmo (G moves, R turns to any angle with Snap off or by the angular step with
    it on) and a size handle (H, one factor, in the store's range of 0.01 to 100), each change one undo step of the
    asset's edit, written to `breaks.wreckOffset` with only its parts that are not none (`offsetRecord`). The wreck's
    own asset is never changed here.
  - The tiles and cover of the whole model (its saved collision) or of the wreck where it stands (the draft's forecast)
    are drawn as the Tiles view draws them, and said in the section (`coverWords`).
- **A placement** ([model_wreck.js](../tools/viewer/web/model_wreck.js)), in the map view and the prefab builder:
  - Its Model section names how it breaks, its wreck and its offered presets by name (`placedWords`), with Open the asset and
    Show the wreck. Show the wreck draws the wreck as a child of the placement's root at the placement's signed scale
    over the asset's offset (`S · O`, the root's pose above), its own parts hidden; nothing of the map changes, and it
    is forgotten with the page.
  - While it is picked, its blast's rings stand round it on the ground, at its pose, from reach.json at its signed
    scale (asked once a scale and revision), with the tiles of the map's grid whose middles a ring reaches tinted
    (`placedRings`, `tilesReached` on the map's grid origin); its Blast line is the route's words.
  - The Durability row ([durability.js](../tools/viewer/web/durability.js)): Default shows the asset's hit points, and
    the note says what Default, Custom and Indestructible mean; a model that stays whole says so by its asset's name and
    offers Open the asset to make it break.
  - Tactical Preview's cover before and after a break is not offered: it reads the built grid, and a grid of the map
    after the break is one no Build makes yet.
- **A placement built broken** (stage B3, D30): the Damage section ([made_breaking.js](../tools/viewer/web/made_breaking.js)
  with `modelBroken`, [model_wreck.js](../tools/viewer/web/model_wreck.js)'s) shows for a placed model in the map view and
  the prefab builder: Break (B) puts a model whose asset breaks in `destroyed` (its root's propState, the record's
  `state`: [piece_records.js](../tools/viewer/web/piece_records.js), [project.js](../tools/viewer/web/project.js)
  `validAdded`, [prefabs.py](../tools/viewer/prefabs.py); kept when a project, a paste or a prefab opens it:
  [scene_pieces.js](../tools/viewer/web/scene_pieces.js) `addedObject`), Repair takes it out, each one undo step; a model whose
  asset stays whole is told why (`brokenControls`, `brokenWhy`: [asset_breaks_rules.js](../tools/viewer/web/asset_breaks_rules.js)),
  nothing changed. Built broken it is drawn as its wreck at the asset's offset, as Show the wreck draws it, its own
  mesh put away and still picked where it stood, or as its box's outline where it leaves nothing; it has no ring, and
  Show the wreck is not offered on it. The map maker sets it by `mapmaker patch apply`'s `damage` (destroyed or
  restore on a placed model) and the `model` change's `state`, and `Doc.model(..., state='destroyed')`, each refusing a
  model whose asset stays whole with the reason; `mapmaker check project` stands it as its wreck (its box, roles and
  collision the wreck's under the offset, `project_checks.broken_box`), as nothing, or warns `model-state` where the
  compile leaves it out.
- **A wreck in the same file** (stage B3, the plan's D26, F-768; [asset_pairs.py](../tools/viewer/asset_pairs.py), the rule in
  [model_pair.py](../tools/bake/model_pair.py)): a file whose top-level objects (the scene's roots, as the one checked
  reader takes them: `model_file.scene_roots`) include some named `<name>_wreck` or `<name>_destroyed` (any case,
  Blender's `.001` passed over) beside others holds a model and its wreck. A collision helper goes with the half that
  draws what it names; an object below the top level is part of what holds it; a file of only one half is one model.
  - Each half is made a self-contained `.glb` of its own objects, the materials, textures, samplers and pictures they
    use, and the buffer views they read (`subset`), and read whole by the reader before anything is written.
  - The import's check (`GET /assets/uploads/<token>.json`) adds `pair: {default: 'pair', objects: {whole, wreck},
    ids: {whole, wreck}, names: {whole, wreck}, exists, whole, wreck}` (each half's found rows, as `found`'s); the
    save (`POST /assets/uploads/<token>/save {name, tags, as}`) with `as: 'pair'` writes both together
    (AssetStore.commit_many, the wreck first): the whole model named as given, breaking at 90 hit points
    (`DEFAULT_HIT_POINTS`) and leaving `{asset: <wreck id>, revision: 1}`; the wreck named `<name> wreck`, its id
    `<id>-wreck` where an id is given, else one made free from its name. Both take the file's origin as pivot and size
    1, so the wreck stands where the file puts it against the model and no `wreckOffset` is written (`offset_between`
    makes one where their pivots or sizes differ). `as` absent or `'one'` imports the whole file as one model, as
    before; it answers `pair: {wreck: {id, name, revision}, objects}` for a pair.
  - A reimport's preview (`GET /assets/models/<id>/reimport.json`) of a model that leaves a wreck the library holds,
    from a file holding a pair, adds `pair: {default: 'both', objects, wreck: {id, name, revision, users}, whole,
    wreckPreview}` (`whole` and `wreckPreview` each asset_reimport.preview_of's, of the whole half over the model and of
    the wreck half over its wreck; `users` the other models leaving the same wreck, which take the new one too). The
    reimport (`POST /assets/models/<id>/reimport {..., both: true, wreckRevision}`) writes both together, each keeping
    what was set on it (asset_reimport.plan), the model's `breaks.wreck` pointing at its wreck's new revision; a wreck
    saved since (`wreckRevision`) refuses both (409 conflict), a model that leaves no wreck is refused (422 `no-wreck`).
  - The Import window ([asset_pair_choice.js](../tools/viewer/web/asset_pair_choice.js), called where
    [asset_import.js](../tools/viewer/web/asset_import.js) lists a check's rows and sends its button): a Wreck row naming
    the objects, with A model and its wreck (chosen first) or One model, This model and its wreck (chosen first) or This
    model alone for a reimport; the rows above it are the choice's (the whole half's, or the whole file's).
  - `mapmaker asset import <file>` imports such a file as the pair by default (`--as-one`: one model; `--pair`: the pair,
    stopping with `no-pair` on a file holding none), its result's `data.pair` naming the wreck, the objects and the
    model's `breaks`, a `pair` note saying what was made. The map maker has no reimport.
- **For agents:** `mapmaker shots asset <id> --wreck` takes the Wreck view (`wreck.png`, its shots.json entry giving the
  wreck, its offset and its tiles' counts). The test hooks are `viewer.assetView.info().breaking` (`left`, `breaks`,
  `open`, `choices`, `check`, `ring`, `popover`, `play`, `weight`, `wreckView`), `viewer.assetView.setWreck(on)`,
  `viewer.assetView.breaking.wreck.gizmoPoint()` and `.handlePoint()`, and `viewer.modelWreck.info()` (its `rings`:
  `{id, blast, radius, rings, tiles}` of each placement whose rings stand) and `.toggle(id, on)`. `mapmaker asset check
  <id>` says a model's blast reach in the same words (its `model-blast` warning, with `reach` and `beyond`).

## 27i. Materials made from pictures in the editor: the material view, the Assets side's materials, Mine and a slot's binding (19 December 2026, asset library stage L4b)

The record is section 27g's (material record 1, grown in place by one field, `roughness`: a shine picture read turned
over); the Build's part is 27g's too. The page keeps no rule of what a picture is, what it costs or what the Build
does with a use: it asks the server.

**The writes** ([material_writes.py](../tools/viewer/material_writes.py), behind `handle_assets` and the same-origin
check; each an `asset` line of the editor log):

- `POST /assets/pictures?name=` a picture sent (its bytes the body; 64 MiB at most, picture_file.BYTES), answered
  `{upload, bytes, fileName}`, kept as `.workshop/pictures/<token>.pic` (asset_writes' pile `pictures`, 24 waiting at
  most: a 409 `busy` with its `limit` and a remedy) until the draft naming it is saved or let go; `DELETE
  /assets/pictures/<token>` lets one go. The page lets go every picture it sent that no document keeps: a failed
  batch's, one no role takes, one refused, a closed or replaced document's, and the open one's as the page goes (not
  into the back-forward cache) (KB-191).
- `POST /assets/materials/reading.json {uploads}` the reading of pictures given together, at most 12 of them
  (`material_writes.READING_MOST`, the page's `PICTURES_AT_ONCE`: the page refuses more dropped at once before sending
  any, and more sent is a 400 `limit-pictures` with `limit` and `found`), by
  [material_reading.py](../tools/viewer/material_reading.py) `read`: `{rows [{key, fileName, bytes, kind, width,
  height, alpha, role, by (name | content), why, roughness?, left?, refused? {code, words, remedy}}], roles {role:
  key}, roughness, normal {green, by, why} | null, name, notes}`. A role by the file name's last words first (`_BaseColor`,
  `_NormalDX`, `_NormalGL`, `_ORM`, `_Roughness`...), else by its content (a normal map, a grey, a colour); a refusal
  is material_assets.check_picture's, with its remedy; an occlusion or height picture is left out with why.
- `POST /assets/materials/draft.json {source?, pictures, fields, name?}` the draft's page record
  (material_page.page_record: section 27g's page record, its material id `asset:draft:material:<digest16>`), so the
  view draws what the Build would write before anything is saved. `pictures` {role: {upload} | {kept: true}} (kept: a
  saved material's own, with `source` {id, revision}); `fields` {normal, repeat, mapping, surface, sizes, values,
  roughness}. A picture replaced or added is always `{upload}`: a `{kept: true}` with no source, or for a role the
  source has no picture of, is a 400 `material-kept`; an upload no longer waiting is a 404 `missing` naming its `role`,
  with a remedy (drop it on its slot again), on this route and on both saves (KB-168).
- `POST /assets/materials.json {name, tags, licence?, credits?, pictures, fields}` saved as a new material (201,
  `{id, revision 1, ...}`); `PUT /assets/materials/<id>.json {expectedRevision, changes, pictures?, fields?, asNew?}`
  an edit saved as its next revision, or as a new material (Save as new); a revision not the one edited is a 409
  `{code: conflict, revision}`. `reading.json` and `draft.json` are routes of their own for a POST alone: a PUT or a
  DELETE of them names the material whose id is `reading` or `draft`, as a name Reading or Draft gives (KB-192).
- `POST /assets/materials/<id>/duplicate {name?}`, `POST /assets/materials/<id>/favourite {on}`, `DELETE
  /assets/materials/<id>.json?expectedRevision=` (moved to the deleted assets, naming what names it), and asset_writes'
  restore and deleted list, each row with its `kind`. A material deleted or restored from its card on the Assets side
  is followed at once as a save is (app.js `materialChanged`): the made pieces naming it asked their zones again (a
  gone one's drawn in their look's own), the models bound to it read again (a gone one's slots in their file's own),
  as the document opened again draws them.

**The material view** ([material_view.js](../tools/viewer/web/material_view.js), its pure rules
[material_view_rules.js](../tools/viewer/web/material_view_rules.js), its stage
[material_stage.js](../tools/viewer/web/material_stage.js); mock 5B):

- It opens in the asset view's frame (asset_view.js `frame`: the map put aside, the stage's floor and light, the
  editor's field of view), never beside a model: a model open is closed first, asked where it is not saved. It shows
  the Game look while it is open and gives the Look back as it was when it closes.
- Pictures dropped on the view (or chosen with the Assets side's Import…) are sent, read together, and open a draft
  at once when one is a colour picture; with none, nothing opens and the banner says what was read, each refusal with
  its remedy. Pictures dropped on a material open are put on it by their roles (one undo step), or dropped on one
  picture's slot, that picture for that role.
- The stage draws the material on three samples as the Build writes them: a wall panel (its foot a band 192 high, 2
  units proud, which a material mapped Along fits once up), a floor slab and a ground patch, each in the material's
  page record drawn by the Build's instance's program. One repeat's box stands on each sample with a white dot at its
  corner; a drag of the dot sizes the repeat (Snap off continuous; on, the linear step: across, up on the wall), Keep
  its shape moving both together. The Views list's switch hides the boxes.
- Its panel: the name, its state and tags, Save; Read from your pictures (each picture's row: its role and why, or why
  not); Uses (each use and its base, said); Pictures (a slot each: its thumbnail, Replace… or Add…, Clear for one not
  needed, the normal's green DirectX or OpenGL, the texture's size among the three largest the picture gives, each with
  its memory cost); Values (surface, shine, glow, tint); Repeat (along and up, Keep its shape, Both ways or Along,
  fitted once up); Light (the stage light's part); Weight (its textures and instance, on disk and in the game); Notes
  (licence, credits, what the server noted).
- Every edit is one undo step (Ctrl+Z, Ctrl+Y, the header's buttons); the header's Material button shows its name with
  a dot while it is changed, and its menu Save, Save as new, Export (a saved one's bundle) and Close. Closing,
  opening another document or leaving the page while it is changed asks first (the builder's dialog: Save, Don't save,
  Cancel); a draft's question says it is not kept and its pictures are let go. Keys while it is open: Ctrl+S, F frames
  the samples, C the battle camera's next turn, T the stage's sun; the map's own keys stand aside. In a text field,
  Ctrl+S saves what is being typed (the field committed first, a tag being typed added), and Ctrl with Z, Y, X, C, V
  or A is the field's own; the model view's keys do the same ([view_keys.js](../tools/viewer/web/view_keys.js),
  KB-189).

**The Assets side** ([asset_library.js](../tools/viewer/web/asset_library.js), [asset_words.js](../tools/viewer/web/asset_words.js)):
the Materials chip lists the materials, each card its sample in the Game look
([material_cards.js](../tools/viewer/web/material_cards.js): the page material on a box), its name, repeat, size and
star; Open, Rename, Duplicate, Delete, Restore and Export as a model's; Import… and a drop take pictures (a model or a
bundle as before). In this map counts the material where a made piece of the map names it.

**The picker's Mine** ([material_side.js](../tools/viewer/web/material_side.js), [material_picker.js](../tools/viewer/web/material_picker.js)):
the offer's `mine` rows are cards of their own ('asset:<id>' their key), listed project's first, then the user's
('Yours'), then the game's; a card's lines say its repeat, how it repeats, what it weighs and where the map uses it,
one the Build refuses for that use listed apart with why. The game's parent materials (an index entry of class
`Material`, `parent: true` on the offer's row: BLDG_Enterable, BLDG_Floors and their kin) are a group of their own at
the end, before the refused: they are the bases of the game's own instances and draw with no picture of their own. A
card chosen names `{asset, revision}` on the zone in one undo step, with no mapping of the zone's: the material's own
mapping is lowered by the Build. A zone naming an older revision than the library holds keeps it; its row offers
"Update to revision n" (the zones answer's `slots` give the library's revision: zone_rows.js `newer`), one undo step.
A material saved again asks every made piece naming it anew (made_zone_wiring.js `materialSaved`), so each draws the
library's revision and its row can offer the update.

**A model's slot** ([asset_slot_materials.js](../tools/viewer/web/asset_slot_materials.js), asset_view.js's Materials
fold): each slot's row says what it is drawn in, Choose… (the picker on Mine alone: `POST /materials/offer.json {on:
'slot'}` gives no game rows, since the Build builds a bound slot from a material from pictures only) and Reset. The
edit is `slots[k].material {asset, revision}` (asset_view_rules.js `boundWith`, the slot by its place k, sent with its
`source`), saved by the model's PUT
(asset_writes: null takes the binding away, a game material is a 400); the stage draws the bound slot from the
material's page record, and the model's page record gives a bound slot `binding {asset, revision}` beside `bound`,
and `own`, the file's own material for it: a slot saved bound and Reset in the edit is drawn in that at once, before
any save (stage D1). The material view's Frame (F) fits the samples to the part of the view the panel leaves
(material_view_rules.js `framedView`: every corner within nine tenths of it, in perspective).

**For agents:** `mapmaker shots asset <material id> [--type material] [--map] [--light stage|map] [--turn]`
([material_shots.py](../tools/mapmaking/material_shots.py)) takes the material view: `game.png`, `game-close.png`,
`wall.png`, `floor.png`, `ground.png` and `neutral.png`, its shots.json giving each one's look and camera and the
material's repeat, mapping and weight. The test hooks are `viewer.materialView` (`open(id)`, `openPictures(files)`,
`info()` {id, revision, edit, dirty, draft, undo, redo, reading, page, drawError, refusals, stage {dots}, drawnNow},
`edit(change)`, `undo(back)`, `save()`, `putPicture(role, file)`, `gameCamera({turn, zoom})`, `closeOn(sample)`,
`forPicture(on)`, `close()`, `closeNow()`) and `viewer.assetWindow.state()` and `.setChip(key)`.

## 27j. Saved looks (asset record `look` 1; 19 December 2026, asset library stage M6)

A saved look is a made wall's look-bearing choices kept in the user's library (section 24: `looks/<id>.json`,
revisioned, previous revision kept, deleted into `.workshop/deleted/look`, restored, starred), and given to other walls
by copying them in: the wall then holds its own copy, so renaming, changing or deleting the look changes and breaks
none of them. Mock 8A; plan sections 12.4 and 40.

**The record** ([saved_looks.py](../tools/viewer/saved_looks.py), the one rule; the store's validator asks it):

```json
{"schema": "xcom-map-workshop/look", "schemaVersion": 1, "id": "red-brick-wall", "revision": 1, "name": "Red brick wall",
 "tags": [], "origin": {"how": "made", "at": "..."}, "licence": null, "credits": null, "piece": "wall", "setting": "Urban",
 "choices": {"look": {"mesh": "URB_Bar_FRAC.Meshes.URB_BarIntWallB_FRACTURED", "measure": 1},
             "sides": {"A": {"surface": {"material": {"asset": "red-brick", "revision": 2}}},
                       "B": {"look": {"mesh": "URB_Bar_FRAC.Meshes.URB_BarIntWallA_FRACTURED", "measure": 1}, "side": "B"}},
             "materials": {"trim": {"material": {"game": "URB_Bar.Materials.Bar_Trim"}}},
             "mapping": {"surfaces": {"faces": {"mode": "size", "u": 192, "v": 192}}}},
 "created": "...", "savedAt": "..."}
```

What a look keeps is taken **by exclusion**: every field of the wall's numbers (its request's `wall`, the free form:
section 4) but those `saved_looks.LEFT` names, so a field a later stage adds to a wall's numbers is kept and given
without a change to the rule:

| Out: each wall's own | Fields |
| --- | --- |
| its size | `x0`, `x1`, `y0`, `y1`, `z0`, `z1`, `tall` (and an older form's `storeys`, `height`) |
| its joined cap | `cap` (the dimensions of the cap, whose trim material follows the look) |
| its gaps | `openings` |
| its break pattern | `seed` |
| its place | `mappingOrigin` (and the record's `location`, `rotation`) |
| what the editor and the Build work out | `free` (the form), `ends`, `posts`, `whole`, `slotMapping` (its joins and lowered zones) |
| outside the numbers | the record's `id`, `actor`, `from`, `components`, `prefab`, `partner`, `flags`, `durability`, `tinted`, `hidesWithFloor`, `state`, `sizeBy`; the request's `blasts`, `breaksFurther`, `breaksInBattle`, `posts`; the project's groups (and so its name) |

| In: the look's | Fields |
| --- | --- |
| the base look | `look` (absent: the default; a look id; a donor look `{mesh, measure}`) and `plain` |
| the faces | `sides`: what each face shows and the zones named on it (`surface`, `band`, and a later stage's) |
| the trims and body | `materials`: `trim`, `inside` (and a later stage's zones) |
| the mapping | `mapping` |
| anything else | every other field of the numbers (a later stage's, `fragments` say) |

Materials stay references (`{game}`, `{asset, revision}`): a look copies no picture. The choices are held to the rules a
made wall's numbers are held to (the base look by `looks.check_look` or a look id, `sides`, the zones by
made_materials.problem, `mapping` by uv_mapping.check); a field of the numbers this editor does not know is kept as
data. A fixture of the record is kept in the tests (`tests/asset_fixtures/schema-1/looks/brick-low.json`).
Earlier schema 1 looks may carry `cap`. The record remains readable and its digest is unchanged.
The editor ignores that field when applying the look or matching walls to it.

**Giving a look** (`saved_looks.applied(generated, choices)`): the wall's LEFT fields its own, every other field the
look's (a field the wall had and the look has not is gone: the look sets the whole wall), the request's other fields
its own; the wall must be in the free form (`look-form`: the editor writes it anew once edited). What does not fit is
said and given as near as it can be, never refused: a face showing a side of another look the wall is too thin for
(the catalogue's side facts, as the picker's face cards) shows its own side, its zones kept (`look-face-thin`); zones of
a form this editor's rule does not read are left out (`look-zones`). The base look's donor is the caller's to set (the
page makes the wall again on it, as a look change does; the map maker sets `from` and `components`).

**Bundles** ([asset_bundles.py](../tools/viewer/asset_bundles.py)) carry each look as `looks/<id>/look.json`
with its size, SHA-256 and content digest. Picture materials travel once and game materials go by name.
Version 1 allows one saved look and version 2 allows several. Looks cannot travel alongside a prefab.
`GET /assets/bundles/look/<id>.json|.zip` exports one, as the
Assets side's Export and `mapmaker asset export <id> --type look` do. An import
([asset_exchange.py](../tools/viewer/asset_exchange.py)) judges it by its content with the materials it names pointed
where they end up here (the plan's `looks`: add, same, reuse, conflict with `keepAs` and `choices`), writes its
materials and looks together and points each zone at its resolved material. A prefab or
a project whose walls were given a look carries nothing of it: each wall holds its own copy, and its bundle carries the
materials those copies name.

**The routes** ([look_writes.py](../tools/viewer/look_writes.py); every write from the viewer's own page only, each
logged as an `asset` line with `assetKind: "look"`; the page keeps no rule of what a look keeps, it asks):

| Route | Answer |
| --- | --- |
| `GET /assets/looks.json?q=<words>` | `{version: 1, looks: [row], left: [field], folder, deleted}`: a row is the store's summary with `choices`, `base` (`{mesh, id, name, setting, catalogued, plain}`), `materials` (each zone's `{zone, game}` or `{zone, asset, revision, name, state: held\|missing}`), `keeps` (the words), `licence`, `credits`, `digest`, `drawn` (what its sample shows and is kept by: `asset_page.drawn_of` of its digest and the materials from pictures it names) and `favourite`; `left` the fields each wall keeps of its own |
| `GET /assets/looks/<id>.json` | the row with its `record` and `leaves`. `draft.json` and `applied.json` are routes of their own for a POST alone: a GET, a PUT or a DELETE of them names the look whose id is `draft` or `applied`, as a name Draft or Applied gives (KB-203) |
| `POST /assets/looks/draft.json {generated}` | what a look saved from this wall would keep: `{choices, base, materials, keeps, leaves, notes}`; nothing written. 400 `look-piece` for a piece that is no made wall, 422 `look-choices` for numbers the rule refuses |
| `POST /assets/looks.json {name, tags?, setting?, licence?, credits?, generated}` | 201 `{kind: "look", id, name, revision, digest, notes}`: a material from pictures the library lacks is a note `look-material-missing` (the look keeps the reference), never a refusal |
| `POST /assets/looks/applied.json {look, targets: [generated]}` | `{look: {id, revision, name, base, choices}, applied: [{generated, notes} \| {problem: {code, words}}]}`, one entry a target (at most 256) |
| `PUT /assets/looks/<id>.json {expectedRevision, changes}` | its next revision: `changes` of `name`, `tags`, `setting`, `licence`, `credits` only (its choices are saved from a wall); 409 `conflict` |
| `POST /assets/looks/<id>/duplicate {name?}` | 201: a copy, "<name> copy" |
| `POST /assets/looks/<id>/favourite {on}` | the favourites (`look/<id>`) |
| `DELETE /assets/looks/<id>.json?expectedRevision=<n>` | moved to the deleted assets; `GET /assets/deleted.json` lists it with `kind: "look"`, `POST /assets/restore {kind: "look", entry}` puts it back |

**The page.** A made wall's Wall section has **Save as look…** beside Plain: a small window (look_window.js, mock 8A)
with the name (offered from its first face's material and its base look), the setting (the picker's setting filter)
and what it keeps, a tick a line, and what it leaves, a dash a line, in the server's words; the line on its materials
(a material from pictures by reference, exported with it; the game's by name) and the server's warnings. The look
picker of a made wall (its Look row's Choose…, and a face's Choose… in face mode) shows the saved looks first under
**Yours** on its Looks side, with the chips All, Game and Mine as the Materials side has; a card's picture is the
look's sample (a wall three tiles long in its base look, given the look by the server, drawn in the Game look) kept by
the server under its content digest. A card sets the whole wall and the walls a look change takes with it
(made_looks_wiring.js lookTargets: a room's or a run's walls, or every wall picked), one undo step: the server gives each
wall's numbers, then each is made again on the base look's donor (setMadeLook, as any look change); the hint says what
did not fit. Each wall holds its own copy: renaming, changing or deleting the look changes none of them. The Open
window's Assets side has a **Looks** chip: a card a look (its sample, its base look, its materials and setting), with
Open (the window, read only, the look's sample from each face), Rename, Duplicate, Export, Delete and Restore, a star,
the count, and In this map (the made walls whose numbers, less `left`, are the look's choices).

**For agents** ([look_commands.py](../tools/mapmaking/look_commands.py); the skill's
[saved looks](../tools/mapmaking/skill/references/saved-looks.md)):

- `mapmaker asset list --type look` and `mapmaker asset show <id> --type look`: the look in words (`data.keeps`,
  `data.leaves`), `data.left`, `data.base` and each material it names (`data.materials`: one from pictures `held`,
  `older` or `missing` in the workspace).
- `mapmaker asset new look <id> --from <key> --piece added:<id>` (or `--prefab <prefab>`) keeps a made wall's look of
  a map's saved project; `--preview` writes nothing.
- A generator's `ctx.assets.look(<id>)` (model_assets.Assets.look: `{kind: "saved-look", id, revision, name, choices,
  mesh}`) stands for a wall look in `d.wall` and `p.wall`: the wall made in the look's base look, then given the look
  (`look_commands.given`); `sides=` and `materials=` beside it go over the look's; what does not fit is a warning of
  `mapmaker generate`.
- A change list's `{"op": "apply-look", "targets": [...], "look": "<id>"}` gives it to made walls, a wall whose base
  look changes taking the new base look's donor as its `from` and `components`.
- `mapmaker asset export <id> --type look` and `mapmaker asset import <bundle.zip>` pass it on.
- `mapmaker asset import <id> --editor --type look --proposal`, then on the user's yes `--proposal <reference> --apply`,
  offers it to the user's library: `GET /assets/looks/<id>/files.json` (its record, no files), `POST
  /assets/looks/<id>/offer {record, expectedRevision, require, proposal}` (no upload: the store's own checks, the
  revision and the drafts condition in its lock), `GET /assets/library.json`'s `looks` ({id, name, tags, revision,
  savedAt, state, digest, setting, materials: {id: [revisions]}}). The materials from pictures it names are not
  carried: one the user's library lacks is a warning naming the offer that brings it.

## What E0 still lacks

- **Resolver discrepancy fixtures.** Test cases capturing the known differences between the preview resolver and the
  builder (plan section 6, item 8): hide half-size 128 against the builder's 512, implicit ground Z 0 against about 4,
  copy rotations and classes the builder rejects, moved-door scaling and `BuildingFloor=-1`. They belong with E3,
  where the compiler replaces those paths.
- **Placement experiments for M1's static pieces** (plan section 10): specified in the plan, not yet run.
