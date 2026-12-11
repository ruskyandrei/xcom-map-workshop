### The Patches view's last fixes: rule 1's cost said, a low block's cover counted at its foot, and six smaller ones

The last pass of the patch levels plan, from what the guide's writing and the closing game run (EXP-137) found.

- **Rule 1's cost said out loud** (F-376). A change cut whole with a part or area the project deletes (rules 1 and 2)
  no longer runs for the other parts it names that the project keeps either: played on the Bar, with one dumpster's
  block deleted the other block stayed after its dumpster was destroyed, the soldier beside it kept high cover and
  the tile could not be entered. The rule stays as built, and now it is said:
  - the page ([patch_rules.js](../../tools/viewer/web/patch_rules.js) `needs` gives each need its `kept` parts,
    `keptWords`; [patches_wiring.js](../../tools/viewer/web/patches_wiring.js)): the cut change's panel line gains
    "It also names XComLevelActor_1, which the project keeps: it stays when one dumpster piece in each of 2 rework
    areas is destroyed." (the clause from the change's off words, `named`; "the change no longer runs for it either"
    where its words key has none), its row in the list takes the warning triangle with that sentence as its tip, the
    level's panel line says "..., which the project deletes, so it no longer runs for the kept XComLevelActor_1
    either.", and the hint after a Delete ends "· the change that acts on it goes off too, and no longer runs for
    XComLevelActor_1" (an area's: "that chooses by it");
  - the compiler ([patch_edits.py](../../tools/editor/patch_edits.py) `needs`, `kept_words`): beside the note
    `patch-needs`, a warning `patch-needs-kept` where the cut change's `names` hold parts of the level the project
    keeps (none it or the compiler takes out of the level's copy): "patch_bar's change ... (AddDestructibleActorEvent),
    cut whole with XComLevelActor_3, which the project deletes, no longer runs for XComLevelActor_1 either, which
    the project keeps: in the game XComLevelActor_1 stays when the piece the change ties it to is destroyed. Delete
    XComLevelActor_1 too, or reset XComLevelActor_3 to bring the change back"; none where every part it names is
    deleted, or it names none but the deleted one;
  - the contract ([section 22](../../research/editor-contracts.md)) and the guide's *A change goes off with what it
    needs* (`#patches-off`, with the switches' legend 5) say it.
- **A low cover block's cover counted at its foot** (F-377; [patch_rules.js](../../tools/viewer/web/patch_rules.js)
  `partAdds`, `lowBlock`, `footStorey`). Played on the Police Station: `patch_policestation`'s low block over the
  flipped sedan, deleted, left the soldiers beside the sedan with their low cover and its tiles still closed, where the
  view had said it adds cover on 4 of its 8 tiles. A low block, 96 tall, always reaches into the storey over its foot;
  its columns now count only where the map leaves the tile at its foot open, so that block reads "Inside the sedan flip
  body: it adds nothing the sedan flip body does not give." A block is low by its name (HalfCover), else by its height
  (under two storeys: Cover2x4, CoverSmallCar); a high block is read as before. `open` and `total` count the same
  columns. The Bar's blocks read as before (every patch level of the scratch cache's eight maps compared: only that
  block changed).
- **No Mission script chip on a patch part** ([selection.js](../../tools/viewer/web/selection.js)): a part of a Long
  War patch level that its own level's script names (the Bar's dumpster blocks) no longer carries the chip about the
  map's mission script; its Long War patch section says which change names it.
- **What a rework area holds, counted by kind** (`kindsWords`): "It holds 6 parts of the level: 6 hidden cover
  blocks." (or "4 hidden cover blocks and 2 hidden ladders"), where it said "hidden cover block".
- **A change's sentence with a part or area of it deleted.** The words fell back because the page gave the choosers
  only the areas the project keeps, so a chooser in a deleted area read as one in a volume the export lacks. A deleted
  area's box is now given as Long War made it (`chooserAreas`) and a deleted part named by its kind (`namesOf` reads
  `piecesGone`, which also put the deleted block's name in the change's panel), so the change, off with it, still
  says what it did: "When one dumpster piece in each of 2 rework areas is destroyed, its hidden cover block goes with
  it".
- **Save as prefab and Mirror dimmed on a patch part** (patches_wiring.js `refusedButtons`, `partAlone`;
  [style.css](../../tools/viewer/web/style.css) `.actions button.dim`, `.row button.dim`): on a part picked alone, in
  the view or out of it, the piece panel's Save as prefab and its Place fold's Mirror X, Y and Z are dimmed as Size is,
  their tips the refusals' sentences, and a click says it in the hint ([prefab_place.js](../../tools/viewer/web/prefab_place.js)
  now refuses a part picked out of the view in the same words); Alt+X, Y, Z and the copy keys keep their hints.
  [UI-GUIDELINES.md](../../UI-GUIDELINES.md) names the pattern.
- **"sets its turn to none"** (patch_rules.js `moveWords`): Set Actor Location sets its target's turn to its
  RotationValue, 0, 0, 0 where the op saves none. A target moved under the map, out of play (all of
  `patch_hide_randomized_objects`' moves), now says nothing of its turn; one moved in play says "and turns it square
  to the map (rotation 0, 0, 0)".
- **The guide's "Clear map's Long War's patch levels part"** (`#patches-off`) reads "the part Long War's patch levels
  of Clear map"; its *It is not copied* bullet (`#patches-parts`) names the dimmed buttons, and the area picture's
  legend 6 says what an area holds is counted by kind.
- The contract's section 22, [ARCHITECTURE.md](../../ARCHITECTURE.md) (the new names) and the browser check
  ([browser_patches.py](../../tools/viewer/tests/browser_patches.py)) follow.
- The guide's pictures [patches-block](../../tools/release/guide/shots/patches-block.webp) (no Mission script chip,
  Save as prefab and Mirror dimmed), [patches-area](../../tools/release/guide/shots/patches-area.webp) (the kinds
  counted) and [patches-switches](../../tools/release/guide/shots/patches-switches.webp) (the cut change's triangle,
  the level's line) retaken by take_shots.py in a full run; patches-list and patches-change show nothing that changed.

**Checked:** [patch_rules_test.mjs](../../tools/viewer/tests/patch_rules_test.mjs) (the kept parts and their
sentences, the counted kinds, the sentence with an area or a part deleted, the moves' turns, the low block over a
sedan-like piece inside and partly, a high one as before); [test_compiler_patches.py](../../tools/editor/tests/test_compiler_patches.py)
(the warning with a kept part, none with every part deleted, none with only the deleted one named, one for an area
deleted, none for a block the compiler takes out itself); the browser checks `patches` (grown: the triangle, the
panels' and the hint's words, the chip, the dimmed buttons and their clicks, the area's kinds, the area-deleted
sentence, the whole script's moves, the Police Station's low block), `same-controls` and `step-views` on a test
server; the `node`, `editor`, `repo` and `viewer` suites.

**Known gaps:** the low block's chip still says "Cover" where its mesh's name doesn't say low (the count reads its
height); the hint after deleting a rework area that also leaves a kept block in no area runs long on one line.
