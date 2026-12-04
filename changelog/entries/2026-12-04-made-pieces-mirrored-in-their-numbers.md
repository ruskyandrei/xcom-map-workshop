### Made pieces mirrored in their numbers: the Mirror command's pure part for made walls, floors, roofs and ground

Stage M of the size tool plan, the part of the Mirror command that is pure: a wall, floor, roof or ground shape made
from numbers is mirrored by changing its numbers, not drawn mirrored, so its texture reads the right way round and the
Build makes it as any made piece. Not wired into the page yet: the command calls it.

- [made_mirror.js](../../tools/viewer/web/made_mirror.js) `mirroredMade(generated, axis, { seedPoints, halfTurn })`:
  the command reflects a piece across a world plane F, gives it the pose F·A·D (D the flip of its own axis nearest the
  plane's normal) and takes from here the numbers whose mesh is D·M, with a `shift` where they hold it only about
  another point (D·M = T(shift)·M', the piece placed at F·A·D·T(shift)), or a sentence saying why a mirror is refused.
  A caller that can also turn the piece a half turn about its own Z passes `halfTurn` and may get back
  `halfTurn: true` (D·M = T(shift)·H·M').
- A wall along it: its ends, gaps and blasts mirrored along it (a free-form wall's about its origin; an older one's
  within its length, x0 kept at 0, the shift its length back). Across it: with `halfTurn`, the wall mirrored along it
  and turned (exact); without, its faces change places (y0 and y1 negated, `sides` A and B swapped, an older wall put
  in the free form first), which is the mirror image in shape, but the generators draw a wall's ends and its gaps'
  sides in the materials of the side its face A shows, so those take the other side's. Upside down: refused.
- A floor or roof: footprint, holes and blasts mirrored on X or Y (an older one's within its footprint, with the
  shift); upside down refused (its top and underside differ).
- Ground: a patch or block on any axis (on Z the same box, its top drawn where the mirror image's undrawn bottom would
  be); a ramp across its width, along its slope only with `halfTurn`, never upside down; a rock's points mirrored and
  reversed within each ring (the ground ring stays first), on X or Y; a rock made from its seed alone is mirrored by its
  seed's points (`seedPoints`, the server's), and mirrored back to them it is its seed's rock again (its request's
  version kept by ground.js `versionedGround`).
- A mapping the user set (`mirroredSurface`): on the surface's axis the mirror runs along, its turn negated and its
  offset set so the mirrored point takes the opposite coordinate (-offset for a size, -offset - N, with a flip's sign,
  for a count of N or a fit), its flips kept; a wall's faces that change places keep their mapping; one mapping on a
  ground shape's four sides is mirrored for the two sides the mirror runs along.
- Mirrored twice on one axis, numbers and pose are what they were (gaps sorted, sides and mapping tidied; an older wall
  whose faces changed places stays in the free form).
- Its row in [ARCHITECTURE.md](../../ARCHITECTURE.md) section 2.

Checked: [made_mirror_test.mjs](../../tools/viewer/tests/made_mirror_test.mjs) for each kind and axis compares the old
shape mirrored with the new one moved by the shift (a wall's solid, gaps, faces and what each shows, a slab's holes, a
ground shape's faces and normals, a rock's points and rings, the blasts, the page's bounds), a mapping's pattern
through made_mapping.js `uv` (the mirrored point's coordinates, and the image's handedness kept), the involution and
the refusals; [made_mirror_cases.json](../../tools/viewer/tests/made_mirror_cases.json) holds 26 cases whose numbers
and mesh requests it checks the page gives, and [test_made_mirror.py](../../tools/viewer/tests/test_made_mirror.py)
builds both meshes of each with the generators as the editor's server does (tools/viewer/generated.py) and checks the
new one is the old one mirrored slot by slot (box, area, outward area). Node suite, the new viewer test, repo suite.

Known gaps: the break pattern a seed makes is not mirrored (a blast mirrored with its piece knocks out the new
pattern's fragments within its reach); a surface aligned to the world takes the same rule, which places a size's
pattern exactly only where the plane lies on the world's origin on that axis (unturned, or a whole number of half repeats from it)
(a count or a fit is exact); one
mapping on a ground shape's sides with a turn or offset other than 0 is exact on two of its four sides; not seen in the
game.
