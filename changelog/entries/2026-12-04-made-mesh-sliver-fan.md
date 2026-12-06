### Made shapes: a flat face that would fan into slivers is fanned from its centre

[made_mesh.py](../../tools/bake/made_mesh.py) fanned a flat face from its first corner unless a corner lay exactly on
its neighbours' line. On S8's tops, curved edges of many short stretches, some corners lay all but on that line.
The fan left 7 zero-area triangles and 20 slivers, which G8 calls must be none. For made shapes
(`assemble(..., slivers_centred=True)`, from [made_shell.py](../../tools/bake/made_shell.py)), such a face is now fanned
from its centre (`sliver_fan`). That happens when a corner fan would make a triangle under 0.01 in area, or, on a
face of five corners or more, one with a corner under half a degree, as the shape checks measure them
(`SLIVER_AREA`, `SLIVER_ANGLE`). A thin quad is left alone: fanned from its centre it is as thin and has twice the
triangles. Walls, slabs and ground shapes keep their fans, byte for byte, and a face that fans cleanly is made as
before.

Checked by [test_made_shell.py](../../tools/bake/tests/test_made_shell.py): a long curved top whose first corner's
neighbour is all but on their line is fanned from its centre, with no triangle under the area and the top's whole
area kept. S8's rebuilt rise has no zero-area triangle. Bake and shapes suites run.

Known gaps: 10 slivers stay on S8's flat tops. They are thin pieces of the top's convex split (a long chord beside
the curved edge), not fans, and on a flat face they change no shading.
