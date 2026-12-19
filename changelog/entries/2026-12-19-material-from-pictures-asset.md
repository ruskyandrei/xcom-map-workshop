### A material made from the user's own pictures, as an asset of the store

- **What changed.** The store's `material` kind is now a material made from pictures (asset library stage L4a, item 1).
  Its record ([`material_assets.py`](../../tools/viewer/material_assets.py), checked by the store's one rule) names its
  pictures by role (a colour picture, a normal map, and either a packed mask or grey shine, metal and glow pictures),
  how its normal map's green runs (DirectX keeps it, OpenGL is turned once; the record says whether that was given, read
  from the file's name or the default), its repeat along and up in game units (192 by default), whether it repeats both
  ways or along only and fits once across (a band such as a dado), its surface (its physical material in the game), each
  texture's output size (a power of two a side, 64 to 1,024, the mask to 512, a rectangle kept) and its shine, glow and
  tint. It names no base: a material is made for no one use.
- **One reader of pictures.** [`picture_file.py`](../../tools/bake/picture_file.py) reads PNG, JPEG, TGA and 2D DDS
  (DXT1, DXT5, plain RGB and RGBA), telling the kind by the bytes, holding the sides, pixels and bytes to the limits from
  the header before anything is decoded, and refusing a cube or volume map, a cut-off file and any other kind with a
  code and a remedy. It guesses a normal map's green from names such as `_NormalDX`, `_NormalGL` and `_nrm`.
- **What the pictures become.** [`material_pictures.py`](../../tools/bake/material_pictures.py) makes the game's
  textures of each role: colour resized in linear light and stored sRGB, the normal map's vectors made unit length
  again at every mip, the packed mask stored sRGB as the game's own (F-433), all DXT1. Each texture's key is a hash of
  what it is made from, so a material placed again encodes nothing. [`material_make.py`](../../tools/bake/material_make.py)
  now keeps a rectangle's sides through its mips and writes them as the texture's own; a square texture is
  byte-identical to before.
- **Where.** [`asset_store.py`](../../tools/viewer/asset_store.py) asks `material_assets.validate` and
  `material_assets.check_picture`; the schema-1 fixture's material and the store's tests are in the new form.
- **How it was checked.** `bake -k test_picture_file` (9 tests: every kind read, a DXT1 DDS decoded the same as an
  independent decode, each refusal's code and remedy, the green guesses, the sizes, a rectangle's every mip decoded
  against its level, the normal's green kept and turned and unit length, the mask's codes), `viewer -k test_asset_store`
  (23) and `viewer -k test_asset_upgrades` (5).
- **For agents.** Nothing an agent runs changes in this commit; `mapmaker asset new material` comes with the map maker's
  commands later on this branch.
- **Known gaps.** The record's revision history, favourites, delete and restore are the store's, as for models; the
  record starts at its own version 1.
