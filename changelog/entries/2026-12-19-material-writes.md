### The editor's routes make, save and edit materials from pictures

The page can now make a material from a user's pictures and keep it in the asset library, through routes of its own
beside the asset page's (stage L4b of the asset library plan, its sections 10.6 and 40):

- [material_writes.py](../../tools/viewer/material_writes.py): a picture is sent on its own (`POST /assets/pictures`,
  kept in the store's own pile until saved or let go, `DELETE /assets/pictures/<token>`); pictures sent together are
  read (`POST /assets/materials/reading.json`); a draft is drawn before it is saved (`POST
  /assets/materials/draft.json`, the page record a saved one gets, with the notes the record's rules give); a draft is
  saved as a new material (`POST /assets/materials.json`); a saved one is edited at the revision it was made on (`PUT
  /assets/materials/<id>.json`: its name, tags, licence and credits; or its pictures and fields whole; or saved as a
  new one; a stale revision answers 409), duplicated, starred, deleted (the maps and models that name it said) and put
  back.
- [material_reading.py](../../tools/viewer/material_reading.py): which picture takes which role and why, by its name
  first (BaseColor, Normal, NormalDX, nrm_gl, Roughness, Metallic, Emission, ORM and the rest), else by what it holds (a
  normal map's blue, a grey picture); a picture the editor can't read refused with its remedy (picture_file's); a second
  one for a role, an ambient-occlusion, height, opacity or ORM picture left out with why; a roughness picture read
  turned over into shine; a normal map's green guessed from its name, else the game's DirectX; a name proposed from the
  files' common words.
- The material record keeps `roughness: true` where its shine picture is a roughness one
  ([material_assets.py](../../tools/viewer/material_assets.py), [material_pictures.py](../../tools/bake/material_pictures.py):
  the shine read turned over; the key of a record without it unchanged, so no texture already built is made again).
- A material's weight card offers each texture's sizes from the largest its picture gives
  ([material_weight.py](../../tools/viewer/material_weight.py), `material_pictures.tops`), so a smaller size chosen can
  be taken back up.
- The materials' listing gives each row's pictures, repeat, mapping, surface and sizes, and a page record each
  picture's SHA-256 ([material_page.py](../../tools/viewer/material_page.py)).
- A model's slot takes one of the user's materials (`{name, material: {asset, revision}}`, null to take it off) in the
  model's edit ([asset_writes.py](../../tools/viewer/asset_writes.py)); the offer route answers `on=slot` with the
  user's materials only, as the Build takes no game material for a slot; the offer answers the user's materials with
  `scanned: false` where the game's materials are not indexed yet
  ([material_index.py](../../tools/viewer/material_index.py), [material_offer.py](../../tools/viewer/material_offer.py)).
- Deleted materials are listed with the models in `GET /assets/deleted.json` and put back by `POST /assets/restore`
  with `kind: material`.

Checked with the viewer suite's new `test_material_reading` (seven tests: names as asset kits write them, content
reading, refusals and what is left out, a roughness picture against a packed mask) and `test_material_writes` (seven
tests on a real server: pictures read, drafted, saved and served; refusals with remedies; edits, conflicts, a replaced
normal map, Save as new and Duplicate; favourites, delete with users, restore; a slot bound, refused and reset), the
bake suite's `test_picture_file` (a roughness picture turned over, its key changed only where set; the textures'
tops), and the viewer suite's material and asset page tests.

Agent use: the routes are the page's, in the contracts' section 27i; an agent's own way to a material from pictures
stays `mapmaker material make`.
