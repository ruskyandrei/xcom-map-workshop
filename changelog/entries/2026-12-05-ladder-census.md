### The ladder census as a tool, and a parapet counted by either of the game's lines

Stage L0 of the invisible ladder plan, its census: [audit_ladders.py](../../tools/upk/audit_ladders.py) reads every
`XComLadder` of the install (type, loops, mesh, height, scale, flags, archetype, where its place stands in its foot
tile and how far its yaw is from a quarter turn), checks the loop rule on every one, and checks each climb's get-off
the way the game picks it (its two level lines 32 over the top floor). Its output and findings are in
[ladder-census-2026-12-05.md](../../research/evidence/ladder-census-2026-12-05.md) and its JSON: 453 ladders on 151
packages, the loop rule held by all; Long War's 79 hidden ladders the same in every copy and saved as the recipe
saves them; no patch script reaches a ladder with no archetype of the map's; the alien lift's ride effect cooked in
a package every battle loads.

The get-off check over the 448 ladders that climb: all 59 lifts fit their climb less 3; of the 389 ladders and
pipes, a parapet counted where either line meets one fits 372, by the line going up alone 368. So the Build's parapet
pass now counts either line ([native_copy.py](../../tools/bake/native_copy.py) `ladder_parapets`), and its world
leaves out backdrop pieces, as the census does ([hidden_ladders.py](../../tools/bake/hidden_ladders.py)
`near_boxes`): a sky dome or ground plane holds every top in its box and filled the trace engine's index with tens of
millions of cells (a census worker reached 48 GB before that rule).

Checked: [test_audit_ladders.py](../../tools/upk/tests/test_audit_ladders.py) (32, URB_Bar's climb among them: 6
storeys, both lines on its roof edge, 4 loops); the hidden ladders' tests.
