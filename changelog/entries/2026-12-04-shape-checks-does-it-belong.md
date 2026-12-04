### Shape checks: does a made thing belong (made shells S7, F1, F3, F4, F5)

The last of the made shells plan's checks (section 8.5) are in [belong.py](../../tools/shapes/belong.py). They run
from [check.py](../../tools/shapes/check.py) with the others; every finding is to judge.

- **F1, against its kit** (`--family`, the JSON of a family's numbers from stage S4's `kit.py kit`): the made pieces'
  materials that the family's pieces don't draw; their level sides on the family's module, against the family's own
  share; their tops against its crest; and how plain they are. Plainness counts the game's small pieces within 32 of
  a made surface per square unit, against the family's `detailEvery`; more than twice as plain is a finding.
- **F3, a second pair of eyes**: `belong.brief` puts pictures under letters in a shuffled order and writes the fixed
  questions for an agent that has seen none of the work, with the key kept apart.
- **F4, what was objected to before**: a standing list, each line tied to the checks that catch it. It holds the
  plan's six lines and EXP-111's five:
  - a lip at a join (G4);
  - facets on a curve (G7);
  - a crushed texture (T1, T5);
  - a vault too low to walk under (F5);
  - a squeezed lightmap (L1, L2).

  Each report now ends with that table and what each line's checks found, or "not run".
- **F5, where it stands**: a made piece's level lowest edges standing off what is under them (a gap under a hull).
  Also the tiles under it where the face looking down at them is lower than the 150 a soldier needs (F-71). A wall
  standing on the ground is told apart by meeting its top from behind.

F2's side-by-side pictures were already `sheets.pair`.

Checked by new tests on made-up scenes ([test_belong.py](../../tools/shapes/tests/test_belong.py)):
- a tunnel too low inside and one tall enough, a wall on the ground, a slab floating and one lying flat;
- a made piece unlike its family on every count, and one like it;
- a brief that does not say which picture is made;
- the objections' counts.

Run on the S3, S3b and S5 builds. F5 finds EXP-111's low vault (11 tiles at 114 to 115, the game's own result) and
passes the vault made again at crown 200. Shapes and repo suites run.

Known gaps:
- F1 needs a family's JSON made by hand with `kit.py kit`.
- F5 reads drawn faces, not collision (F-308 says the battle meets collision; the play checks' P4 holds the two
  together).
