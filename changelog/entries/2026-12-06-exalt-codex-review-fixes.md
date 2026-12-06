### The EXALT branch's Codex review: saved stream records kept on reopen, walk-in pairs kept, the place banner follows the click

A Codex review of the `exalt-missions` branch (gpt-6.2-astra, extra high effort) gave 23 findings. Each was checked
against the code. The ones fixed:

- **Saved records reopen** (findings 1 and 2). An added array or reinforcement point, and a values-only edit of a level
  object (a hold area's turns, an array's number), were dropped by the page's check of a saved project, though the
  Build used them. `validAdded` takes kinds `radar` and `dropIn` from a stream, `validOverride` a stream object's values
  alone ([project.js](../../tools/viewer/web/project.js)).
- **A mission taken off the list** (6). Its donor edits are now left out with a note, not an error that stopped the
  Build, and used again when the mission comes back (`stream-donor`:
  [compiler.py](../../tools/editor/compiler.py), [stream_edits.py](../../tools/editor/stream_edits.py)).
- **Police Station's second stage** (3). F-341 and EXP-128 now give the cause: the level's own script, which starts
  the stage only on a capture before the first stage's turn-4 wave. The EXALT list's tip on that stage says so
  ([missions.js](../../tools/viewer/web/missions.js) `EARLY_CAPTURE`).
- **Event groups served first** (17). A stage's points go first to the wave groups that send an event when they spawn,
  since a group given no point sends nothing (Police Station's last wave ends with AllWavesSpawned from its third
  group): [wave_lists.py](../../tools/bake/wave_lists.py) `events`, `share`, and
  [stream_copy.py](../../tools/bake/stream_copy.py).
- **Walk-in pairs** (4, 5). A kept stage keeps its points in the level's own order, since the game pairs a group's
  origins with its points by index. A deleted point that is also a walk-in origin stays in the copy for that, with a
  note (`mission-origin-kept`).
- **What counts as placed** (8). A donor part with only a value set is not placed, as the compiler counts it, so the list
  and the drawing no longer call it placed while the Build hides it
  ([stream_records.js](../../tools/viewer/web/stream_records.js) `entryPlaces`).
- **Height of an added mission's parts** (9). A donor's operative start, array or point that is not yet placed is
  measured against its donor's floor, which is not this map's: 48 over the floor clicked (an array on it), and onto
  this map's tile centres ([spawns_view.js](../../tools/viewer/web/spawns_view.js) `donorTemplate`).
- **Keys on one EXALT point** (11). `[` and `]` say a mission's object isn't turned, and no longer turn a base point of
  the same name. Shift+drag copies a reinforcement point as Ctrl+D does.
- **The place banner** (12, 13). It names the mode the next click takes: a piece before a zone or a spawn point. A piece
  placed from Add stops a spawn point's or a zone's mode. Box select's line comes before a spawn mode's banner, notice
  or none. Switching the header's mission stops a place mode of a level no longer shown. A landing zone click that
  misses the ground takes the banner away.
- **Unit counts** (15). A stage whose lists are written anew shows at most a unit per point. An array's distance note
  measures to its set's points as the project leaves them.
- **The read-back** (16). The copy's wave lists are compared as raw references too, so a list left empty holds nothing.
- **A stand-in that fixed what it tested** (20). The Build test of a waves-only edit no longer routes the lane itself.
- **Small ones** (21 to 23). A kept stage with no point of its own says "none", not "needs 1". The stage words take an
  event named `constructor` (`Object.hasOwn`), with a case in the shared JSON file. The evidence index's line endings
  are all CRLF again.

Left as they are:
- 10: by design. A hold area moves with its group by whole tiles; its size follows the Snap setting.
- 13: the undo part. A stage's place mode stays on after an undo, and the banner says so truly.
- 7, 18, 19: reach only a project edited by hand or an incomplete export.
- 14: in [KNOWN-BUGS.md](../../KNOWN-BUGS.md) as KB-59. The hold area's tile overlay counts the map's own floor
  tiles, not added ones.

Checked:
- each fix with a test that fails without it (the bake suite's WaveLists and the read-back on Police Station's level,
  the editor suite's kept stages and origins, stream_records_test, spawns_view_test, missions_test, exalt_list_test);
- the node, editor, viewer and repo suites;
- the browser checks exalt, step-pick, step-views, carried-copy, same-controls and car-parts on a test server.
