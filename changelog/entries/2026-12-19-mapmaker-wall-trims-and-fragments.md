### The map maker sets a made wall's face trims and fragments

An agent sets what the panel's Trims line and Fragments choice set, in the record's one form:

- **Generators:** `d.wall(..., trims={face: value}, fragments=...)` on a map's and a prefab's document
  ([map_doc.py](../../tools/mapmaking/map_doc.py), [prefab_doc.py](../../tools/mapmaking/prefab_doc.py), the shared
  helper `bodied` in [piece_sources.py](../../tools/mapmaking/piece_sources.py)): a face's value `'none'`, a side of
  the wall's own look (`'A'`, `'B'`, or that look with a side, kept as its letter), or another look's side
  (`{look, side}`); fragments `'smaller'` or `'larger'`. A value the rule refuses is a `ValueError` naming the face or
  the field, nothing added.
- **Change lists:** a `trims` operation (`target`, `face`, `trims`: none, A, B, `{look, side}` with the look its mesh or
  a look's name or words, or null), `trims` and `fragments` on the `wall` operation, `fragments` in the `made`
  operation, and the `material` operation's zones `A.trim`, `B.trim`, `trim` and `inside` said in its help
  ([change_lists.py](../../tools/mapmaking/change_lists.py), [change_things.py](../../tools/mapmaking/change_things.py)).
- **Inspect:** a made wall's `body` (`{trims, fragments}` where it names them) and its line ("trims A none, B side B of
  ...", "fragments smaller") ([project_view.py](../../tools/mapmaking/project_view.py) `wall_body`).
- **Needs:** reads a wall's record as the Build does (made_materials `stripped`), so a face naming a material, or taking
  its trims from another look, asks for that look's map. Before, a face entry naming a zone hid the other look it
  showed from `needs` ([project_needs.py](../../tools/mapmaking/project_needs.py)).
- **The skill:** `references/pieces.md`'s wall line and a section "A face's trims and a wall's fragments" with an `api`
  sample and a change list, and a pointer in `SKILL.md` ([pieces.md](../../tools/mapmaking/skill/references/pieces.md),
  [SKILL.md](../../tools/mapmaking/skill/SKILL.md)); the contracts' "The map maker's trims and fragments"
  ([editor-contracts.md](../../research/editor-contracts.md)).

Checked by the `mapmaking` suite: a fresh workspace's change list setting face A's trims to none, face B's to another
look's side, a material on face B's trims and Smaller fragments, `inspect` naming them, clearing them, and refusing a
preset that is none and a trims value the rule does not read with nothing written
([test_project_edits.py](../../tools/mapmaking/tests/test_project_edits.py) `WallBody`, and `EachOperation`'s case of
the `trims` operation, valid and refused on a face C); `d.wall`'s record form, a
prefab taking it and its refusals ([test_map_doc.py](../../tools/mapmaking/tests/test_map_doc.py)); `needs` asking for
the maps of a face's other look and of its trims' look
([test_project_needs.py](../../tools/mapmaking/tests/test_project_needs.py)); the skill's samples held to the real
commands ([test_skill_texts.py](../../tools/mapmaking/tests/test_skill_texts.py)).

Agent use: `mapmaker patch apply --help` lists the `trims` operation; `inspect` shows `body`; `mapmaker compile` answers the
compiler's `trims-no-face` warning and counts its `trims-none` and `fragments-preset` notes, their words in the kept
compile report. Known gap: no `mapmaker compile` behaviour test of those notes here; the compiler's own tests hold them.
