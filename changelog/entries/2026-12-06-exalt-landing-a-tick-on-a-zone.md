### An EXALT mission's landing is a tick on a landing zone

The Skyranger place plan's E1 to E6 (decided D7: a tick, not a zone of its own). A data recovery or covert extraction,
kept or added, lands at one of the project's landing zones: the zone's panel has a tick "<mission> lands here" beside
Long War and Plain EW, for each such mission the project serves. Before, its landing was a second, unnumbered zone,
most often on the same spot as the map's landing 1.

- **The model** (schema 18): a zone's `mission` is a list of the mission levels ticked on it, on a zone of kind normal
  or inside, beside its other marks; a level is ticked on one zone at most. A zone saved before (`mission` one level's
  name) reads as a zone with that tick alone, no line and no Plain EW mark, so it builds as it did
  ([spawns.py](../../tools/viewer/spawns.py) `valid_zone`, `ticked`, `zone_levels`, `mission_only`;
  [project.js](../../tools/viewer/web/project.js) `validLandingZone`, `tidyLandingZone`, `zoneLevels`; the shared
  [zone_cases.json](../../tools/viewer/tests/zone_cases.json)).
- **The compiler**: every zone is a zone of the map's (its line, its Plain EW slot), and its ticks move each level's
  landing in the level's copy as the zone of its own did ([mission_edits.py](../../tools/editor/mission_edits.py)
  `landing_zones`, [stream_edits.py](../../tools/editor/stream_edits.py) `mission_zones`). A level ticked twice lands at
  the first zone (`landing-mission`). The minimum's error now says that no landing zone is ticked for the mission.
- **The Landing zones view** ([zones_wiring.js](../../tools/viewer/web/zones_wiring.js)): every zone is drawn by its
  number, with a small violet M beside it where missions land; ticking a mission on a zone takes it from the zone that
  had it; a copy of a zone carries no tick. A kept mission's level landing that no zone ticks is still drawn where its
  level has it, and its first move makes a zone of its own ticked for it.
- **The EXALT view's list** ([exalt_list.js](../../tools/viewer/web/exalt_list.js),
  [exalt_wiring.js](../../tools/viewer/web/exalt_wiring.js)): an added mission's Landing row reads "no zone ticked"
  and is short until a zone is ticked, then names the zone, which a click picks. Its Place ticks the zone of the map's
  landing 1 (else the first normal or inside zone; with none, makes a zone of its own) and opens the Landing zones
  view. The Missions window's chip counts it the same way ([clear_map.js](../../tools/viewer/web/clear_map.js)).
- The contract ([editor-contracts.md](../../research/editor-contracts.md)) and [UI-GUIDELINES.md](../../UI-GUIDELINES.md)
  say the new form.

Checked: the viewer, editor and node suites' zone, stream edit, project and EXALT list tests (a tick on the zone of
the map's landing 1 builds the same level moves as a zone of its own on that spot; an old zone reads as before; a level
ticked twice); the browser checks exalt (the level landing moved into a zone of its own, the tick moved to zone 1 and
back, the zone deleted; Place ticking Bar's landing 1 for an added covert extraction), clear-map, spawns and
same-controls on a test server. Nothing new in the game: EXP-127 played both donors' landings on a map's landing 1.
