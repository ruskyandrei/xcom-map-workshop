# The depot's gate: a worked example of changing a project the user has

The freight yard ([../freight-yard](../freight-yard/README.md)) makes a new map. This example changes one the user
already has: a project they made and saved in their editor, which this workspace never generated, holding edits of
their own that the change must keep. It follows the skill's `references/editing-a-project.md` and
`references/published-projects.md`: fetch, inspect, a change list, review, the put's preview, and the put on the
user's word; then what to do when the user saves again during the review (a conflict), and when a put is cut short
(a recovery). The change list is [changes.json](changes.json).

Every command below, but `prepare` and the pictures, builds and checks of step 4 (they need the game and a browser),
is run as written, in this order, by the map maker's own tests, against an editor holding such a project; what each
answer says here is what it said there. The ids, hashes, names and places are this project's: yours come from
`projects`, `inspect` and each answer. `<url>` is the user's editor's address (`--editor` alone names the one they
keep open): name the same editor in every step, since another address may be another editor. `<map>` is the project's
base map.

## The project and the request

The user's project "Depot" stands on a game map whose own fence runs along row 10, three breakable sections on tiles
2, 3 and 4 (`XComDestructibleActor_70`, `_71`, `_72`, in that order). Behind the middle and last sections a low cover
block of the project (`CoverBlock_copy3`) stands for them: it is grouped with them to break together, so it goes when
they break. The project also holds a made brick wall, a shed (a building of its own), a landing zone and two crates
in a group. The user then edited it in the editor, with Snap off: they moved one crate off the grid (to x = 109.37),
added a Terror mission beside the map's Abduction, and set the map picture. Their editor keeps it at revision 3.

The request:

> Use this installation to open my depot. Make the middle of the fence a gate, with a lamp on each side of it.
> Leave my crate, my missions and the picture as they are, and show me the changes before you save anything.

What it asks for, read against the project: the gate replaces `XComDestructibleActor_71` and stands where it stood;
the cover block that broke with the middle and last sections breaks with the gate and the last section; two lamps,
one on each side of the gate, inside the yard. Nothing else changes. Where a request could name two things (which
fence, which stretch of it), choose by what inspect shows and say what you chose, or ask.

## The commands, in order

Run each from the workspace folder (`.\mapmaker.cmd` there on Windows). The commands that talk to the user's editor
(`projects`, `fetch`, `put`, `recover`) only read unless given `--apply`, and `--apply` is given only after the user
has said yes to what the preview showed.

### 1. Find the project and fetch it (seconds)

- `mapmaker projects --editor <url>`: every project of the editor by its id, exact name, base map and revision, and
  the key of a map of this workspace tied to it. Here one: `6f2b8c1e-4d7a-4e3b-9c5f-2a1d8e7b6c40 'Depot' on <map>,
  revision 3`. Nothing is written. Two projects of one name are told apart here, by id.
- `mapmaker fetch <id> --editor <url> --key depot`: the project, by its id, into `maps/depot`: the baseline (the
  editor's save as it is, revision 3, with its picture) and the working copy that changes are made on. Its answer:
  "Fetched 'Depot', revision 3, as maps/depot: a baseline and a working copy in the workspace." From now on the map
  is fetched again by its key, `--from-key depot`, which takes the project's id and the editor it came from.
- `mapmaker prepare <map>`, when the base map is not prepared in this workspace: inspect lists and targets the map's
  own pieces from its export.

### 2. Find the targets (seconds)

- `mapmaker inspect depot --text fence`: the three sections with their targets, places and tiles, the middle and last
  ones in the cover block's group, and the map's own gate further up (`base:XComDestructibleActor_80`, a FenceGate):

  ```
  [thing] base:XComDestructibleActor_70 piece FenceSection at (-864, 3360, -32) tile 2.5,10.5 level 0
  [thing] base:XComDestructibleActor_71 piece FenceSection at (-768, 3360, -32) tile 3.5,10.5 level 0 in group:c0000000-0000-4000-8000-000000000002
  [thing] base:XComDestructibleActor_72 piece FenceSection at (-672, 3360, -32) tile 4.5,10.5 level 0 in group:c0000000-0000-4000-8000-000000000002
  [thing] base:XComDestructibleActor_80 piece FenceGate at (96, 4800, -32) tile 12.5,25.5 level 0
  ```

  Its last line gives the copy's revision and sha256, which the change list is written against (also `data.copy`
  with `--json`).
