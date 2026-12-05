### A mission level's own landing as a zone in the Landing zones view, and the evac following it

The EXALT missions plan's Part B2, the page's side (the compiler's came with
[2026-12-05-level-landings-as-zones.md](2026-12-05-level-landings-as-zones.md)):

- While the header shows a mission whose level brings a landing of its own (export 54's `streams[<level>].landings`,
  or an added kind's donor's `landings`), that landing is drawn as a landing zone in the objectives' violet with an M
  badge, where the level has it or where the project's zone naming the level puts it. It is picked in the Landing
  zones view and in the normal view with the Landing zones switch, and moved and turned by the same gizmo and keys as
  any zone. The first change writes one zone `{id, location, direction, kind, mission: <level>}`, at most one for
  each level; its panel says "<mission>'s own landing: the squad lands here on that mission; Long War's lines are not
  used on it", with no Used by ticks, no copy (Ctrl+C, Ctrl+D, Shift+drag and Mirror's copy say why) and no Land
  here; As the level has it (Delete) takes the zone away, the landing staying picked where the level has it. The
  map's own landings still show, their numbers counting the list's other zones.
- The evac's marker in the EXALT view follows the landing its mission uses as the Build moves it (the level's own
  landing where it brings one, else the map's landing the first zone marked Plain EW holds), redrawn as the zones
  change.

Where: [zones_wiring.js](../../tools/viewer/web/zones_wiring.js) (`levelZones`, the panel and controls);
[spawns.js](../../tools/viewer/web/spawns.js) `landingOwn`, `frameOf`, `frameMove`, `follow` and `landingUsed`, the
twins of [spawns.py](../../tools/viewer/spawns.py)'s `frame_of`, `landing_move`'s frame and `follow` and
[stream_edits.py](../../tools/editor/stream_edits.py)'s `landing_used`;
[spawns_wiring.js](../../tools/viewer/web/spawns_wiring.js) (the evac's place),
[edit_hub.js](../../tools/viewer/web/edit_hub.js) (the zone-edit run redraws the markers); the guide's Landing zones
section, [ARCHITECTURE.md](../../ARCHITECTURE.md) and [UI-GUIDELINES.md](../../UI-GUIDELINES.md).

Checked: [clear_map_test.mjs](../../tools/viewer/tests/clear_map_test.mjs) (a landing's frame moved and turned, a
thing following it, its own zone moving nothing, a frameless landing, the landing an evac follows); the node, viewer
and repo suites; headless browser checks on a test server: `exalt`'s level landing part
([browser_exalt.py](../../tools/viewer/tests/browser_exalt.py), on the Police Station's data recovery: the badge
clicked in the normal view, the panel, a copy refused, the arrow's drag writing one zone and moving the evac, a turn,
As the level has it, undo), `clear-map`, `mirror-tiles`, `step-views`, `same-controls` and `api-names`.
