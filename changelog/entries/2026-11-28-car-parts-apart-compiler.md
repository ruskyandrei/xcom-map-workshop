### A car moved, deleted or copied without one of its parts builds as a car of the parts it has

An assembly's core is what always goes together: a car's or van's body and its glass (the `HidingPartner` pair), a
door's leaf, a ladder. Its other members are parts: a car's doors and light bar, a flat-bed's side covers and rear, a
van's walls, rear door, base and roof, a door's frame. The compiler built an assembly edited in part piece by piece and
warned (`assembly-split`), so a car moved without its deleted door had its body and glass cloned apart, their links no
longer naming each other's copies. Now, with the core whole and moved by one move (or all deleted), the parts the same
edit takes along build with it as one assembly (one `moves` entry, the Build's assembly clone over the pieces it has);
a part deleted or moved on its own is a piece of its own, with no warning; a part with no record stays where it stands.
The warning stays for a core edited in part (a body without its glass). The broken props and car parts plan, S22,
stage P1 (findings register F-256).

- **The core:** [compiler.py](../../tools/editor/compiler.py) `assembly_core`, given to each assembly by `assemblies`
  and to an assembly of another map from its parts' partners where the library's record names none;
  [families.py](../../tools/viewer/families.py) carries it in `families.json`, and the library's routes serve a piece
  record's assembly with it ([library.py](../../tools/viewer/library.py) `with_core`: worked out as the record is
  served, so what the library keeps, and its piece version, are as they were).
- **The map's own pieces:** `assembly_overrides` builds the core with the parts it takes along (`moved_with`: a part
  moved by the core's move; the parts deleted with a deleted core); the rest are pieces of their own. A door's leaf
  moved without its frame is a door of one piece; its frame alone was an open doorway already.
- **Copies:** `assembly_added` makes each copy with its whole core one assembly of the pieces it has (a car copied
  without its light bar); parts copied without their core are pieces of their own. The same holds for a prefab's
  pieces in Test in game ([prefab_stage.py](../../tools/editor/prefab_stage.py) compiles them as copies).
- **Floors:** [floor_edits.py](../../tools/editor/floor_edits.py) `floor_note` is silent for a van's parts built with
  their van (their own building goes with them), and speaks for a part moved or copied on its own.
- **A project saved before** that edited a car, van or door in part now builds as an assembly without the part, where
  it built each piece on its own with a warning: a car moved without its deleted door is one car again.
- **Checked:** `editor`: [test_compiler.py](../../tools/editor/tests/test_compiler.py) `CarPartTests` (each
  assembly's core; a flat-bed's side cover deleted in place, one delete and no warning; a sedan moved without its
  deleted door, one car of three pieces; parts moved apart from their core, a door's leaf without its frame, a
  flat-bed's core moved alone, a cover moved half a tile; a deleted core and the parts deleted with it; a core where it
  stands with a part deleted; a van moved without a wall; copies of a car and a flat-bed without a part, a cover copied
  alone), `test_assembly_cores_edited_in_part_are_warned_of` (a body without its glass still warns), a car of another
  map copied without its door; [test_prefab_stage.py](../../tools/editor/tests/test_prefab_stage.py) (a prefab's car
  without its door tested as one car); [pose_rule_cases.json](../../tools/editor/tests/pose_rule_cases.json) (a sedan's
  body moved without its door keeps its body's rule; the page's snap reads the same cases). `viewer`:
  [test_families.py](../../tools/viewer/tests/test_families.py) (each assembly's core),
  [test_library.py](../../tools/viewer/tests/test_library.py) (a record written without a core is served with one).
- **Known gaps:** the page still takes a car's every part with it until its stage (P3), and a van's building still
  follows the half rule until the Build's stage (P2).
