### Materials made from pictures: the offline trial's findings, a known bug and the support table

The offline build for EXP-199 (materials made from a private set of pictures on made walls, a dado band, a low wall,
a trim, ground tops, a floor and a roof, a model's slot and a prefab placed twice, quick and baked, on a day map, beside
twins in the looks' own) is written up as findings F-800 to F-806 in the
[findings register](../../research/findings-register.md): every use on `PROP_Objects` by the recipe (F-800), a broken
piece keeping the material (F-801), the same bytes for a project that names none (F-802), the dado fitted once to its
band's 180 units with its foot at the foot (F-803), the page not drawing ground tops (F-804), the Build's named-table
fix (F-805) and a material's weight once a map (F-806). The trial itself, its pictures and its notes stay private.

- [KNOWN-BUGS.md](../../KNOWN-BUGS.md): KB-148, the editor's view draws a made ground shape's top in no material
  (the Build and the game are right).
- [The support table](../../research/evidence/asset-library-support.md) gains a section for materials made from
  pictures: each use, its base, what a break shows, built and what EXP-199 should settle.
- [The contracts](../../research/editor-contracts.md) section 26.8 says what a model's slot bound to a material made
  from pictures is built as.

**How it was checked**: the trial's read-backs (each piece's materials and destroyed entries, each instance's parent,
physical material, scalars and textures) and the dado band's UVs read from the built mesh; a headless page check on a
test server (every named zone's row and line, the materials drawn); the prefab prepared for Test in game on the blank
stage (compile ok, every zone named). `repo` suite.

**Agents**: nothing new to run; the register and the contracts say what the trial found.
