# EXP-110: made walls whose faces show sides of other looks

Date: 30 November 2026. Status: **played: passed** ([F-284](../findings-register.md)). Played unattended in the LWR
2.x lab copy by the game-test skill, named with `--game lab`, with no aliens and saving on; out folder
`<lab>\hidden-runs\exp110-wall-faces`.

## The question

The wall faces from any look plan lets each face of a free-form wall show a side of another look (`sides` naming
`{look, side}`). The Build shapes that look alone and puts its face on the wall, its material slots after the wall's
own; the copy's Materials become the wall's donor's followed by that look's donor's; a look of another map has its
materials brought into the map as assets; the face's paint is read from that look's donor. Offline the recipe, the
Build's read-back, the compiler and the editor all say what was meant. What only the game can show: does such a face
draw, light, paint and break as a game wall's own face does; does an outside wall's material on a wall inside a
building behave with the building's cut-away as the rest of the wall does; do the brought materials survive a save
and a load?

## The map

The project `EXP-110 wall faces` ([exp110_project.py](../../tools/editor/examples/exp110_project.py)), in a test
server's scratch store; the map `EXP110WallFaces`, a full baked Build (75 seconds). URB_Bar, its car park's cars, vans
and wheel stops deleted. Three walls, copies of URB_Bar's other inside wall (Bar Int Wall A,
`XComDecoFracLevelActor_16`; side A pub panelling under dark red brick, side B white tiles with black diamonds under
black tiles), free-form, 384 long, faces -8 to 8, from -16.041 to 384, yaw 0 (face 1 toward +y):

| Wall | From | +y face (face 1) | -y face (face 2) |
| --- | --- | --- | --- |
| W1 | (-1920, -960), car park | its own side A | the ice cream shop's inside wall, side A (sandstone tiles; donor in EWI_MeldTutorial) |
| W2 | (-1344, -960), car park | its own side A | Bar Int Wall B, side A (the map's other inside wall) |
| W3 | (0, 576, 16), inside the Bar's ground floor | the commercial kit's outside crown wall, side A (pub base and brick) | its own side B |

Offline, read back from the built map: W1's copy has its own seven materials and then the ice cream shop wall's five
(sandstone tiles and its trim drawn in slots 9 and 10, its own side B's slots empty); W2's its own seven and Bar Int
Wall B's six; W3's its own seven and the crown wall's six (the outside pub base and brick in slots 7 and 8, its own
side A's slots empty). The Build's transplant stage brought three materials of EWI_MeldTutorial (10 objects,
34 KB: their textures were in the map already).

## Run 1 (30 November 2026)

The map staged with `lab_install.py`, the battle started from the main menu (saving on). The map is lit at night, so
everything has a blue cast.

1. **Loads and stands: passed.** Turn 1 reached; W1 and W2 stand full height on the car park, W3 inside the Bar.
2. **W1's face 2, a look of another map: passed.** Square bevelled sandstone tiles from the ground to the wall's dark
   top cap, each tile shaded a little differently, lit as the walls and ground round it; nothing black, magenta,
   glowing or stretched, no seam at the cap or the end. (No dark trim band of its own showed: that side's trim is a
   thin strip.) Its face 1 shows brick over pub panelling.
3. **W2's face 2, the map's other inside wall: passed.** Brick over panelling with a moulding between, a shade
   darker than W1's face 1; nothing black or missing.
4. **W3 inside the Bar, an outside wall's material on an inside face: passed.** With the cursor in the Bar, W3 is cut
   down with the building, both faces to one flat top edge at the same height: face 1 shows only the crown wall's
   dark pub base (its brick above cut away), face 2 only the white tiles with black diamonds (its black tiles above
   cut away). Where the wall stands between the camera and its focus, the whole wall hides, both faces together.
   Nothing floats or flickers; neither face does anything the other doesn't. Not seen: face 1's brick whole (the Bar
   stayed cut down in every view taken).
5. **A break: passed.** An HE grenade at about (-1759, -1015), at W1's face 2 (the log: the grenade, the tiles'
   work queue restarted over 56 tiles). W1's lower part broke away over about three quarters of its length in a
   jagged line, the rest standing over it; both faces kept their materials round the break (tiles on face 2, brick
   on face 1), its outline clean, no black holes. The broken edges' inside material was not seen clearly.
6. **Save and load: passed.** A quicksave, then the newest save loaded ("Save File Loaded ... 1 turn in"), the
   units back in place; W1's tiles and its break, and W3's face 1, look as before.

Seen in passing: a wall's ends draw in the material of the side its face 1 shows (W1's east end brick), the general
path's rule (F-282), kept.

## What it says

A face showing a side of another look draws in the game as that look's own face does: its materials appended to the
copy's, brought from another map where they come from one, are lit, painted, broken and saved like the wall's own. An
outside wall's material on a face inside a building cuts down with the building, level with the wall's other face,
as the rest of the wall does: the doubt the plan carried is settled. No game behaviour is new; the feature needs no
further run.