- `mapmaker inspect depot --kind cover`: the cover block, `added:00000000-0000-4000-8000-000000000003`, in the same
  group as the two sections.
- `mapmaker inspect depot --target base:XComDestructibleActor_71`: the middle section whole, with its record.
- `mapmaker sources resolve depot FenceGate`: what the name gives a new piece: the map's own gate, one part, 96 by 12
  by 120 about its pivot. A gate the width of a section, so it takes the section's place.

### 3. The change list (seconds)

[changes.json](changes.json), written into the workspace with the project's id (`project`) and the copy's sha256 and
revision (`copy`) that inspect gave; `operation` names it once and for all; Snap is off, so every value stays as
given:

<!-- changes -->
```json
{"format": "mapmaker-changes", "version": 1,
 "project": "6f2b8c1e-4d7a-4e3b-9c5f-2a1d8e7b6c40",
 "copy": {"sha256": "9c1d0f7a3be24e58a61f0d2c7b8e93a4d5f6071829a3b4c5d6e7f80912a3b4c5", "revision": 3},
 "operation": "fence-gate",
 "snap": "off",
 "note": "the middle section of the fence becomes a gate; the cover block behind the fence breaks with the gate and the section left beside it; a lamp on each side of the gate",
 "changes": [
   {"op": "replace", "targets": ["base:XComDestructibleActor_71"],
    "with": [{"ref": "gate", "piece": "FenceGate", "as": "base:XComDestructibleActor_71"}]},
   {"op": "pair-cover", "block": "added:00000000-0000-4000-8000-000000000003",
    "pieces": ["ref:gate", "base:XComDestructibleActor_72"]},
   {"op": "light", "ref": "lamp-1", "at": [-864, 3312, 192], "color": [255, 214, 170], "brightness": 1.5, "radius": 512},
   {"op": "light", "ref": "lamp-2", "at": [-672, 3312, 192], "color": [255, 214, 170], "brightness": 1.5, "radius": 512}]}
```

- `replace` deletes the section as the editor deletes it and adds the gate `as` the section: at its place and turn.
  The section leaves the cover block's group.
- `pair-cover` makes the block, the gate (`ref:gate`, what the first change made) and the last section one group
  that breaks together. Without it the list stops (`cover-left`): a cover block is never left standing for a piece
  the list takes away.
- The two `light` changes make lamps from the editor's recipe, a tile to each side of the gate, half a tile inside
  the yard and 224 above its ground (z = -32 + 224), in a warm colour.

`mapmaker patch apply depot changes.json` makes the list on the working copy, whole or not at all, and saves it in
the workspace as the copy's revision 4 (the workspace's revision, not the editor's): "Operation fence-gate saved in the
working copy as revision 4: added 3 added; overrides 1 deleted; groups 1 added, 1 removed; nextSerial 1 changed." Each
change says what it did (the section deleted and replaced by the gate, the old group ended, the new one made, each
lamp), and one warning says the last section is the map's own, checked when the project compiles. Nothing reached the
user's editor. Given again, the same list answers what it did and changes nothing.

### 4. Review (seconds here; the builds take minutes)

- `mapmaker review depot`: the editor's compiler on the baseline and on the copy. Here: 0 new errors or warnings.
  What it lists as there before is the user's project's own: report it, don't change it.
- Look and build, as for any change: `mapmaker shots top depot`, then `mapmaker build depot --quick`,
  `mapmaker check build depot`, `mapmaker check cover depot` (the gate and the block are cover) and
  `mapmaker check play depot`. The light is judged on the baked build, `mapmaker build depot`.
