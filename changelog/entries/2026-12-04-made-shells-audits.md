### Made shells audits: donors, collision, element counts, ship materials and sections

Read-only audits A1, A2, A3, A4 and A6 of the made shells plan, and the facts its first stage needs. All of it was
read from the install's maps; nothing in the game. The notes are in
[made-shells-audits.md](../../research/made-shells-audits.md), with a section per audit, "For the S0 join" and
"Proposed findings" (the findings register is not edited here).

- **A1, donors.** [made-shells-donors.py](../../research/evidence/made-shells-donors.py), with its output
  [made-shells-donors-2026-12-04.json](../../research/evidence/made-shells-donors-2026-12-04.json).
  - Every one of the 97 base maps has donors under the made ground rule: 61,831 placings of 3,035 meshes.
  - No mesh is a donor in every map. Three cover all by any placing, nine by plain ones.
  - 30 donor meshes save simple line and box collision false.
- **A4 and A6, collision.** [made-shells-collision.py](../../research/evidence/made-shells-collision.py), with its
  output [made-shells-collision-2026-12-04.json](../../research/evidence/made-shells-collision-2026-12-04.json).
  - No hull mesh of the four ship kits saves simple line or box collision false, so the battle meets every colliding
    hull piece by its hulls and boxes.
  - The game's large pieces carry 1 to about 20 collision elements: 44 to 50 at most, the high ground's plateau
    pieces 1 to 16, mostly boxes.
- **A2 and A3, the kits, and S0.** [made-shells-kits.py](../../research/evidence/made-shells-kits.py), with its
  output [made-shells-kits-2026-12-04.json](../../research/evidence/made-shells-kits-2026-12-04.json).
  - The ships' hull materials are band sheets. A first band catalogue is read from the pieces.
  - 168 roof, wall and rim pieces are cut across their runs.
  - The small scout's side shell is closed at its top. The dome's open rim lies on its outer skin for 525 units:
    the line a made roof part carries on from.
- [kit.py](../../tools/shapes/kit.py):
  - a segment shorter than the weld, where a corner barely crosses the plane, is dropped, so a cut leaves no specks;
  - `read_install` takes a package already open, so the audits read many pieces of one map at one opening.

Checked: each script run over its maps (75 s, 69 s and 9 s); the side shell's cut read the same from the install and
from the cache's export; the face winding taken by the cuts agrees with the meshes' own normals (99 to 100 per cent of
the triangles of four scout pieces); [test_kit.py](../../tools/shapes/tests/test_kit.py) (a speck test added, 20
tests); the shapes and repo suites. Known gaps: A2 for the building families is not read; the bands are clusters of
the pieces' use, not the texture's painted bands; the open-edge finder is still in the kits script, not in `kit.py`.
