### A fetched project gets a general editing path: inspect, change lists and review

- `mapmaker inspect <key>` ([project_edits.py](../../tools/mapmaking/project_edits.py),
  [project_view.py](../../tools/mapmaking/project_view.py)) lists what a map's working copy holds as things a change
  can name: `added:<id>` for the project's own records, `base:<actor>` for the base map's own (from its export in the
  workspace's cache), `group:<id>`, `building:<id>`, `zone:<id>`, `mission:<n>`; each with its kind, names, place, turn
  and tile, its box in the world where the export or its numbers give one, the group holding it and the outermost,
  its assembly, flags, state and size, and whether the project keeps, moves or deletes a base thing. It filters by
  kind, words, tiles (and a level) and a world box, gives a target's record whole, and says the project's id and the
  copy's revision and sha256. It writes nothing; without the map's export the base map's things are skipped and said.
- `mapmaker patch apply <key> <changes.json>` makes a change list on the working copy, whole or not at all. The list
  ([change_lists.py](../../tools/mapmaking/change_lists.py)) is versioned JSON tied to the project's id and the copy's
  sha256 (and revision), with an operation's name, the editor's snap setting and its changes; an unknown field or
  operation is refused with its place in the list. Its operations
  ([change_ops.py](../../tools/mapmaking/change_ops.py)): move, rotate, resize, delete, add, replace, flags, group,
  ungroup and pair-cover, on added and base pieces, groups and buildings, as the editor makes them: a copied
  assembly and a map's own assembly move, turn and go whole; a piece in a group moves only with its group; a deleted
  thing leaves its groups, pruned as the page prunes them; a cover block is not left standing for a piece the list
  takes away; a new piece is resolved and made by the generator's own sources and document helpers, its id from the
  operation and its name from the counter, both checked against the document. `was` on a change refuses a target
  found otherwise as a conflict; `ref` names what a change made for later ones. Snap off keeps every value (to 1/10,000
  unit, a turn to 1/1,000 of a native unit); fine and tile take a move or turn in the page's steps from where the thing
  stood and say each value changed; a spawn point moves by whole tiles and levels, and an amount that is not is
  refused with the reason. The candidate is held to the server's rules and to the editor's compiler (an error or a
  record left out that the list brings refuses it; skipped and said without the export or the game), saved on the
  workspace's server with the copy's revision and its `created`, read back and kept in a run (the copy's bytes before,
  the list, the candidate, the saved file's bytes, the whole diff). maps/<key>/edits/<operation>.json records it,
  pending before the save and done after: the same list again answers what it did and changes nothing, a list cut short
  is finished (its save made) or applied once (not made), and the name with other contents is a conflict. A list that
  changes nothing saves nothing and keeps no run.
- `mapmaker review <key>` compiles the baseline fetched from the user's editor (or any `diff` side) and the copy with
  the editor's compiler and says each error, warning and record left out as new with the change, there before, or gone,
  with the whole diff and the review's steps (pictures, quick build, the checks, the put preview); both compiles are
  kept in the copy's run. The put itself is unchanged.
- The skill: a page of its own, [editing-a-project.md](../../tools/mapmaking/skill/references/editing-a-project.md)
  (inspect, write, apply, review, return, with a worked change list), linked from
  [SKILL.md](../../tools/mapmaking/skill/SKILL.md)'s part on a map the user already has.
  [test_skill_texts.py](../../tools/mapmaking/tests/test_skill_texts.py) holds every change list a text shows (marked
  `changes`) to the command's own parser. [ARCHITECTURE.md](../../ARCHITECTURE.md) and
  [editor-contracts.md](../../research/editor-contracts.md) section 23 name the modules and the records written.

Checked: [test_project_edits.py](../../tools/mapmaking/tests/test_project_edits.py), through `mapmaker.main` on a
made-up depot fetched into a workspace ([edit_fixtures.py](../../tools/mapmaking/tests/edit_fixtures.py)) with a
stand-in server over the editor's own project store. Fence sections replaced by a gate standing where the first one
stood, the cover block that broke with them paired with the gate: the sections deleted as the editor deletes them, the
gate a copy of the library's with the list's id and the next serial, the off-grid crate (109.37, 2789.5) and its group,
the other records, `created`, the output names, view, picture, missions, zones, buildings and a field the editor does
not know byte for byte on the saved file; the run keeps both files' bytes. The same replacement without the block paired
is refused (`cover-left`) with nothing saved, and saved with `keepCover`. The skill's worked list is applied to the same
depot. Each operation saves a valid change with the unrelated parts as they were and refuses an invalid one (a piece of
a group moved alone, a building turned 45 degrees, a cover block sized or flagged, the block left alone, an unknown
piece, a zero size, a group of one, an ungroup of a piece, a block paired with a made wall). A retried operation answers
without a write, a reused name with other contents is a conflict, a relative move cut short after its save is finished
without a second move and one cut short before its save is applied once, a lost answer is read back, a copy saved since
the list is a conflict, missing, ambiguous and changed targets fail the whole list, a no-op saves nothing; snap off,
fine and the per-tile rule; the map's car moved and deleted whole. `inspect` leaves every file of the workspace as it
was. `review` tells a new warning and a new record left out from an old and a gone one. The snap steps are read from
the page's snap_steps.js and compared. The `mapmaking`, `repo` and `release` suites pass.

Agent use: `mapmaker --help` lists `inspect`, `patch apply` and `review`; `mapmaker patch apply --help` gives the
change list's form and every operation with its fields, made from the code's table (`change_lists.OPERATIONS`), so
the text can't drift from what the parser takes; the skill's page gives the steps and a worked list, which a test
applies. The answers carry `data.copy` (inspect), `data.diff`, `data.refs`, `data.run`, `data.retried` and the finding
codes (apply), and `data.new` (review).

Known gaps: lights, sounds, effects, made pieces, prefab placement, buildings, floor boxes, missions, landing zones
and spawns' own records are not operations yet (a spawn point moves, by the per-tile rule). The page's paste is not
used by this stage. A compile on the made-up depot gives the same refusal of its old export on both sides, so the
compiler's refusal of a change is shown by `review`'s test through a stand-in compile. The focused `patch` commands
save without the copy's `created`, so the workspace's copy takes the save's time as its creation (put sends the
editor's own back); they are left as they are here.