- `mapmaker diff depot@baseline depot`: the whole difference between the user's save and the copy. It must hold the
  asked changes and the links they need, and nothing else:

  ```
  diff: ok (depot@baseline -> depot (working copy))
  added 3 added; overrides 1 deleted; groups 1 added, 1 removed; nextSerial 1 changed (the server's own: revision 3 -> 4, savedAt 2026-12-14T12:07:01Z -> 2026-12-14T12:07:02Z)
  Notes (8):
    [added] added light PointLight_copy6 at (-864, 3312, 192) @ TheWorld.PersistentLevel.PointLight_copy6
    [added] added light PointLight_copy7 at (-672, 3312, 192) @ TheWorld.PersistentLevel.PointLight_copy7
    [added] added piece XComDestructibleActor_80_copy5 at (-768, 3360, -32) (from <map> XComDestructibleActor_80) @ TheWorld.PersistentLevel.XComDestructibleActor_80_copy5
    [overrides] the map's own piece XComDestructibleActor_71 deleted @ <map>|base|TheWorld.PersistentLevel.XComDestructibleActor_71
    [groups] group c0000000 removed (it held XComDestructibleActor_71, XComDestructibleActor_72, CoverBlock_copy3) @ c0000000-0000-4000-8000-000000000002
    [groups] group 32ac111f added, breaks together: CoverBlock_copy3, XComDestructibleActor_80_copy5, XComDestructibleActor_72 @ 32ac111f-d746-5187-b4e7-218e4f9b9147
    [nextSerial] nextSerial 4 -> 7 @ nextSerial
    [server-keys] written by the server alone, not a difference: revision 3 -> 4, savedAt 2026-12-14T12:07:01Z -> 2026-12-14T12:07:02Z
  ```

  The two lamps and the gate (a copy of the map's gate, named from the project's counter); the section's deletion;
  the cover block's group ended and made again with the gate; the counter. Neither crate, nor the missions, the
  picture, the shed, the wall or the landing zone: they are as the user saved them.
- `mapmaker put depot --editor <url>`: what would be sent, read against the editor as it is now. Nothing is written:

  ```
  put: ok (depot (6f2b8c1e-4d7a-4e3b-9c5f-2a1d8e7b6c40)), revision 3
  Would update the project in the editor at <url>: added 3 added; overrides 1 deleted; groups 1 added, 1 removed; nextSerial 1 changed (the server's own: revision 3 -> None, savedAt 2026-12-14T12:07:01Z -> None). Nothing was written.
  Notes (10):
    [id] project 6f2b8c1e-4d7a-4e3b-9c5f-2a1d8e7b6c40, 'Depot', on the editor's revision 3
    [picture] the editor's picture kept (7fb5b4b45f2d)
    [added] added light PointLight_copy6 at (-864, 3312, 192) @ TheWorld.PersistentLevel.PointLight_copy6
    [added] added light PointLight_copy7 at (-672, 3312, 192) @ TheWorld.PersistentLevel.PointLight_copy7
    [added] added piece XComDestructibleActor_80_copy5 at (-768, 3360, -32) (from <map> XComDestructibleActor_80) @ TheWorld.PersistentLevel.XComDestructibleActor_80_copy5
    [overrides] the map's own piece XComDestructibleActor_71 deleted @ <map>|base|TheWorld.PersistentLevel.XComDestructibleActor_71
    [groups] group c0000000 removed (it held XComDestructibleActor_71, XComDestructibleActor_72, CoverBlock_copy3) @ c0000000-0000-4000-8000-000000000002
    [groups] group 32ac111f added, breaks together: CoverBlock_copy3, XComDestructibleActor_80_copy5, XComDestructibleActor_72 @ 32ac111f-d746-5187-b4e7-218e4f9b9147
    [nextSerial] nextSerial 4 -> 7 @ nextSerial
    [server-keys] written by the server alone, not a difference: revision 3 -> None, savedAt 2026-12-14T12:07:01Z -> None
  Next: mapmaker put depot --editor <url> --apply
  ```

  The editor's picture is kept (a put sends the copy's only with `--picture`, which this change has no reason for),
  and so are its id, creation time and map name. This, the diff and the review's word are what the user is shown
  before anything is saved (the report below), with the question whether to save it.

