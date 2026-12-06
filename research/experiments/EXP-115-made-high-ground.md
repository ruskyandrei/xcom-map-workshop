# EXP-115: a made piece of high ground in a real map (S8, second version)

Date: 4 December 2026. Status: **played**. Played unattended by the game-test skill in the LWR 2.x lab copy (`--game
lab`), on the project's built map. Out folder: `<lab>\hidden-runs\exp115-hg`, the summary
`<lab>\hidden-runs\exp115-summary.md`.

| | |
|---|---|
| Up both ramps (ground to terrace, terrace to the high top) | passed |
| Both tops stood on | passed |
| A climb onto the one-level terrace | passed (he climbs, as meant) |
| No climb up the two-level face | passed (no path) |
| Cover by the rocks on the top and at the foot | passed (30; 50 hard against the face) |
| Look from the battle camera | passed: rock face, no seams or slivers seen; the night is dark |
| Paint | rock on the faces seen; moss not told apart at night |

Findings: none new.

## The question

Stage S8 asks for a piece of high ground made with the shape tools in a real map (decision D13), beside the game's
own. The first version plays as meant offline, but was picked out at once by a second pair of eyes. The second version
breaks its outline into angled sections, roughens its faces and ramps, and fixes the surface faults the reviewer
saw. This run checks that it plays in the game: that its ramps link to the levels they meet, that its tops can be stood
on, that the climbs are the ones meant, and that its cover is kept.

## The map

The project's map S8_high_ground, built from a private generator (not in the repository), on CLrgScout_DeepWoods with
a part cleared (a night map).
- A two-level rise (top at 128) with a broken outline and a rough rock face.
- A one-level terrace (top at 64) south of it.
- Ramp 1, from the ground up to the terrace at 14.5 degrees.
- Ramp 2, from the terrace up to the high top: level, then 12 degrees.
- Cover rocks (copies of the game's RocksNoWalk96) on the top and at the foot, and the game's bushes and ferns
  dressed along the crest and foot.

On this map the ground reads z 64 at the cursor and a soldier z 67. Tile middles fall 48 off the tile corners the
places were given on, so each check used a tile touching its place.

## What was seen

- **Ramps:**
  - A soldier went from the ground at (-2833, -3217) up ramp 1 to the terrace at (-2545, -3217), z 131 ("moved 3
    tiles"). The drawn path ran up the ramp.
  - From there he went to ramp 2's foot at (-2161, -3025) ("moved 4"), then up ramp 2 onto the high top at (-2161,
    -2641), z 195 ("moved 4").
- **Tops:**
  - On the high top he stood at z 195 at three tiles: the middle, the south edge and the east part about two tiles in
    from the crest. The move's range outline followed the top's broken outline.
  - A second soldier stood on the terrace at z 131.
- **Climbs:**
  - From the ground at the terrace's south face, a move onto the terrace took one step up ("moved 1 tiles", z 131),
    as on the game's own one-level faces (F-301).
  - From the ground at the high top's east face, no path was offered to a top tile two in from the crest
    (PathActionEmpty), and the move "did not move". A walk round by the ramps was beyond the one move he had left, so
    whether the game would offer it with full moves was not seen.
  - Going down: a soldier ordered from the top to the ground at the east foot went down the two-level face in one move
    of 3 tiles. A unit drops down the face but can't climb it, as with the game's own two-level faces.
- **Cover** (in cover / value / flags):

  | Place | Reading |
  |---|---|
  | On the top, beside the east rock (east and west of it) | True / 30 |
  | Diagonal to that rock | False / 0 (a diagonal gives none) |
  | Beside the west rock on the top | True / 30 |
  | At the east foot beside a rock | True / 30 |
  | Hard against the two-level face | True / 50 |
  | At the west foot beside a rock | True / 30 |
  | A terrace tile with no rock beside it | False / 0 |

- **Looks**, from the battle camera, with crops brightened (the night is dark):
  - The made face draws as tall rough rock, with lit and shadowed patches and ivy hanging from the crest. Its foot
    meets the ground with no gap.
  - Ramp 2's sides are rock, and it meets the terrace with no seam.
  - No pale lines, slivers or seams showed at the crest or along the ramps, and no face lit in flat triangles.
  - The made face reads darker than the game's own rock, whose outcrops are paler and more strongly textured, with
    mossy, leafy tops.
- **Paint:**
  - The tops and ramp floors show a fine speckled grey-green ground, unlike the leaf litter round them.
  - Rock on the faces was seen.
  - Moss could not be told apart: the crest's ivy covers the upper face and the face's body is nearly black at night.

## What it means

- **The second version plays as meant in the game.**
  - Both ramps link to the levels they meet (ramp 2 at 12 degrees, over the 10 the game needs).
  - The tops are stood on everywhere, the one-level terrace is climbed onto, and the two-level face is not climbed.
  - Cover by the rocks and against the face is kept.
- **Its looks are close but still apart from the game's.** The face is darker than the game's rock, and the tops'
  ground does not match the map's leaf litter. The third pass works on both, with the second pair of eyes' points
  (private notes).
- **Left open:**
  - whether a soldier with full moves is offered the walk round by the ramps from the face's foot;
  - the moss on the faces, which needs day light or the editor's view.
