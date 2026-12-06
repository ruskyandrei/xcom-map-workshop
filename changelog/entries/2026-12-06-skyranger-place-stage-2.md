### The landing intro's flight lands at the zone the squad lands at

The Skyranger place plan's stage 2 (F1 to F3): every landing zone the squad can land at has a flight place of its own
behind it and a flight of its own, and the Build writes Kismet nodes into the intro's copy that pick them by where the
squad stands. The first Kismet nodes the tools add to a package.

- **Each zone's flight place** (F1): the game's own layout behind the zone, landing 1's grounded Skyranger (else the
  intro's flight place for group 0) carried by the rigid move from landing 1's frame to the zone's
  ([spawns.py](../../tools/viewer/spawns.py) `zone_flight_place`, `first_flight_place`, `squad_box`; the twin
  `zoneFlightPlace` in [spawns.js](../../tools/viewer/web/spawns.js); the cases in
  [skyranger_cases.json](../../tools/viewer/tests/skyranger_cases.json) `zoneFlight`). A zone's `flight` (one of the
  eight; absent, the Skyranger's) is a new key of the zone (`valid_zone` and `validLandingZone`,
  [zone_cases.json](../../tools/viewer/tests/zone_cases.json), `tidyLandingZone`, the compiler's `tidy_zone`).
- **The compiler** ([skyranger_edits.py](../../tools/editor/skyranger_edits.py) `chain`, `chain_checks`): the Skyranger
  lane's `chain` lists every zone the squad lands at but the one that holds landing 1 (whose flight lands at the
  Skyranger place), each with its squad's box, its flight place and its flight; with no zone of the map's, the zones
  missions land at alone ([mission_edits.py](../../tools/editor/mission_edits.py) `level_zones`). Kept on the map,
  `end` is the Skyranger place. A flight place in pieces is a note, `zone-flight-blocked`. The `landing-exalt-intro`
  note (an added mission's dropship landing away from its zone) is gone with its page twin: the chain lands it there
  ([stream_edits.py](../../tools/editor/stream_edits.py)).
- **The intro copy** ([intro_chain.py](../../tools/bake/intro_chain.py), new; [intro_copy.py](../../tools/bake/intro_copy.py)
  `--chain`, `--end`; [build.py](../../tools/editor/build.py)): in front of the map's case, Get Location and Rotation of
  the first of `Soldier1` to `Soldier6`, `Mec1`, `Mec2`, Get Vector Components, and for each zone four Compare Floats
  against its box, a hit to a clone of the case's Set Location at the zone's place and a clone of its remote event with
  the zone's flight, the last miss to the case's own (the Skyranger place). Three classes are imported from Engine,
  every node listed in Main_Sequence with a net index of its own. Kept on the map, a Set Location of the rig to the
  Skyranger place takes the unload's link after the intro's end. The copy is read back
  ([kismet_links.py](../../tools/upk/kismet_links.py) `intro_chains`, and `intro_anchors` following a chain to its
  fallback) and not kept if it differs. A case whose landing has no Set Location is left as stage 1 has it.
- **Map packs** ([intro_copy.py](../../tools/bake/intro_copy.py) `pack_copy`, `check_pack_copy`;
  [manager.py](../../tools/viewer/manager.py)): each map's chain goes behind its own case, read from its build's copy
  (`copy_chain`, `copy_end`); a map whose places or flights differ from another's of its base gets a branch of its own
  (`own_branch`: clones of its case's Set Locations and remote events) and where the maps' ends differ a clone of a
  Switch String on the map's name picks each one's (`write_ends`), so maps of one base no longer keep copies of their
  own for that. The copy's count of objects is the intro's and those made.
- **The landing zone panel**: a Flight drop-down (the Skyranger's first) for a zone with a flight place of its own, its
  flight's line, and a note where the ship lands in pieces; the zone that holds landing 1 says its flight lands at the
  Skyranger. The ship's place behind the picked zone is drawn faintly with its path in
  ([skyranger_wiring.js](../../tools/viewer/web/skyranger_wiring.js) `zoneFlightOf`, `zoneFlightPanel`, `outline`;
  [zones_wiring.js](../../tools/viewer/web/zones_wiring.js); [index.html](../../tools/viewer/web/index.html)).
- **Fixed on the way** (F-351): a Skyranger place west of the origin reached the intro tool as `--place -517,...`, which
  argparse took for an option, and the Build stopped; the place and the end now go as one word (`--place=`, `--end=`).
- Also: kismet_links read a pack copy's switch outputs by their names, which a map's case shares with its base's: by
  their order now.

Checked: node (skyranger_test, clear_map_test), editor, viewer, upk, repo suites; bake `test_intro_copy` and `test_skyranger` (a one-landing
and a three-landing map, the end, a copy that reads back otherwise, the command line with a place west of the origin,
a pack copy of two maps of one base with a chain, a branch and an end switch each); browser `skyranger` (a zone's Flight
row, its place drawn, landing 1's zone) and `api-names`; two full builds of the atrium mall project (a chain to zone 2
with the end, and stage 1 alone) and the copies read back. In the game: EXP-130, in a later entry.

Docs: [ARCHITECTURE.md](../../ARCHITECTURE.md) (the intro copy's row), [UI-GUIDELINES.md](../../UI-GUIDELINES.md),
[editor-contracts.md](../../research/editor-contracts.md) (the zone's `flight`, the lane's `chain` and `end`), the
findings register (F-350, F-351).