### 5. The user saves again during the review: the put stops

While the change was being reviewed, the user moved the other crate in the editor and saved (revision 4); then they
said yes to the preview they had seen.

- `mapmaker put depot --editor <url> --apply` ends with 3, a conflict, and writes nothing: "the editor's project
  changed since the baseline (revision 3 -> 4): added 1 moved ... Nothing was written." It names the user's edit
  (`XComLevelActor_7_copy2 moved by (+12.5, +11.75, +0)`) and keeps the editor's project as it is now in a run. Never
  force it: the user's save is theirs.
- `mapmaker fetch --from-key depot --editor <url>`, as its next step says. It ends with 3 too, and that is what it
  should do here: the baseline is now revision 4, and the working copy, which holds the change, is kept ("The baseline
  is now revision 4; the working copy holds changes made here on revision 3 and is kept").
- `mapmaker patch carry-edits depot`: the user's edits since revision 3 made again on the working copy, matched by
  id ("XComLevelActor_7_copy2: location (as by hand; matched by id)"); the copy now derives from revision 4. An edit
  the copy has otherwise would be left and said, for you to settle.
- `mapmaker review depot` and `mapmaker diff depot@baseline depot` again: the same seven changes, now against
  revision 4, and nothing else (the user's crate move is in both sides).
- `mapmaker put depot --editor <url>` again: the preview on the editor's revision 4. The candidate changed, so the
  user's yes to the first preview does not cover it: show this one and ask again.

### 6. The put cut short: recover it

The user said yes to the second preview.

- `mapmaker put depot --editor <url> --apply`: the editor saved revision 5, but its answer never came back, and the
  read that follows a lost answer failed too (the editor was closed as it saved). The put ends with 4, its outcome
  unknown: "may or may not have been made ... nothing is sent again until the editor is read", and keeps the transfer.
  A put given again meanwhile stops (`pending`); never send it again.
- `mapmaker recover depot --editor <url>`, once the editor answers again: it reads the editor and finds the project
  exactly as the put was to leave it, at revision 5: "Would take the editor's project as the baseline: nothing is
  sent. Nothing was written."
- `mapmaker recover depot --editor <url> --apply`: revision 5 becomes the baseline and the working copy. Nothing is
  sent: the editor got the change once, from the put. Had the editor held revision 4 still, recover would have sent
  the save once, on that revision; had the user saved again, it would stop with the difference, as the put did.

The editor now holds, at revision 5, what the user had at revision 4 (both crates where they put them, both missions,
their picture, byte for byte) and the gate, the block's new group and the two lamps.

## The report

To the user, before the put (what "show me the changes first" asks for): the project and its revision (Depot,
revision 3 in the editor); what would change, in words: the middle fence section replaced by a gate standing where
it stood, the cover block behind the fence now breaking with the gate and the last section, two lamps at the gate;
what stays: the moved crate, both missions, the picture, everything else; the review's word (no new error or warning
in the compile; the checks of the quick build, and what they found); the diff above; and the question whether to save
it to their editor.

After the put: saved as revision 5 (and, here, that a save of theirs came between and was kept, and that the put's
answer was lost and recover found it made); reload the project in the editor (after saving any work in its tab) to
see it; the map changed, so it needs a Build before it is played, which is theirs to start. Not checked: anything in
the game.

## In the game: what to look at

The short list the report ends with, for the user's look after their Build:

1. The gate stands where the middle section stood, in line with the sections beside it.
2. Whether a soldier can walk through the gate: a gate that stays shut is a finding to report.
3. The cover block behind the fence still gives low cover there, and goes when the gate or the last section breaks.
4. The two lamps are lit, one on each side of the gate.
5. The moved crate, both missions and the map picture are as the user left them.
