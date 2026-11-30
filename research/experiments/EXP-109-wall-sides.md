# EXP-109: made walls whose faces show either side of their look

Date: 30 November 2026. Status: **played: passed** ([F-282](../findings-register.md)). Played unattended in the LWR
2.x lab copy by the game-test skill, named with `--game lab`, with no aliens; out folder
`<lab>\hidden-runs\exp109-wall-sides`.

## The question

The wall sides plan (stage A) lets a free-form wall's face show the other side of its look (`sides`): the Build copies
that side's half of the look's recipe onto the face (outline, strips, face slots, splits, textures mirrored along
the wall about the frame's origin) and reads the face's painted colours from the side it shows. Nothing new goes into
the map: the copied face draws in material slots the copy binds already, and the side it no longer shows leaves its
slots empty. Offline, the recipe step, every catalogued look's build, the twin, the paint, the editor's drawing and a
built map's meshes all say what was meant. What only the game can show: does a material drawn on the opposite face,
with mirrored texture coordinates and paint, look in the game as the side it copies does, lit and after a break?

## The map

The project `EXP-109 wall sides` ([exp109_project.py](../../tools/editor/examples/exp109_project.py)), in a test
server's scratch store; the map `EXP109WallSides`, a full baked Build (46 seconds). URB_Bar's car park, its cars, vans
and wheel stops deleted (313 pieces). Three walls, copies of URB_Bar's other inside wall (Bar Int Wall A,
`XComDecoFracLevelActor_16`, which paints its vertex colours; side A pub panelling under dark red brick, side B white
tiles with black diamonds under black tiles), free-form, 384 long, faces -8 to 8, from -16.041 to 384, yaw 0 (face A
toward +y), one seed, along y -960:

| Wall | From x | `sides` | +y face | -y face |
| --- | --- | --- | --- | --- |
| W1 | -1920 | none | side A | side B |
| W2 | -1344 | `{B: 'A'}` | side A | side A, copied |
| W3 | -768 | `{A: 'B'}` | side B, copied | side B |

Marked editor shots: [EXP-109-shots.json](EXP-109-shots.json) (the three walls from each side, drawn as listed).

Offline, read back from the built map: W1's mesh has side A's face slots (0, 1) on +y and side B's (2, 3) on -y; W2's
has slots 0 and 1 on both faces and 2 and 3 empty; W3's the other way round; the trims and inside faces alike on all
three.

## Run 1 (30 November 2026)

1. **Loads and stands: passed.** Turn 1 reached; the three walls stand in a row where listed.
2. **The +y side: passed.** W1 and W2 show brick over panelling, W3 black tiles over the white diamond tiles.
3. **The -y side: passed.** W1 and W3 show the tiles, W2 brick over panelling.
4. **A copied face looks like the original: passed.** Close views of W2's -y face against W1's +y face, and of W3's
   +y face against W1's -y face: the same materials, bricks and tiles the same size and upright, the ledge band
   between the storeys and the panelling on both, the light and dark variation in the bricks on both; nothing black,
   glowing or missing, no seam. Each copy is lit a little differently from its original, as its face looks toward
   other lamps.
5. **Breaks: passed.** An HE grenade at W2's -y face and one at W3's +y face. The four-tile walls lay inside the blast:
   each lost its whole lower storey, the upper storey standing with a jagged lower edge as the game's walls do. The
   copied faces round the break keep their material (brick on W2, the diamond tiles along W3's edge), the same as each
   wall's own face; a soldier walked through W2's gap. The broken edges' inside material was not seen (they face down,
   away from the camera).

Seen in passing: a wall's ends and its openings' sides draw in the material of the side its face A shows, so W3's end
shows the tiles where W1's and W2's show brick. That is the general path's rule for the faces across a wall, kept.

## What it says

A face showing the other side of its look draws in the game as that side does: the slot's material on the opposite
face, with its texture mirrored along the wall and its paint read from the side it shows, is lit and breaks as the
original. No game behaviour is new; the feature needs no further run.
