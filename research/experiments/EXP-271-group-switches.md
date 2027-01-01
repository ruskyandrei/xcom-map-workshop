# EXP-271 · Destruction switches on maps, prefabs and copies

1 January 2027 · Enemy Within with Long War Rebalance · F-1083 to F-1086

## Test layout

Follow [EXP-270](EXP-270-breakable-effects.md) on the street in `URB_Bar`.
Keep the stock landing. Use [Prefab](../../tools/mapmaking/prefab_doc.py)
and [prefab stage](../../tools/editor/prefab_stage.py) for the first pair,
then place the second pair directly in the map project. Compile, split the
native edit, [stage](../../tools/bake/transplant.py) and
[build](../../tools/bake/native_copy.py). Read the actions from the written
package and exercise the two sets separately in the hidden LWR 3 lab.
The test uses a normal live battle with the standard test squad.

| Placement | Source | Added controls | Expected result on destruction |
| --- | --- | --- | --- |
| A, power core at (−1800, −816, 4) | River collectible 14 | Break together with its emitter 4, ambient 1 and a red point lamp at (−1800, −676, 150) | Green rays, hum and red pool disappear |
| A, computer at (−1560, −912, 4) | River destructible 74 | Plain prefab group with emitter 1, Break together off | Original direct switch now targets the new hologram |
| B, ATM at (−1032, −816, 0) | Bar destructible 4 | Ungrouped copy of emitter 17 at the same local offset | This ATM loses its lit display, original ATM stays intact |
| B, barrels at (−792, −816, 0) | Bar destructible 13 | Break together with copies of emitter 16 and Simple sound 3, green spot at (−792, −640, 256) | New particle, taxi loop and green pool stop |

The River donor was `LSmallScout_River`. The two foreign props share a prefab
and have separate groups. Six explicit links and two inherited emitter links
reach the four placed props. The computer's copy drops its `HoloSmash_002`
remote event. The original mission script stays in the donor.

## Why action readback alone is insufficient

In the first quick battle both pairs lost their particles. The point and spot
names and enabled bits were correct, but neither lamp visibly lit the street.
The engine loop still played after the barrels broke. Those results persisted
after reloading the battle. Two controlled comparisons isolated the causes.

- **Receivers.** Place eight point and spot variants along the street, 500 units
  apart, at Y −780, Z 155. All eight were enabled and attached. No pool
  appeared with changes to lamp flags alone. Giving the nearby meshes
  `ShadowMap2D` bindings for the corresponding `LightGuid` made all four
  red points and all four green spots visible. Destroying one barrel set
  removed its red pool while adjacent red and green pools stayed lit.
  [The writer](../../tools/bake/live_lights.py) shares a small white mask
  across bindings. It leaves existing lightmap lists alone. It provides
  no occlusion from intervening geometry.
- **Looping sound.** Attach three private copies of the taxi idle cue to the
  same barrels. The ordinary `AmbientSound` stopped. The two Simple actors
  kept playing at both the original and extended radius. In a fresh test
  using three Simple actors, add a native `DestroyActor` for just one.
  All three appeared in `ListWaves` before destruction. Afterwards only
  the two controls remained, at 0.60 and 0.59. The extra action activated
  and its target cleared. [The writer](../../tools/bake/break_actions.py)
  pairs that action with the affected Simple switch and keeps the cue,
  node and timing. The ordinary sound needs only its switch.

## Final baked battle

Build with lighting. The final fixture `URB_Bar_FX271F` relit 24 components
with none skipped. Verify the map and lighting cache hashes against the
manifest before launch. Capture matched camera views and actor, particle,
light, audio and action readbacks. Use `ExplodeIt 245 1 1000` at the two
pavement targets, waiting for each blast to clear.

- **A, tile (11, 11).** The collectible and computer started at 110 HP, with
  a green core, amber projection and red light across the road and base.
  Both reached zero. Emitters 83 and 84 disappeared, the point light
  switched off and the red illumination vanished. The ordinary power sound
  went from playing at 0.46 to absent from the nearby wave list. B stayed
  at 90 HP with its lights, emitters and sound on.
- **B, tile (19, 11).** The green spot initially lit the road, parking line,
  truck and barrels. Simple sound 5 played at 0.60. Both props reached zero
  HP. The two emitter actions activated and the green illumination
  disappeared. Both the sound switch and its cleanup activated. The
  copied sound left the component list. The original Simple sound 3
  continued to play.
- **Save and reload.** Load only the quicksave from this battle. On the
  recovered first turn all four props still had zero HP. Both lamps
  remained disabled and neither pool returned. Emitters 81 to 84 were gone,
  the power sound stayed stopped and the taxi copy was absent. The source
  ATM had 90 HP, emitters 16 and 17 were active and Simple sound 3 was
  playing. A fresh bake after the remaining edge-case fixes produced
  byte-identical map and lighting cache files, with 49 live bindings.

After exit the inventories for the lab's saves, settings, map pack,
temporary files and previous deployment matched the baseline. Both
temporary build files were removed. The player installation was untouched.

## Other checks and scope

A second offline bake grouped Bar's original point light 0 with original
destructible 13 without copying either. The old static lamp was deleted
from the bake and the action pointed at a new live point. The bake relit
18 components and excluded one fractured component hidden by default.
The [package tests](../../tools/bake/tests/test_break_links.py) check
repeated and rotated copies, an omitted companion, inactive targets, a
carried emitter, and a Bar SUV staged into River with its beams, motor
and headlight. The [editor tests](../../tools/editor/tests/test_compiler_effects.py)
also check that a pre-destroyed vehicle cannot use its removed light bar
as a switch owner.

The editor recognises switchable points in older Furies exports. The
four scripted lights remain protected. This check concerns their role in
the editor, with no Furies battle. Lens flares and mission sequences have
no general-purpose group switch. The game checks cover LWR 3.
