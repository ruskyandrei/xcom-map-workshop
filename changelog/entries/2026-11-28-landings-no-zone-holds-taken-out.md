### A landing no zone holds is taken out of the map, its Skyranger with it (KB-38 fixed)

Clear map's Landing zones part keeps one zone. On a map with more than one landing of its own (the Farm has two),
the others used to stay. Their frame was drawn, but the Landing zones view couldn't pick it. Their grounded
Skyranger's lights, dust and sound couldn't be deleted ("it goes with its zone"). A plain Enemy Within install still
landed there. Deleting a zone that held one of the map's landings, or unticking its Plain EW, left the same.

Now each of the map's own landings that no zone holds goes, on every map with a list of zones of its own. These are
always the last groups, so the groups kept keep their numbers. KNOWN-BUGS.md's KB-38 is taken out.

- **The rule** ([spawns.py](../../tools/viewer/spawns.py) `unheld`, `unheld_actors`; its twin in
  [spawns.js](../../tools/viewer/web/spawns.js)): the landings past the zones `own_slots` gives them, each with its
  grounded Skyranger unless a landing kept has the same one. None while no zone holds a landing.
- **The compiler** ([mission_edits.py](../../tools/editor/mission_edits.py),
  [compiler.py](../../tools/editor/compiler.py)): names those landings' prefab instances in the native edit
  (`landingZones.takenOut`), and notes it (`landing-own-out`) in place of the `landing-ew-fewer` warning. That warning
  stays for a list where no zone holds a landing, and for an export before 22, which names no prefab. A deleted or
  moved piece of such a landing is no longer warned of as a landing piece (F-45).
- **The Build** ([native_spawns.py](../../tools/bake/native_spawns.py) `unheld_actors`, `take_out`, `verify_taken`;
  [native_copy.py](../../tools/bake/native_copy.py)): takes out each prefab instance, every actor of its
  ArchetypeToInstanceMap and the Skyranger's dust, as a delete does, before the clear. The map's Kismet lets go of
  them (on the Farm, the intro's hide list and two variables). The hull's tiles are rebuilt, the relight takes the
  hull and the frame as removed casters, and the written map is read back.
- **The page** ([zones_wiring.js](../../tools/viewer/web/zones_wiring.js),
  [effects_wiring.js](../../tools/viewer/web/effects_wiring.js), [clear_map.js](../../tools/viewer/web/clear_map.js)):
  - such a landing's frame and Skyranger are no longer drawn, nor its emitters and sound;
  - the zone panel's note says the map's other landings are taken out;
  - deleting a zone that held one says which landing goes with it;
  - the Clear map window notes that the other landings go with their zones.
- **Documents**: [the guide](../../tools/release/guide/guide.html) (Clear map's Landing zones, Used by),
  [the contracts](../../research/editor-contracts.md) (`landingZones`), [KNOWN-BUGS.md](../../KNOWN-BUGS.md) (KB-38
  out), [the findings register](../../research/findings-register.md) (F-264).

Checked:
- the editor, viewer, node, repo and bake suites. New tests: the compiler's note, the Build hand-over and the warning
  left out (`test_compiler`); the Farm's second landing taken out, written and read back with the Kismet cut
  (`test_native_spawns`, on the configured install); the rule's twin (`clear_map_test.mjs`);
- the compiler on a copy of a cleared Farm project: the note, `takenOut` and no landing warnings;
- full Builds of three test projects on the Farm: 17 actors out, 5 Kismet references emptied, the relight given both
  meshes;
- the page on a test server, in a headless browser: the frame, the hull's lights, dust and sound gone; the panel note;
  a second zone ticked Plain EW brings the landing back moved to it, and deleting that zone takes it out again;
- in the game, [EXP-106](../../research/experiments/EXP-106-landing-taken-out.md) (LWR v3, unattended): the Farm with
  its second landing taken out loads and plays; the squad lands at the zone kept, under Long War's line and with no
  line; nothing of the landing taken out shows. F-264 verified.
