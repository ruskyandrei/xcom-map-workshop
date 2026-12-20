### A cut-out's vertex alpha and a normal picture's scale are kept

Fixes KB-175. Two parts of a model's material that glTF gives were read past and the model looked otherwise after
import, with nothing said:

- **Vertex alpha in a cut-out.** glTF multiplies the base colour's alpha by the vertex colours' (COLOR_0), and a
  cut-out keeps a texel by that product; the conversion took the picture's alpha and the factor's only, so a model
  whose vertex alpha cut it kept its full coverage. Now a cut-out's coverage is the picture's alpha times the factor's
  times its vertex alpha ([material_make.py](../../tools/bake/material_make.py) `vertex_alpha`, `painted_alpha`,
  `slot_textures`): one value on every corner goes into the factor, varying ones are painted through the texture
  coordinates as varying vertex colours already are (`model_slots.paint_colours`), the cut's texture side raised for
  them as for colours. Kept, not noted, because the conversion can carry it as the file means it: the same painting
  serves the colour. An opaque slot reads no alpha, as glTF's OPAQUE does; glass keeps its fixed opacity, which its
  note says.
- **The normal picture's scale.** The reader dropped `normalTexture.scale`, so a scale of 0 and of 1 made the same
  normal map and key. The reader now keeps it (`normalScale`, a finite number or the file is refused naming the
  material: [model_file.py](../../tools/bake/model_file.py) `_materials`) and the normal map takes glTF's rule, its x
  and y times the scale before it is made unit again (0 is flat).

A slot without vertex alpha (or with alpha 1 everywhere) and a normal picture without a scale (or at 1) are keyed and
made as before: their textures are the same bytes. The others' texture keys hold the vertex alpha and the scale, so
the cache makes them anew; no version is raised. The page's preview makes its textures by the same code, so it shows
the same. The skill's [models reference](../../tools/mapmaking/skill/references/models.md) says both are kept.

Checked by tests that failed before: [test_model_review_cases.py](../../tools/bake/tests/test_model_review_cases.py)
`Fidelity` (a grille cut-out: vertex alpha 0 on every corner cuts it all, 1 keeps its coverage and key, 0.4 under a
cutoff of 0.5 cuts it all and over 0.3 keeps it; alpha 0 on one face alone cuts that face's island and keeps the rest;
an opaque slot's key is the same whatever its alpha; scale 0 makes a flat normal, 0.5 a gentler one than 1, none and 1
the same key and texels; a scale that is no number refused). The bake selection of the model, material, DXT5 and
custom material tests (the install's URB_Bar builds among them), and the viewer, editor and mapmaking selections of
assets, models and materials pass.

**Agent use.** No command changes: `mapmaker asset import` and `asset show` give a slot's rows as before
(`data.materials`), and the Build and the asset view's Game look draw the slot as the file means it.
