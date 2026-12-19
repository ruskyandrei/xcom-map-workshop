### A baked Build names each placed model's meshes and the light layout each was baked on

The first half of the asset library plan's stage L3a (a placed model shown in its Build's baked light, part by part):
the identity a part's baked light is bound by is now carried from the Build to the page's server.

- [made_model.py](../../tools/bake/made_model.py): `light_key` (the variant's key and chart method), `light_digest`
  (one mesh's triangles and their lightmap coordinates as the mesh stores them, half floats) and `cut_light` (a mesh's
  triangles, rectangle and coordinates); `build` returns them as `light`. The coordinates' rule is
  [model_mesh.py](../../tools/bake/model_mesh.py) `lightmap_coords`, which `assemble` now calls: the meshes written
  are the same, byte for byte.
- [frac_walls.py](../../tools/bake/frac_walls.py) `model_record`: the copy tool's record of a model copy carries its
  mesh's `layout`.
- [build.py](../../tools/editor/build.py) `Build.model_light`: a baked Build's manifest gains `modelLight`, each
  placement's meshes in cut order with their built actors and layouts.
- [build_light.py](../../tools/viewer/build_light.py): the light it exports holds every model part's component, a cut
  model's too (format 2; an older export is read again only for a Build with models), and `build-light.json` gains
  `models`, each part with its built component. A Build without models answers as before.
- Contracts: [26.6](../../research/editor-contracts.md#266-a-placed-models-baked-light-part-by-part-asset-library-stage-l3a).

Checked: `run_tests.py bake -k made_model` (`test_each_mesh_names_the_light_layout_it_was_built_with`: two placements
of a variant share their identity, a size, a mirror, a density or a content changes it, a cut model has a layout a
mesh); `bake -k ModelBuild` on the install's URB_Bar (each copy's record names its layout); `editor -k ModelLight`
(the manifest's table, and a placement named in part left out); `viewer -k build_light` (the parts' components, the
answer's `models`, an older export read again). The meshes `build` writes were compared with the previous commit's on
three variants, one cut in two: identical.

Known gaps: the page does not use it yet (the next entries).

Agent use: a baked build's `manifest.json` lists `modelLight` (each placement's parts, their built actors and light
layouts), and `GET /projects/<id>/build-light.json` on the editor's server serves them with each part's component.
The map maker's commands are unchanged: an agent judges a built map by its package and its cover and tiles, and the
page's baked light is a drawing of what the Build already did.
