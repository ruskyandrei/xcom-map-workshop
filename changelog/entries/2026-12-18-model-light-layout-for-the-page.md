### The page's mesh of a placed model carries the light layout the Build used

Stage L3a's second step: for an asset at a placement's signed scale, the editor's server works out which of the Build's
meshes each triangle of the page's mesh is in and the lightmap coordinates the Build gave each of its corners, with the
Build's own functions, so the page never lays out a model's light again in its own code.

- [model_light.py](../../tools/viewer/model_light.py) (new): `GET /assets/models/<id>/light.json?scale=x,y,z` and its
  file under `/cache-assets/`, made once a variant (the asset's content and the signed scale) and kept beside the
  asset's page mesh in the cache; `page_order` is the page mesh's triangle order (asset_page's rule). A cut model's
  triangles each name their mesh; a triangle the Build leaves out at that scale names none.
- [viewer.py](../../tools/viewer/viewer.py): the route in `handle_assets`, the file in `translate_path`.
- [made_models.js](../../tools/viewer/web/made_models.js) `scaledArrays` names the triangles it keeps (`kept`), and
  [model_wiring.js](../../tools/viewer/web/model_wiring.js)'s scaled meshes carry each vertex's corner of the mesh at
  scale one (`modelCorners`), so the cut boundaries hold in every part drawn while the placement stays one pick target.
- [model_light_rules.js](../../tools/viewer/web/model_light_rules.js) (new, pure): the layout's file read, whether it
  fits the parts drawn, the corners of a scaled part, and (used by the next entry) the decision and each vertex's
  numbers; [baked_rules.js](../../tools/viewer/web/baked_rules.js) `packedAffine`, the sums `packedUvs` already did.
- Contracts [26.6](../../research/editor-contracts.md#266-a-placed-models-baked-light-part-by-part-asset-library-stage-l3a);
  [ARCHITECTURE.md](../../ARCHITECTURE.md) section 2's row for the layout.

Why the server: the layout is the charts, their packing, the half-float rounding and the cuts at the placement's own
scale; only the Build's code makes it the Build's, and its digests say so. Kept by digest, 24 placements of one variant
read one file and share one geometry; each placement adds only its own baked attributes (next entry).

Checked: `run_tests.py viewer -k model_light` (the page order is the page GLB's; each corner's coordinates are those
`cut_light` gives, mirrored too; two placements of a size share a layout and a sized and mirrored one has its own; a
cut model's triangles each in their mesh and each mesh's digest the Build's; a changed asset another key, a deleted one
404; kept and served by its exact form; the route on a real server); `node -k model_light` (`model_light_rules_test.mjs`),
`node -k made_models -k shared -k baked`.

Known gaps: none here; the page's binding is the next entry.

Agent use: the route is the server's, reached as the page reaches it (`curl` on a test server); nothing in the map
maker changes, since an agent never draws the page's light.
