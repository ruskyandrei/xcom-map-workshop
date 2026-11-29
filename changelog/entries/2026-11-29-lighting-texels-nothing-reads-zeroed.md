### The lighting texels no record reads set to zero before a built map is compressed (F-274, stage S7)

Half to two thirds of a large built map is lightmaps and shadow maps held inside it, and most of their texels are
read by no record: a copy's texture is a box cut from its source's sheet, holding the neighbours' lighting between
its rectangles, and a map's own sheets keep the texels of pieces that are gone. In a baked build's map they now go to
zero in the compress pass, where they cost almost nothing. The textures keep their sizes and no record changes, so
what the game loads and holds is as before.

- New: [unread_texels.py](../../tools/bake/unread_texels.py). `plan` gives, for every lighting texture whose mips are all
  held inside the map, inline and uncompressed, the new bytes of each mip with every texel outside its readers'
  rectangles at zero (`lighting_size.readers`): a ring of two texels kept round each rectangle in the top mip; in each
  lower mip every texel with a kept texel under it, and one more each way; a lightmap by whole DXT1 blocks; a mip
  stored larger than it is left as it is. The guard: a texture is touched only if no other object that may hold
  static lighting names it (any component but those that never do, its data scanned for the texture's index; the
  mesh components the reader reads whole and the ShadowMap2Ds are its records); a reader with no rectangle, a
  texture no record reads and a mip not inline are left. `check` reads a map before and after and compares every
  reader's rectangle and ring in every mip.
- [lighting_size.py](../../tools/bake/lighting_size.py): `readers` can say which components it passed over.
- [build.py](../../tools/editor/build.py): `Build.texels` plans them for the map of a build that put lightmaps inside it
  (a quick build's copies read their originals' lighting), and the compress pass writes them with the bytes nothing
  reads (`compress_package`'s `texels`); the manifest's `compressed.texels` and the log say how many textures; a map
  the planner can't read is compressed with its texels as they are, with a note.
- [ARCHITECTURE.md](../../ARCHITECTURE.md): the compress pass, its zeroing and this module named where they belong.
- New tests: [test_unread_texels.py](../../tools/bake/tests/test_unread_texels.py) (bake suite): the top mip's
  rectangles and ring, the lower mips', a shadow map by texels and a lightmap by blocks, who may name a texture;
  with an install, the game's URB_Bar planned, written by the pass and checked, a changed texel inside a rectangle
  caught by the check, a texture another object may name left whole. In
  [test_build.py](../../tools/editor/tests/test_build.py) the texels planned on a baked build's map only, given to its
  pass alone, a quick build planning none, a planner that fails leaving them with a note.
- Measured on copies of built maps (the planner, then the pass with the unread bytes and texels zeroed); the
  check found every reader's rectangle and ring the same in every mip, every other export and table the same bytes,
  and the LZO library's decode of each result equals ours:

  | Map | Built | Compressed | Unread bytes zeroed | And unread texels | Textures touched | Planner, pass |
  |---|---|---|---|---|---|---|
  | ParkingLot | 77.4 MB | 40.0 MB | 36.9 MB | 33.1 MB | 276 | 1.4 s, 3.6 s |
  | Forest_railway | 86.6 MB | 33.7 MB | 28.3 MB | 25.5 MB | 764 | 1.1 s, 4.3 s |
  | Frostbite_cove | 123.5 MB | 57.9 MB | 50.2 MB | 42.8 MB | 1,250 | 1.9 s, 5.4 s |
  | New_farm_map_complete | 99.1 MB | 47.4 MB | 41.6 MB | 38.3 MB | 663 | 1.4 s, 5.2 s |

  Zeroed data compresses faster: the pass with both is quicker than the pass alone. Of the textures read, 1 to 82 a
  map are left whole because another object may name them (ParkingLot's 82: decals, debris and decoration meshes).
- Known gaps: a copy's rectangles packed side by side in place of one box (F-273's fix, what the game holds) is a
  plan of its own. The game run of S5 and S7 together follows.
