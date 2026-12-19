### The editor draws a made ground shape's top in its look's material, or the one named on it

A made ground patch, block, ramp or rock on a donor look whose top is not its first slot (URB_Bar's floor piece: three
slots, its top the third) drew a red striped placeholder on its top in the editor, and a material named on the top was
not drawn either; the Build and the game were right. The page gave a ground shape one section while the server's mesh
has its look's recipe's sections. It now gives the same:
[ground.js](../../tools/viewer/web/ground.js) `groundLookOf` carries the recipe's `sections`,
[made_free.js](../../tools/viewer/web/made_free.js) `freeMesh` uses them, and the tool's own form
(`madeGroundShape`) binds each slot to its donor's material of that slot (walls.js `madeRecord`), so a named top maps
onto its slot.

KB-148 is fixed and taken out of [KNOWN-BUGS.md](../../KNOWN-BUGS.md); F-804 in the
[findings register](../../research/findings-register.md) says how.

Checked with the node suite's new `made_ground_test` and the viewer suite's `test_generated` (`GroundSlots`), which
read the same cases ([ground_slot_cases.json](../../tools/viewer/tests/ground_slot_cases.json)): a look id's one slot, a
donor's three, a recipe naming none; and on a test server headless, a patch made on URB_Bar's floor look drawn in
three parts, its top in the donor's third material.

Agent use: nothing an agent calls changed; `mapmaker shots` of a map with such ground now shows its top drawn.
