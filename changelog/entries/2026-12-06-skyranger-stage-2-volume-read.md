### The landing intro's flight lands at the zone Long War lands the squad at, told by the evac volume Long War spawns

The Skyranger place plan's stage 2, built again on another read after EXP-130 found the squad's pawns already in the
dropship's cabin when the intro starts (F-350). Long War's LZ mutator destroys the map's dropship volume and spawns a
new one where the line it picked lays it out, and XCOM's own Kismet action Get Extraction Volume finds the first volume
with `IsDropShip` at run time: read at the intro's event it gives the zone the squad landed at
([EXP-131](../../research/experiments/EXP-131-intro-volume-read.md), F-356). The intro's own group number does not:
it is the map's play count's, not Long War's line, so the game never flew the intro to the zone Long War picked.

- **Which zones:** every zone Long War lands at by a line with an evac: on Long War's list, kind normal, inside or
  alternate ([spawns.py](../../tools/viewer/spawns.py) `lands_by_line`, the twin `landsByLine` in
  [spawns.js](../../tools/viewer/web/spawns.js), the cases in
  [skyranger_cases.json](../../tools/viewer/tests/skyranger_cases.json)). Zone 1's entry lands at the Skyranger place,
  on a map whose intro picks a place by the group (in a campaign the group follows the play count); another zone's
  at its flight place behind it, the game's own layout (`zone_flight_place`), with its own `flight`. No chain for a
  project with no zones of its own. A mission's own landing (Long War picks no line for the EXALT kinds), a no-evac
  or default zone, Hold the Line and plain EW fall through to the case, as stage 1 has it; the `landing-exalt-intro`
  note stays.
- **The read** ([intro_chain.py](../../tools/bake/intro_chain.py), new): in front of the variant's case, Get Extraction
  Volume (XComGame's, imported) into an object variable, Get Location and Rotation of it, Get Vector Components, six
  Compare Floats a zone against a box round where that zone's line puts the volume (`volume_box`: half a tile across,
  a quarter of a unit up and down), a hit to clones of the case's Set Location and remote event at the zone's place
  and flight, the last miss to the case. Kept on the map, the ship that landed behind a zone is put at the Skyranger
  place at the intro's end, written only where an entry lands elsewhere than the place. Read back by
  [kismet_links.py](../../tools/upk/kismet_links.py) (`intro_chains`, `intro_anchors` with the new head); map packs
  give each map its chain ([intro_copy.py](../../tools/bake/intro_copy.py) `pack_copy`,
  [manager.py](../../tools/viewer/manager.py)).
- **Plain EW:** every landing's own volume stays until the intro's end and which comes first varies by map, so the
  Build writes each zone's Long War line half a unit higher (`LINE_LIFT`, [build.py](../../tools/editor/build.py)
  `config_lines`): a volume plain EW plays (moved with its zone, or the map's own 1.12 lower) is in no box. A zone
  whose box would still hold one is left out with a note, `zone-flight-plain-ew`
  ([skyranger_edits.py](../../tools/editor/skyranger_edits.py) `chain`, `plain_volumes`).
- **The compiler** ([skyranger_edits.py](../../tools/editor/skyranger_edits.py)): the Skyranger lane's `chain` (each
  entry's zone, box, place, flight) and `end`, in the compile report too; a flight place meeting pieces is a note,
  `zone-flight-blocked`. A zone's `flight` is a key of the zone ([zone_cases.json](../../tools/viewer/tests/zone_cases.json),
  the compiler's `tidy_zone` in [mission_edits.py](../../tools/editor/mission_edits.py)).
- **The landing zone panel:** a Flight drop-down (the Skyranger's first) on a zone that gets an entry, its notes, and
  the ship's place behind the picked zone drawn faintly with its path in
  ([skyranger_wiring.js](../../tools/viewer/web/skyranger_wiring.js) `zoneFlightOf`, `zoneFlightPanel`;
  [zones_wiring.js](../../tools/viewer/web/zones_wiring.js); [index.html](../../tools/viewer/web/index.html)).
- The guide's Skyranger part says where the intro lands (`zone-flight`,
  [guide.html](../../tools/release/guide/guide.html)); [ARCHITECTURE.md](../../ARCHITECTURE.md) (the intro copy's
  row), [UI-GUIDELINES.md](../../UI-GUIDELINES.md), [editor-contracts.md](../../research/editor-contracts.md) (the
  zone's `flight`, the line's lift, the lane's `chain` and `end`), the findings register (F-356; F-97 and F-350
  pointed to it).
- Also: [viewer_api_names.json](../../tools/viewer/tests/viewer_api_names.json) lists `viewer.zoneMarks`, which the
  zone mission mark added without it.

Checked: EXP-131's hidden runs on the LWR v3 lab copy: runs a and b, the read written by hand (zone 2's volume read,
the flight landed behind it); run c, the atrium mall project built in full (the lifted line, the chain, the kept ship
put at the Skyranger place at the intro's end); run d, the same intro copy without the end (the ship stayed at zone
2's flight place). The editor, viewer, upk, node, repo and full bake suites; browser checks skyranger, exalt,
api-names, spawns, clear-map and effects on a test server. Not played on plain EW, nor a map pack's chains.
