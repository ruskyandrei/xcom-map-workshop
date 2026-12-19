### A material named on a made wall's inside is mapped by its own repeat: KB-153 fixed

A material named on a free wall's `inside` zone (the faces a break shows) drew in the look's own mapping, the whole
texture squeezed over each face, so grass read as an olive smear (F-839). Those faces now take a mapping of their
own: the material's repeat in game units, laid by each face's own plane, so a patterned material keeps its size on
every cut face.

- **The Build** ([frac_wall.py](../../tools/bake/frac_wall.py) `mapped_inside`): a wall's numbers' `insideMapping` (a
  surface, [uv_mapping.py](../../tools/bake/uv_mapping.py)'s words, checked in
  [free_form.py](../../tools/bake/free_form.py) `mapping`) maps every face inside it: an upright one (a jamb, a cell's
  side) across the wall and up its run, its picture standing up as a face's does; a level one (a sill, a lintel, a
  cell's ledge) along its run and across the wall, an underside mirrored. The run is the whole wall's, so a split
  wall's pieces go on as one. Every other face keeps its texture; a wall naming no inside material keeps its look's.
- **The lowering** ([zone_edits.py](../../tools/editor/zone_edits.py) `inside_mapping`): a game material's uses'
  repeat, a material from pictures' own, 192 (a storey's height) along an axis it gives none on; not aligned to the
  world (a face inside a wall has none to line up with). The page's answer (POST /materials/zones.json) carries it and
  the page's mesh numbers take it ([made_free.js](../../tools/viewer/web/made_free.js)), so the editor draws what the
  Build makes. A record's own `insideMapping` is not taken ([made_edits.py](../../tools/editor/made_edits.py)).
- The record's words for a mapping named on the inside say what it takes now
  ([made_materials.py](../../tools/viewer/made_materials.py), [made_materials.js](../../tools/viewer/web/made_materials.js),
  [zone_rows.js](../../tools/viewer/web/zone_rows.js)).
- **KB-153 is taken out** of [KNOWN-BUGS.md](../../KNOWN-BUGS.md); F-839 in the
  [findings register](../../research/findings-register.md) says its fix, and the
  [support table](../../research/evidence/asset-library-support.md) its row. Documents: the contracts' section 25a,
  ARCHITECTURE's free-wall row.

Agents: nothing new to call: a generator's `materials={'inside': path}` and the map maker's `material` operation on
`inside` lower the same way, and the compile report's `namedMaterials` row for the zone says `mapping: material`.

Checked: [test_wall_inside.py](../../tools/bake/tests/test_wall_inside.py) (every inside face at the repeat by its
own plane on a wall with a doorway and a window, a jamb's and a lintel's coordinates, every other face and the
positions as before, a split wall's run, the refusals), `test_compiler_zones` (the Build's numbers for grass and a
banded material, none written without a named inside, a record's own not taken, the page's answer, the rule for a
material from pictures and one with no repeat), the record's shared cases on both sides. Not seen in the game: that
is EXP-203's (the trial's inside cases).
