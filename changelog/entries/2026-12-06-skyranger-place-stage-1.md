### The map's one Skyranger: placed, turned and given a flight in the Landing zones view, and the intro that leaves at its end

The Skyranger place plan's Part A (reads and three hidden runs) and stage 1: the project's Skyranger, drawn, moved and
turned in the Landing zones view with a panel of its own (design A of three), and the Build that lands the intro's
ship there, plays the flight picked and takes it away after the landing unless it is kept.

- **The intro's end** (F-344): every copy of a landing intro now names itself in its "Unload!" and its load hide, as the
  engine finds a streamed level by its exact name, so a built map's intro level unloads at the end of the landing and
  its ship goes, as on the game's maps. Before, the ship stayed parked where the flight left it until a load
  ([intro_copy.py](../../tools/bake/intro_copy.py) `name_levels`, `split_name`, `level_actions`; the map pack's shared
  copy names itself: `pack_copy`, `check_pack_copy`). A loaded save streams no landing intro on any map (F-345).
- **The project's Skyranger** (schema 18: `skyranger` {location, yaw, flight, shown}, every key optional;
  [spawns.py](../../tools/viewer/spawns.py) `valid_skyranger`, `skyranger_place`, `skyranger_footprint`, with their
  twins in [spawns.js](../../tools/viewer/web/spawns.js) and the shared
  [skyranger_cases.json](../../tools/viewer/tests/skyranger_cases.json)). Where it stands: the place set by hand, else
  landing 1's grounded Skyranger carried with its zone, else the intro's flight place for group 0.
- **The compiler** ([skyranger_edits.py](../../tools/editor/skyranger_edits.py), a family of its own, listed in
  [structure.json](../../tools/repo/structure.json)): hidden after the landing by default, every landing's grounded
  Skyranger is taken out; kept (`shown`), landing 1's stays, at the place set by hand where there is one, and the
  others go. Warnings for a kept Skyranger whose box meets pieces or stands over reachable floor tiles
  (`skyranger-blocked`, `skyranger-tiles`); notes for a hidden one, and for its flight's path through pieces
  (`skyranger-flight`, from [dropship_flights.json](../../tools/viewer/dropship_flights.json)). A record of another
  shape is left out (`skyranger-shape`).
- **The Build** ([native_spawns.py](../../tools/bake/native_spawns.py) `skyranger_move`, `share_skyranger`, `taken_out`;
  [native_copy.py](../../tools/bake/native_copy.py); [build.py](../../tools/editor/build.py)): the Skyrangers taken out
  as a landing no zone holds is, and relit as a moved landing is; the kept one moved rigidly to its place; on a map of
  several landings the kept one joins every group's list in the map's script, so it shows whichever group plays. The
  dropship intro's copy gets the place in every flight place of the map (`--place`: `place_all`), the flight picked
  behind each (`--flight`: `set_flights`, a same-size write of the remote event's name), and with the Skyranger kept
  leaves its unload (`--keep-ship`). The map pack shares a copy only between maps whose flights and ends agree
  ([manager.py](../../tools/viewer/manager.py) `_intro_ends`).
- **The Landing zones view** ([skyranger_wiring.js](../../tools/viewer/web/skyranger_wiring.js), a module of its own;
  [zones_wiring.js](../../tools/viewer/web/zones_wiring.js) picks it as a zone): the ship drawn where it stands, its
  box at the grounded mesh's size with its nose, the map's grounded Skyranger mesh drawn there; picked with a click,
  moved on all three axes and turned to any angle by its gizmo as the Snap setting says (the ring's free turn:
  [view_gizmo.js](../../tools/viewer/web/view_gizmo.js) `freeTurn`), `[` and `]` a quarter, Mirror its facing, each change
  one undo step; Ctrl+C, Ctrl+X, Ctrl+D, Shift+drag and Delete say a map has one Skyranger. Its panel: Beside zone 1 or
  Placed by hand with Put back, what the game does with it, Flight (a drop-down of the eight, the map's own marked, the
  picked one's line under it; its path dashed in the view), Stays on the map, and notes for pieces in its box, tiles
  under it and flight 05's hover. The pieces the Build takes out or moves are hidden in the view
  ([cutaway.js](../../tools/viewer/web/cutaway.js)). The record through the page:
  [project.js](../../tools/viewer/web/project.js) `validSkyranger`, `tidySkyranger`, and the document's state, session,
  Reset all and the edit count; the flights from the server's `/dropship-flights.json`
  ([viewer.py](../../tools/viewer/viewer.py)). [UI-GUIDELINES.md](../../UI-GUIDELINES.md) and the contract
  ([editor-contracts.md](../../research/editor-contracts.md)) say it.
- **The export** (57, [export.py](../../tools/viewer/export.py) `intro_places`): the intro's flight places for the map,
  each with the flight it plays.
- **The intro reader** (F-348): a two-landing map's second flight place was read as having no group and moved with
  landing 1 under plain Enemy Within; each Compare Int output is now read against its `ValueB`
  ([kismet_links.py](../../tools/upk/kismet_links.py) `intro_anchors`).
- **The flights**: [intro_flights.py](../../tools/upk/intro_flights.py) reads the intro's nine matinees (the Skyranger's
  Hover bone in its animations) into [dropship_flights.json](../../tools/viewer/dropship_flights.json) (the eight the
  editor offers, with names, lines and paths in the rig's frame) and
  [skyranger-intro-flights.json](../../research/evidence/skyranger-intro-flights.json); F-347.
- Research: [skyranger-place-reads.md](../../research/skyranger-place-reads.md) (Part A's reads 2 to 5),
  [EXP-129](../../research/experiments/EXP-129-intro-end-and-load.md) (the three looks), F-344 to F-349.

Checked: [test_skyranger.py](../../tools/bake/tests/test_skyranger.py) (the Bar's Skyranger hidden and moved to the
relight, the Farm's kept one in every group list, the intro copy's place, flights, end and pack copy, the five
two-landing maps), [test_skyranger_edits.py](../../tools/editor/tests/test_skyranger_edits.py), the Build's arguments
([test_build.py](../../tools/editor/tests/test_build.py)), the pack ([test_manager.py](../../tools/viewer/tests/test_manager.py)),
the export ([test_streams.py](../../tools/viewer/tests/test_streams.py)), the flights' route
([test_sun_curve.py](../../tools/viewer/tests/test_sun_curve.py)), the twin cases
([test_spawns.py](../../tools/viewer/tests/test_spawns.py), [skyranger_test.mjs](../../tools/viewer/tests/skyranger_test.mjs)),
the browser check [browser_skyranger.py](../../tools/viewer/tests/browser_skyranger.py) (the Bar: drawn, picked, the panel,
the gizmo smooth and by tiles, the keys, saved and read back); the viewer, editor, upk, bake, repo and node suites.
EXP-129 played the intro's end (build B: the ship gone, after a load too).

Known gaps: the Build's place, flight and kept Skyranger are not yet seen in the game (stage 1's game check). Every Build of a map with a grounded Skyranger now takes it out and relights, whether or not the project
says anything of its Skyranger.
